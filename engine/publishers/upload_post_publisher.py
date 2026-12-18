"""
Direct publishers for TikTok and Instagram Reels using their official free Developer APIs.
Replaces the paid Upload-Post service integration.
"""
import atexit
import functools
import http.server
import os
import re
import secrets
import shutil
import subprocess
import threading
import time
from pathlib import Path
import requests
from dotenv import load_dotenv

from core import accounts

load_dotenv()

# We keep these for backwards compatibility with the scheduler/dashboard,
# but we map them to the official APIs.
PLATFORMS = ["tiktok", "instagram"]

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
# Graph API versions are retired ~2 years after release; bump when Meta deprecates this one.
IG_GRAPH = "https://graph.instagram.com/v24.0"


def save_env_value(key: str, value: str) -> None:
    """Rewrite (or append) KEY=value in engine/.env and the live process env —
    used to persist rotated OAuth tokens so they survive a daemon restart."""
    key = accounts.key(key)          # TIKTOK_REFRESH_TOKEN -> TIKTOK_REFRESH_TOKEN_ES for the Spanish account
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    for i, line in enumerate(lines):
        if line.startswith(f"{key}="):
            lines[i] = f"{key}={value}"
            break
    else:
        lines.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.environ[key] = value


def refresh_instagram_token() -> int:
    """Extend the long-lived Instagram token by another 60 days (call daily).

    Only works while the current token is still valid and at least 24h old — once it
    expires you must generate a new one in the Meta developer dashboard.
    Returns the new token's lifetime in days."""
    resp = requests.get(
        "https://graph.instagram.com/refresh_access_token",
        params={"grant_type": "ig_refresh_token", "access_token": accounts.env("INSTAGRAM_ACCESS_TOKEN")},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    save_env_value("INSTAGRAM_ACCESS_TOKEN", data["access_token"])
    return int(data.get("expires_in", 0)) // 86400


def tiktok_access_token() -> str:
    """TikTok access tokens live 24h. With TIKTOK_CLIENT_KEY/SECRET/REFRESH_TOKEN set
    (tools/tiktok_auth.py writes them), mint a fresh one each call and persist the
    rotated refresh token; otherwise fall back to a static TIKTOK_ACCESS_TOKEN."""
    key, secret = os.getenv("TIKTOK_CLIENT_KEY", ""), os.getenv("TIKTOK_CLIENT_SECRET", "")
    refresh = accounts.env("TIKTOK_REFRESH_TOKEN", "")
    if not (key and secret and refresh):
        return accounts.env("TIKTOK_ACCESS_TOKEN", "")
    resp = requests.post(
        "https://open.tiktokapis.com/v2/oauth/token/",
        data={"client_key": key, "client_secret": secret,
              "grant_type": "refresh_token", "refresh_token": refresh},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if "access_token" not in data:
        raise RuntimeError(f"TikTok token refresh failed: {data}")
    if data.get("refresh_token") and data["refresh_token"] != refresh:
        save_env_value("TIKTOK_REFRESH_TOKEN", data["refresh_token"])
    return data["access_token"]


def tiktok_configured() -> bool:
    if accounts.env("TIKTOK_REFRESH_TOKEN"):
        return True
    t = accounts.env("TIKTOK_ACCESS_TOKEN", "").lower()
    return bool(t) and t not in ("manual", "local", "telegram")


def is_configured() -> bool:
    """Check if either Instagram or TikTok credentials are configured."""
    has_instagram = bool(accounts.env("INSTAGRAM_ACCESS_TOKEN"))
    has_tiktok = bool(accounts.env("TIKTOK_ACCESS_TOKEN"))
    return has_instagram or has_tiktok


_HOST_UA = {"User-Agent": "epifani-engine/1.0 (+https://www.epifanii.com)"}


def _litterbox(video_path: Path) -> str:
    with open(video_path, "rb") as f:
        resp = requests.post(
            "https://litterbox.catbox.moe/resources/internals/api.php",
            data={"reqtype": "fileupload", "time": "1h"},
            files={"fileToUpload": f},
            # litterbox answers 412 to the default python-requests User-Agent
            headers=_HOST_UA,
            timeout=180,
        )
    url = resp.text.strip()
    if resp.status_code != 200 or not url.startswith("https://"):
        raise RuntimeError(f"litterbox {resp.status_code} {url[:120]}")
    return url


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - matches the base signature
        pass


class _TunnelShare:
    """Serve files from this machine through a Cloudflare quick tunnel
    (https://<random>.trycloudflare.com, no account needed). Only one folder with a
    random name is served; the tunnel and the files go away IDLE_S after last use."""

    IDLE_S = 20 * 60
    URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")

    def __init__(self):
        self.lock = threading.Lock()
        self.root = Path.home() / ".cache" / "epifani-share"
        self.proc = self.httpd = self.base = self.timer = None

    def _bin(self) -> str:
        cand = os.getenv("CLOUDFLARED_BIN") or shutil.which("cloudflared") \
            or str(Path.home() / "bin" / "cloudflared")
        if not Path(cand).is_file():
            raise RuntimeError(f"cloudflared not found ({cand})")
        return cand

    def _start(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
        serve_dir = self.root / secrets.token_urlsafe(16)
        serve_dir.mkdir(parents=True)
        handler = functools.partial(_QuietHandler, directory=str(self.root))
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        log = self.root / "cloudflared.log"
        self.proc = subprocess.Popen(
            [self._bin(), "tunnel", "--no-autoupdate", "--url",
             f"http://127.0.0.1:{self.httpd.server_address[1]}"],
            stdout=subprocess.DEVNULL, stderr=open(log, "w"))
        for _ in range(60):
            m = self.URL_RE.search(log.read_text(errors="ignore"))
            if m:
                self.base = f"{m.group(0)}/{serve_dir.name}"
                self.serve_dir = serve_dir
                return
            if self.proc.poll() is not None:
                break
            time.sleep(1)
        tail = log.read_text(errors="ignore")[-300:]
        self._stop()
        raise RuntimeError(f"cloudflared gave no tunnel URL: {tail}")

    def _stop(self) -> None:
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
        self.proc = self.httpd = self.base = None
        shutil.rmtree(self.root, ignore_errors=True)

    def _idle_stop(self) -> None:
        with self.lock:
            self._stop()

    def url_for(self, path) -> str:
        path = Path(path)  # callers pass str or Path
        with self.lock:
            if self.timer:
                self.timer.cancel()
            if not self.proc or self.proc.poll() is not None:
                self._stop()
                self._start()
            name = f"{secrets.token_urlsafe(8)}{path.suffix.lower()}"
            shutil.copyfile(path, self.serve_dir / name)
            url = f"{self.base}/{name}"
            self.timer = threading.Timer(self.IDLE_S, self._idle_stop)
            self.timer.daemon = True
            self.timer.start()
        # A fresh tunnel name takes a few seconds to resolve; check it from outside
        # before Instagram tries, or Meta caches the failure.
        # The check must NOT use this machine's resolver: asking it before the name exists
        # makes it cache "no such name" for minutes (seen 2026-12-16 on the GCP server, three
        # failed posts), while public DNS has the name within ~5 s. So look the name up over
        # Cloudflare's DNS-over-HTTPS and fetch the file from that IP (curl --resolve).
        host = url.split("/")[2]
        last = ""
        for _ in range(30):
            time.sleep(3)
            try:
                ans = requests.get("https://1.1.1.1/dns-query", params={"name": host, "type": "A"},
                                   headers={"accept": "application/dns-json"}, timeout=10).json()
                ips = [a["data"] for a in ans.get("Answer", []) if a.get("type") == 1]
                if not ips:
                    last = "name not published yet"
                    continue
                code = subprocess.run(
                    ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "-I", "-m", "15",
                     "--resolve", f"{host}:443:{ips[0]}", url],
                    capture_output=True, text=True, timeout=20).stdout.strip()
                if code == "200":
                    return url
                last = f"HTTP {code or 'no answer'}"
            except (requests.RequestException, ValueError, subprocess.SubprocessError) as e:
                last = type(e).__name__
        raise RuntimeError(f"tunnel URL not reachable ({last})")


_tunnel = _TunnelShare()
atexit.register(_tunnel._idle_stop)  # don't leave cloudflared running after short scripts


def _temp_public_url(video_path: Path) -> str:
    """Instagram's API only takes a public video_url/image_url (it rejects direct
    uploads for this login type). Anonymous file hosts kept dying (catbox, tmpfiles,
    uguu.se gone; litterbox 'Invalid uploader' since 2026-12-11), so serve the file
    from this machine through a Cloudflare quick tunnel; litterbox stays as fallback."""
    errors = []
    for host in (_tunnel.url_for, _litterbox):
        try:
            return host(video_path)
        except Exception as e:
            errors.append(f"{getattr(host, '__name__', 'host')}: {str(e)[:150]}")
    raise RuntimeError(f"Temporary video hosting failed: {' | '.join(errors)}")


def _create_instagram_container(video_path: Path, caption: str) -> str:
    """Host the file briefly and create the Reels container from it. Unpublished
    containers expire after 24h, so this step alone is safe to test."""
    resp = requests.post(
        f"{IG_GRAPH}/me/media",
        headers={"Authorization": f"Bearer {os.environ['INSTAGRAM_ACCESS_TOKEN']}"},
        data={"media_type": "REELS", "video_url": _temp_public_url(video_path),
              "caption": caption, "share_to_feed": "true"},
        timeout=30,
    )
    if not resp.ok:  # surface Meta's reason, not just "400 Bad Request"
        raise RuntimeError(f"Instagram container creation failed: {resp.text[:300]}")
    return resp.json()["id"]


def _post_instagram(video_path: Path, caption: str) -> str:
    """Publish video to Instagram Reels via new Instagram Business API."""
    access_token = accounts.env("INSTAGRAM_ACCESS_TOKEN")

    if not access_token:
        raise ValueError("Instagram credentials missing. Need INSTAGRAM_ACCESS_TOKEN in .env")

    headers = {"Authorization": f"Bearer {access_token}"}
    print("  Hosting video briefly for Instagram to fetch...")
    container_id = _create_instagram_container(video_path, caption)

    print(f"  Created IG container: {container_id}. Waiting for Instagram to process video...")

    # Step 2: Poll for processing completion (max 5 minutes)
    for _ in range(30):
        time.sleep(10)
        status_resp = requests.get(
            f"{IG_GRAPH}/{container_id}",
            headers=headers,
            params={"fields": "status_code"},
            timeout=20
        )
        status_resp.raise_for_status()
        status_code = status_resp.json().get("status_code")
        if status_code == "FINISHED":
            print("  Video processing finished on Instagram servers.")
            break
        elif status_code == "ERROR":
            raise RuntimeError("Instagram failed to process the video.")
        print(f"  Status: {status_code}... waiting")
    else:
        raise TimeoutError("Instagram video processing timed-out.")

    # Step 3: Publish the Reel
    publish_resp = requests.post(
        f"{IG_GRAPH}/me/media_publish",
        headers=headers,
        data={"creation_id": container_id},
        timeout=30
    )
    publish_resp.raise_for_status()
    post_id = publish_resp.json().get("id")
    print(f"  ✓ Instagram Reel published successfully: {post_id}")
    return post_id


def post_instagram_story(image_path: Path) -> str:
    """Publish one JPEG as an Instagram Story. Highlights can't be set through the API;
    add the story to the month's highlight in the app."""
    headers = {"Authorization": f"Bearer {os.environ['INSTAGRAM_ACCESS_TOKEN']}"}
    resp = requests.post(f"{IG_GRAPH}/me/media", headers=headers, timeout=30,
                         data={"media_type": "STORIES", "image_url": _temp_public_url(image_path)})
    if not resp.ok:
        raise RuntimeError(f"Instagram story container failed: {resp.text[:300]}")
    container_id = resp.json()["id"]
    for _ in range(24):  # publishing before FINISHED fails with "Media ID is not available"
        status = requests.get(f"{IG_GRAPH}/{container_id}", headers=headers,
                              params={"fields": "status_code"}, timeout=20).json().get("status_code")
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise RuntimeError("Instagram failed to process the story image.")
        time.sleep(5)
    else:
        raise TimeoutError(f"Instagram story image still {status} after 2 min.")
    pub = requests.post(f"{IG_GRAPH}/me/media_publish", headers=headers,
                        data={"creation_id": container_id}, timeout=30)
    if not pub.ok:
        raise RuntimeError(f"Instagram story publish failed: {pub.text[:300]}")
    print(f"  ✓ Instagram Story published: {image_path.name} -> {pub.json()['id']}")
    return pub.json()["id"]


def _wait_instagram_container(container_id: str, headers: dict, what: str, tries: int = 24) -> None:
    """Publishing before FINISHED fails with "Media ID is not available"."""
    status = None
    for _ in range(tries):
        status = requests.get(f"{IG_GRAPH}/{container_id}", headers=headers,
                              params={"fields": "status_code"}, timeout=20).json().get("status_code")
        if status == "FINISHED":
            return
        if status == "ERROR":
            raise RuntimeError(f"Instagram failed to process the {what}.")
        time.sleep(5)
    raise TimeoutError(f"Instagram {what} still {status} after {tries * 5 // 60} min.")


def post_instagram_carousel(image_paths: list[Path], caption: str) -> str:
    """Publish 2-10 JPEGs as one swipeable feed post; returns the media id."""
    if not 2 <= len(image_paths) <= 10:
        raise ValueError(f"An Instagram carousel takes 2-10 images, got {len(image_paths)}.")
    headers = {"Authorization": f"Bearer {os.environ['INSTAGRAM_ACCESS_TOKEN']}"}
    children = []
    for path in image_paths:
        resp = requests.post(f"{IG_GRAPH}/me/media", headers=headers, timeout=30,
                             data={"image_url": _temp_public_url(Path(path)), "is_carousel_item": "true"})
        if not resp.ok:
            raise RuntimeError(f"Instagram carousel image failed ({Path(path).name}): {resp.text[:300]}")
        children.append(resp.json()["id"])
    for child in children:
        _wait_instagram_container(child, headers, "carousel image")
    resp = requests.post(f"{IG_GRAPH}/me/media", headers=headers, timeout=30,
                         data={"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption})
    if not resp.ok:
        raise RuntimeError(f"Instagram carousel container failed: {resp.text[:300]}")
    container_id = resp.json()["id"]
    _wait_instagram_container(container_id, headers, "carousel")
    pub = requests.post(f"{IG_GRAPH}/me/media_publish", headers=headers,
                        data={"creation_id": container_id}, timeout=30)
    if not pub.ok:
        raise RuntimeError(f"Instagram carousel publish failed: {pub.text[:300]}")
    print(f"  ✓ Instagram carousel published: {len(children)} slides -> {pub.json()['id']}")
    return pub.json()["id"]


def _post_tiktok(video_path: Path, caption: str) -> str:
    """Upload video to TikTok via official Content Posting API or note that it is saved locally for manual upload."""
    access_token = tiktok_access_token()

    if not access_token:
        raise ValueError("TikTok credentials missing. Run tools/tiktok_auth.py (or set TIKTOK_ACCESS_TOKEN)")

    if access_token.lower() in ("manual", "local", "telegram"):
        print(f"\n📢  [MANUAL TIKTOK POST] Video saved locally:")
        print(f"  File path: {video_path}")
        print(f"  Caption:\n{caption}\n")
        return "saved_locally"

    video_size = os.path.getsize(video_path)

    # Step 1: Initialize Upload
    # "inbox" (default): the video lands in your TikTok app inbox as a draft — tap Post
    # and paste the caption. Works before TikTok audits the app. "direct" posts publicly
    # straight away, but TikTok only allows that once the app has passed its audit
    # (unaudited apps can direct-post only as private).
    direct = os.getenv("TIKTOK_POST_MODE", "inbox").lower() == "direct"
    init_url = ("https://open.tiktokapis.com/v2/post/publish/video/init/" if direct
                else "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/")
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8"
    }
    payload = {
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": video_size,
            "chunk_size": video_size,
            "total_chunk_count": 1
        }
    }
    if direct:
        payload["post_info"] = {
            "title": caption[:2200],  # TikTok caption limit is 2200 characters
            "privacy_level": "PUBLIC_TO_EVERYONE",
            "disable_duet": False,
            "disable_stitch": False,
            "disable_comment": False
        }
    resp = requests.post(init_url, json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    res_data = resp.json()

    if res_data.get("error", {}).get("code") != "ok":
        raise RuntimeError(f"TikTok Init failed: {res_data.get('error', {}).get('message')}")

    upload_url = res_data["data"]["upload_url"]
    publish_id = res_data["data"]["publish_id"]
    print(f"  Initialized TikTok upload (publish_id: {publish_id}). Uploading video...")

    # Step 2: Upload Video File
    with open(video_path, "rb") as f:
        put_headers = {
            "Content-Range": f"bytes 0-{video_size - 1}/{video_size}",
            "Content-Length": str(video_size),
            "Content-Type": "video/mp4"
        }
        upload_resp = requests.put(upload_url, data=f, headers=put_headers, timeout=300)
        upload_resp.raise_for_status()

    print(f"  ✓ TikTok video uploaded successfully (publish_id: {publish_id})")
    return publish_id


def post_video(
    video_path: Path,
    caption: str,
    platforms: list[str] = None,
    dry_run: bool = False,
) -> dict:
    """
    Upload a video to TikTok and/or Instagram Reels.
    """
    platforms = platforms or PLATFORMS
    
    # Filter to only the platforms that have environment variables configured
    configured_platforms = []
    if "instagram" in platforms and accounts.env("INSTAGRAM_ACCESS_TOKEN"):
        configured_platforms.append("instagram")
    if "tiktok" in platforms and tiktok_configured():
        configured_platforms.append("tiktok")

    if not configured_platforms:
        print("  ⚠  No direct video publishers configured in .env (need INSTAGRAM_ACCESS_TOKEN or TIKTOK_ACCESS_TOKEN)")
        return {"success": False, "error": "No direct video publishers configured"}

    if dry_run:
        print(f"\n── DRY RUN: Direct Video Publishing ──")
        print(f"  File:      {video_path}")
        print(f"  Caption:   {caption[:80]}...")
        print(f"  Platforms: {', '.join(configured_platforms)}")
        return {"success": True, "dry_run": True, "request_id": "dry_run_id"}

    if not Path(video_path).exists():
        return {"success": False, "error": f"Video file not found: {video_path}"}

    successes = []
    errors = []
    request_id = f"direct_{int(time.time())}"

    # Instagram
    if "instagram" in configured_platforms:
        try:
            print("🎥 Publishing Reel to Instagram...")
            _post_instagram(video_path, caption)
            successes.append("instagram")
        except Exception as e:
            print(f"  ✗ Instagram publishing failed: {e}")
            errors.append(f"Instagram: {str(e)}")

    # TikTok
    if "tiktok" in configured_platforms:
        try:
            print("🎥 Publishing Video to TikTok...")
            _post_tiktok(video_path, caption)
            successes.append("tiktok")
        except Exception as e:
            print(f"  ✗ TikTok publishing failed: {e}")
            errors.append(f"TikTok: {str(e)}")

    if successes:
        print(f"  ✓ Successfully posted to: {', '.join(successes)}")
        return {"success": True, "request_id": request_id, "platforms": successes}
    else:
        return {"success": False, "error": "; ".join(errors)}


def post_all_videos(items: list[dict], dry_run: bool = False) -> list[dict]:
    """
    Post multiple videos. Each item must have: video_path, caption.
    """
    results = []
    for item in items:
        result = post_video(
            video_path=item["video_path"],
            caption=item["caption"],
            dry_run=dry_run,
        )
        results.append({"match": item.get("match", ""), **result})
    return results
