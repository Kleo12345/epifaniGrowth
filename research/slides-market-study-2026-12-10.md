# Slides / animated reels: market study, 2026-12-10

Read on Instagram (logged in as epifani_engine) on 2026-12-10. TikTok search needs a login, so it was not studied.
Like and comment counts were read from the posts or from the grid hover; small hover numbers are approximate.

## Accounts

| Account | What it is | Followers / posts | Best posts | Weak posts |
|---|---|---|---|---|
| @scratchaiapp (from the reel the user sent, golf app) | carousels + "Danny Cole" cartoon voting series | 16.9K (20 Nov) -> 18.7K (10 Dec), 126 posts | voting series episodes 1,435-1,549 likes, hundreds of one-word vote comments ("Comment DRIVER or 4 WOOD") | "ultimate guide" carousels 86-953 likes; commenters ask for the series back |
| @topbinz.io | free daily football quiz website (closest to Epifani's free-site model) | 5,666 / 45 | pixel-game "Name a Ballon d'Or winner" 24.7K likes / 1,753 comments; "Could prime Emiliano..." AI-character clip 11.8K / 293 | other "could prime X" 193-670 likes |
| @statbolthq | "Statbolt, AI Football Stats" app: "fan arguments, settled with real match data" (closest to Epifani's positioning) | 16.6K / 41 | "Every league table in Europe is drunk" (xG vs the table) 37.5K likes; Englishman Ballon d'Or ~23K; Messi vs Ronaldo ~13K / ~1.8K comments; "Vardrid" referee post ~10K / ~1.1K comments | merch, partnership and app-feature posts ~20-300 likes |
| @offthechartsfc | stats account, "Myth or Math" series | 1,085 / 14 | "Is 2-0 the most dangerous lead? We checked 18,008 matches" 4.4K likes | not hovered |
| @gradient_sports | player-grade data carousels | not checked | Raphinha data carousel 4.3K likes | not checked |
| @footexapp | trivia app, photo carousel quiz | not checked | not checked | "5 LaLiga trivia questions" carousel 47 likes after 3h |

## What wins
1. **Animated short reels beat static carousels.** Every top post above is a short video: animated data (balls piling up, league tables tilting) or a game clip. Plain carousels sit far lower, at about 50-950 likes.
2. **A fan argument with a real number.** "Every league table is drunk", "is 2-0 the most dangerous lead?", "does VAR favour Arsenal?", "top at Christmas = champions?". The hook is a belief fans hold, then the data checks it. Real figures ("we checked 18,008 matches") are the credibility. Our slides generator BANS digits: the opposite of what works. The ban only made sense while Gemini invented the numbers. Our league database holds years of real results, so we can compute true figures.
3. **A one-word comment ask.** "Comment FLAG or SLOPE", "Name one", "Dortmund, Juve or Arsenal: who cracks first?". On topbinz "Name one" posts, comments come close to likes (749 likes / 715 comments).
4. **Big names and rivalries** (Messi, Ronaldo, Real Madrid, Arsenal) beat niche topics.
5. **The product is barely shown.** The caption names it once ("check your club on Statbolt", "play free at topbinz.io"). Product, merch and feature posts flop.

## Fit for Epifani
- No betting words are needed: "the table lies, xG says..." is exactly what the engine computes.
- Data source: our own league database (results, xG where present) gives real, checkable figures, so the no-invented-numbers rule still holds.
- Animation: data animations (matplotlib + ffmpeg) can be made for free on the server, so pictures from the paid Gemini key are optional for this format; the key matters only for avatar scenes.
