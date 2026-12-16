"""
Spanish (Spain) for the data reels: English phrase as written in the reel code -> Spanish, same {fields}.
Used by core/reels/lang.T() when a reel is built with lang.use("es"). Keep the tone of the English:
short, spoken, fan words (partido, goleada, cara o cruz), "tú" not "usted".
"""

LEAGUES = {  # data.NAMES label -> Spanish; leagues known by their own name are left out
    "Scottish Prem": "Premiership escocesa", "Segunda": "Segunda División",
    "Belgium": "Bélgica", "Switzerland": "Suiza", "Sweden": "Suecia",
    "Norway": "Noruega", "Finland": "Finlandia", "Ireland": "Irlanda", "Brazil": "Brasil",
    "Japan": "Japón", "Saudi Pro League": "Liga saudí",
}

ES: dict[str, str] = {}

# ---------------------------------------------------------------- shared (kit, shows)
ES.update({
    "Comment below": "Coméntalo abajo",
    "Data: Epifani's match database, tables rebuilt from results (points deductions ignored).":
        "Datos: base de partidos de Epifani; clasificaciones rehechas con los resultados (sin sanciones de puntos).",
    "ODDS": "CUOTA",
    "Full time": "Final",
    "WON": "GANADA",
    "DRAW": "EMPATE",
    "LOST": "PERDIDA",
    "Won {k}": "Ganadas {k}",
    "Draw {k}": "Empates {k}",
    "Lost {k}": "Perdidas {k}",
    "Matches counted": "Partidos contados",
    "Champions checked": "Campeones revisados",
    "{a} of {b}": "{a} de {b}",
    "COIN FLIP": "CARA O CRUZ",
    "{p} pts": "{p} pts",
})

# ---------------------------------------------------------------- home_advantage
ES.update({
    "home wins · away {p}": "victorias locales · visitante {p}",
    "Serie A: {p}, {o} of {k}.": "Serie A: {p}, {o} de {k}.",
    "Smallest: {lg}.": "La más pequeña: {lg}.",
    "Home advantage:": "Ventaja de local:",
    "where is it biggest?": "¿dónde es mayor?",
    "We checked {n} matches.": "Hemos revisado {n} partidos.",
    "{k} leagues · 2021/22 to today": "{k} ligas · de 2021/22 a hoy",
    "Where is home advantage biggest in football?": "¿Dónde pesa más jugar en casa en el fútbol?",
    "Biggest home advantage": "Mayor ventaja de local",
    "{lg}: home teams win {p} of matches.": "{lg}: el local gana el {p} de los partidos.",
    "{lg}. Home teams win {x} percent.": "{lg}. El local gana el {x} por ciento.",
    "Smallest home advantage": "Menor ventaja de local",
    "Hardest away ground": "¿El campo más difícil",
    "you've ever been to?": "que has visitado?",
    "Comment it": "Coméntalo",
    "What's the hardest away ground you've ever been to?": "¿Cuál es el campo más difícil que has visitado?",
    "Data: Epifani match database · {k} leagues · {n} matches since 2021/22 · share of home wins":
        "Datos: base de partidos de Epifani · {k} ligas · {n} partidos desde 2021/22 · % de victorias locales",
    "Home-win share across {n} matches in {k} leagues since 2021/22. Biggest: {top}. Smallest: {bot}.":
        "Porcentaje de victorias locales en {n} partidos de {k} ligas desde 2021/22. Mayor: {top}. Menor: {bot}.",
    "Biggest: {lg} {p} home wins. Smallest: {lg2} {p2}. {sa}":
        "Mayor: {lg}, {p} de victorias locales. Menor: {lg2}, {p2}. {sa}",
    "Home advantage: where is it biggest?": "Ventaja de local: ¿dónde es mayor?",
    "Hardest away ground you've ever been to?": "¿El campo más difícil que has visitado?",
    "#football #seriea #premierleague #brasileirao #footballstats":
        "#futbol #laliga #seriea #premierleague #estadisticas",
})

# ---------------------------------------------------------------- possession
ES.update({
    "100 random matches. The team with more of the ball...": "100 partidos al azar. El equipo con más balón...",
    "Won": "Ganó", "Drew": "Empató", "Lost": "Perdió",
    "All {n} matches: won {w}, lost {l}.": "Los {n} partidos: ganó el {w}, perdió el {l}.",
    "It won only {w}. It lost {l}. A coin flip.": "Solo ganó el {w}. Perdió el {l}. Cara o cruz.",
    "More possession": "¿Más posesión",
    "= more wins?": "= más victorias?",
    "{k} European leagues · 2021/22 to 2025/26": "{k} ligas europeas · de 2021/22 a 2025/26",
    "Does more possession win you more matches?": "¿Tener más el balón te hace ganar más partidos?",
    "Keep the ball": "¿Tener el balón",
    "or hit on the break?": "o salir a la contra?",
    "Comment ball or break": "Comenta: balón o contra",
    "So, keep the ball, or hit them on the break?": "Entonces, ¿tener el balón, o salir a la contra?",
    "Data: Epifani match database · {n} matches with possession stats · {k} leagues · 2021/22 to 2025/26":
        "Datos: base de partidos de Epifani · {n} partidos con datos de posesión · {k} ligas · de 2021/22 a 2025/26",
    "We checked {n} league matches with possession stats ({k} European leagues, 2021/22 to 2025/26). The team "
    "with more of the ball won {w}, drew {d} and lost {l}. Even with {big}% or more: won {bw}, lost {bl} "
    "({bn} matches).":
        "Hemos revisado {n} partidos de liga con datos de posesión ({k} ligas europeas, de 2021/22 a 2025/26). "
        "El equipo con más balón ganó el {w}, empató el {d} y perdió el {l}. Incluso con un {big}% o más: "
        "ganó el {bw} y perdió el {bl} ({bn} partidos).",
    "More possession won {w} and lost {l} of {n} matches. A coin flip.":
        "Con más posesión se ganó el {w} y se perdió el {l} de {n} partidos. Cara o cruz.",
    "More possession = more wins?": "¿Más posesión = más victorias?",
    "Keep the ball or hit on the break? Comment ball or break": "¿Tener el balón o salir a la contra? Comenta: balón o contra",
    "Does more possession win matches?": "¿La posesión gana partidos?",
    "#football #tactics #premierleague #footballstats": "#futbol #tactica #laliga #estadisticas",
})

# ---------------------------------------------------------------- common_score
ES.update({
    "Every final score, counted in date order": "Cada resultado final, contado por orden de fecha",
    "0-0? Only 1 game in {k}.": "¿0-0? Solo 1 partido de cada {k}.",
    "{h} {a}. One game in {k}.": "{h} a {a}. Un partido de cada {k}.",
    "The most common": "¿El resultado",
    "score in football?": "más repetido?",
    "We counted {n} matches.": "Hemos contado {n} partidos.",
    "What's the most common score in football?": "¿Cuál es el resultado más repetido en el fútbol?",
    "Your team's most": "¿El resultado más",
    "common score?": "típico de tu equipo?",
    "Comment your guess": "Comenta tu apuesta",
    "Now guess your team's most common score.": "Ahora adivina el resultado más típico de tu equipo.",
    "Data: Epifani match database · {k} European leagues · 2021/22 to 2025/26 · final scores":
        "Datos: base de partidos de Epifani · {k} ligas europeas · de 2021/22 a 2025/26 · resultados finales",
    "We counted {n} league matches in {k} European leagues (2021/22 to 2025/26). The most common score is "
    "{score} ({p}), then {next}. 0-0 is only 1 game in {e}.":
        "Hemos contado {n} partidos de liga en {k} ligas europeas (de 2021/22 a 2025/26). El resultado más "
        "repetido es el {score} ({p}), seguido de {next}. El 0-0 es solo 1 partido de cada {e}.",
    "Most common score: {score} ({p} of {n} matches). 0-0? 1 in {e}.":
        "Resultado más repetido: {score} ({p} de {n} partidos). ¿0-0? 1 de cada {e}.",
    "The most common score in football?": "¿El resultado más repetido en el fútbol?",
    "Guess your team's most common score": "Adivina el resultado más típico de tu equipo",
    "What is the most common score in football?": "¿Cuál es el resultado más repetido en el fútbol?",
    "#football #premierleague #seriea #laliga #footballstats": "#futbol #laliga #premierleague #seriea #estadisticas",
})

# ---------------------------------------------------------------- nba_what_wins
ES.update({
    "More assists": "Más asistencias", "More rebounds": "Más rebotes", "More 3s made": "Más triples anotados",
    "Fewer turnovers": "Menos pérdidas", "More 3s taken": "Más triples lanzados",
    "How often the team with... won": "Cuántas veces ganó el equipo con...",
    "3s per game: {f0} in {a}, {f1} now. Taking more? A coin flip.":
        "Triples por partido: {f0} en {a}, {f1} ahora. ¿Tirar más? Cara o cruz.",
    "{stat}. They win {p} of the time.": "{stat}. Gana el {p} de las veces.",
    "What wins": "¿Qué gana",
    "NBA games?": "partidos NBA?",
    "We checked {n} games.": "Hemos revisado {n} partidos.",
    "Every regular season · {a} to {b}": "Todas las temporadas regulares · de {a} a {b}",
    "What actually wins NBA games?": "¿Qué gana de verdad los partidos de la NBA?",
    "What does your team": "¿Qué necesita más",
    "need most?": "tu equipo?",
    "Comment team + stat": "Comenta equipo + dato",
    "So what does your team need most?": "Entonces, ¿qué necesita más tu equipo?",
    "Data: NBA.com team game logs · {n} regular-season games · {a} to {b} · ties left out":
        "Datos: estadísticas de equipo de NBA.com · {n} partidos de temporada regular · de {a} a {b} · sin empates en el dato",
    "We checked {n} NBA regular-season games ({a} to {b}). The team with more assists won {ast}, more rebounds "
    "{reb}, more 3s made {fg3}, fewer turnovers {tov}. More 3s taken: {tk}, a coin flip, even though teams now "
    "take {f1} a game (from {f0}).":
        "Hemos revisado {n} partidos de temporada regular de la NBA (de {a} a {b}). El equipo con más asistencias "
        "ganó el {ast}; con más rebotes, el {reb}; con más triples anotados, el {fg3}; con menos pérdidas, el {tov}. "
        "Con más triples lanzados: {tk}, cara o cruz, aunque ahora los equipos tiran {f1} por partido (antes {f0}).",
    "More assists won {ast} of NBA games. More 3s taken: {tk}. Coin flip.":
        "Con más asistencias se gana el {ast} de los partidos NBA. Con más triples lanzados: {tk}. Cara o cruz.",
    "What wins NBA games?": "¿Qué gana partidos en la NBA?",
    "What does your team need most? Team + stat": "¿Qué necesita más tu equipo? Equipo + dato",
    "#nba #basketball #nbastats": "#nba #baloncesto #nbaespaña #estadisticas",
    "Data: NBA.com team game logs.": "Datos: estadísticas de equipo de NBA.com.",
})

# ---------------------------------------------------------------- sure_thing
ES.update({
    "Real bets on the favourite under 1.20:": "Apuestas reales al favorito por debajo de 1.20:",
    "{bad} of {shown} didn't win": "{bad} de {shown} no ganaron",
    "All {n}: {k} in 100 didn't win.": "De los {n}: {k} de cada 100 no ganaron.",
    "{k} in a hundred don't win. {j} lose outright.": "{k} de cada cien no ganan. {j} pierden directamente.",
    "Odds under 1.20": "¿Cuota menor de 1.20",
    "= sure thing?": "= apuesta segura?",
    "We checked {n} of them.": "Hemos revisado {n}.",
    "Odds under one twenty. Is it a sure thing?": "Cuota por debajo de uno veinte. ¿Es apuesta segura?",
    "The biggest shocks": "Las mayores sorpresas",
    "{fav} lost · {season}": "perdió el {fav} · {season}",
    "Priced at {p} to win. They won {w}. The odds were honest.":
        "La cuota les daba un {p} de ganar. Ganaron el {w}. Las cuotas no mentían.",
    "Biggest shock": "¿La mayor sorpresa",
    "you've ever seen?": "que has visto?",
    "Comment the match": "Comenta el partido",
    "What's the biggest shock you've ever seen?": "¿Cuál es la mayor sorpresa que has visto?",
    "Data: Epifani match database · {k} leagues · 2021/22 to 2025/26 · closing 1X2 odds, favourite under 1.20":
        "Datos: base de partidos de Epifani · {k} ligas · de 2021/22 a 2025/26 · cuotas 1X2 de cierre, favorito por debajo de 1.20",
    "We checked {n} matches where the favourite was priced under 1.20 ({k} European leagues, 2021/22 to "
    "2025/26). {won} won ({wp}), {draw} drew, {lost} lost. Biggest shock: {home} {score} {away} ({season}), "
    "{fav} at {odds}.":
        "Hemos revisado {n} partidos con el favorito por debajo de 1.20 ({k} ligas europeas, de 2021/22 a "
        "2025/26). {won} ganaron ({wp}), {draw} empataron y {lost} perdieron. La mayor sorpresa: {home} {score} "
        "{away} ({season}), el {fav} a {odds}.",
    "{lost} of {n} 'sure things' lost outright. {fav} lost at {odds}.":
        "{lost} de {n} «apuestas seguras» perdieron. El {fav} perdió a {odds}.",
    "Odds under 1.20 = sure thing?": "¿Cuota menor de 1.20 = apuesta segura?",
    "Biggest shock you've ever seen? Comment the match": "¿La mayor sorpresa que has visto? Comenta el partido",
    "How often does a 'sure thing' lose?": "¿Cada cuánto pierde una «apuesta segura»?",
    "#football #bundesliga #premierleague #footballstats": "#futbol #laliga #bundesliga #premierleague #estadisticas",
})

# ---------------------------------------------------------------- forty_points
ES.update({
    "All {n} relegated teams, by points": "Los {n} equipos descendidos, por puntos",
    "{over} of {shown} had 40+": "{over} de {shown} tenían 40 o más",
    "{team}: {pts} points and still down ({lg})": "{team}: {pts} puntos y aun así bajó ({lg})",
    "{k} teams went down with forty or more.": "{k} equipos bajaron con cuarenta puntos o más.",
    "40 points": "¿40 puntos",
    "= safe?": "= salvación?",
    "We checked {k} seasons of 38 games.": "Hemos revisado {k} temporadas de 38 jornadas.",
    "Is forty points enough to stay up?": "¿Bastan cuarenta puntos para salvarse?",
    "Points the 17th-placed team had": "Puntos del 17.º clasificado",
    "In {lo}, {lv} was enough. In {hi}, you need {hv}.": "En {lo} bastaban {lv}. En {hi} hacen falta {hv}.",
    "How many points will": "¿Cuántos puntos",
    "your team need?": "necesitará tu equipo?",
    "Comment team + number": "Comenta equipo + puntos",
    "How many will your team need?": "¿Cuántos necesitará tu equipo?",
    "Data: Epifani match database · {k} leagues with 20 teams · 2021/22 to 2025/26 · relegated = bottom three, "
    "points from results only":
        "Datos: base de partidos de Epifani · {k} ligas de 20 equipos · de 2021/22 a 2025/26 · descendidos = "
        "los tres últimos, puntos solo según resultados",
    "We checked every relegated team in {s} seasons of 38 games ({k} European leagues). {o} of {n} went down "
    "with 40 points or more, the worst {team} with {pts} ({lg}). The 17th-placed team averaged {lv} points in "
    "{lo} but {hv} in {hi}.":
        "Hemos revisado cada equipo descendido en {s} temporadas de 38 jornadas ({k} ligas europeas). {o} de {n} "
        "bajaron con 40 puntos o más; el caso más duro, {team} con {pts} ({lg}). El 17.º clasificado sumó de "
        "media {lv} puntos en {lo}, pero {hv} en {hi}.",
    "{o} of {n} relegated teams had 40+. {team} went down with {pts}.":
        "{o} de {n} descendidos tenían 40 o más. {team} bajó con {pts}.",
    "40 points = safe?": "¿40 puntos = salvación?",
    "How many points will your team need? Team + number": "¿Cuántos puntos necesitará tu equipo? Equipo + puntos",
    "Is 40 points enough to stay up?": "¿Bastan 40 puntos para salvarse?",
})

# ---------------------------------------------------------------- attack_defence
ES.update({
    "Every champion. Did it have the best...": "Cada campeón. ¿Tenía el mejor...",
    "Attack": "Ataque", "Defence": "Defensa",
    "Both: {b}.  Neither: {x}.": "Los dos: {b}.  Ninguno: {x}.",
    "Attack wins titles.": "El ataque gana títulos.",
    "Defence wins titles.": "La defensa gana títulos.",
    "Attack wins games.": "El ataque gana partidos.",
    "Defence wins titles?": "¿La defensa gana títulos?",
    "We checked {n} title races.": "Hemos revisado {n} ligas ganadas.",
    "Attack wins games. But does defence win titles?": "El ataque gana partidos. Pero, ¿la defensa gana títulos?",
    "Your team needs one thing.": "Tu equipo solo puede mejorar una.",
    "Attack or defence?": "¿Ataque o defensa?",
    "Comment A or D": "Comenta A o D",
    "Your team can only fix one. Attack, or defence?": "Tu equipo solo puede arreglar una. ¿Ataque, o defensa?",
    "Data: Epifani match database · {k} leagues · 2021/22 to 2025/26 · tables rebuilt from results":
        "Datos: base de partidos de Epifani · {k} ligas · de 2021/22 a 2025/26 · clasificaciones rehechas con los resultados",
    "We checked {n} title races in {k} European leagues. {a} champions ({ap}) had the league's best attack, "
    "{d} ({dp}) its best defence. {b} had both, {x} had neither.":
        "Hemos revisado {n} campeones en {k} ligas europeas. {a} ({ap}) tenían el mejor ataque de la liga y {d} "
        "({dp}) la mejor defensa. {b} tenían las dos cosas y {x}, ninguna.",
    "Best attack: {a} of {n} champions. Best defence: {d} of {n}.":
        "Mejor ataque: {a} de {n} campeones. Mejor defensa: {d} de {n}.",
    "Attack wins games, defence wins titles?": "¿El ataque gana partidos y la defensa, títulos?",
    "Your team can only fix one: attack or defence? Comment A or D":
        "Tu equipo solo puede arreglar una: ¿ataque o defensa? Comenta A o D",
    "Attack or defence: which wins titles?": "Ataque o defensa: ¿qué gana títulos?",
})

# ---------------------------------------------------------------- unpredictable
ES.update({
    "How often the bookies' favourite wins": "Cuántas veces gana el favorito de las casas",
    "In {k} of {n} leagues, the favourite wins less than half.":
        "En {k} de {n} ligas, el favorito gana menos de la mitad.",
    "{lg}. The favourite wins only {p}.": "{lg}. El favorito solo gana el {p}.",
    "Europe's most": "¿La liga más",
    "unpredictable league?": "imprevisible de Europa?",
    "How often the favourite wins: {k} leagues.": "Cuántas veces gana el favorito: {k} ligas.",
    "{n} matches · 2021/22 to 2025/26": "{n} partidos · de 2021/22 a 2025/26",
    "Which league in Europe is the hardest to predict?": "¿Qué liga de Europa es la más difícil de predecir?",
    "Which league": "¿Qué liga",
    "feels most chaotic?": "te parece más loca?",
    "Comment the league": "Comenta la liga",
    "Which league feels the most chaotic to you?": "¿Qué liga te parece la más loca?",
    "Data: Epifani match database · {k} European leagues · 2021/22 to 2025/26 · favourite = shorter closing "
    "1X2 price":
        "Datos: base de partidos de Epifani · {k} ligas europeas · de 2021/22 a 2025/26 · favorito = cuota 1X2 "
        "de cierre más baja",
    "How often the bookies' favourite won in {k} European leagues ({n} matches, 2021/22 to 2025/26). Least: "
    "{lg1}, {p1}. Most: {lg2}, {p2}. Top five: {top}.":
        "Cuántas veces ganó el favorito de las casas de apuestas en {k} ligas europeas ({n} partidos, de 2021/22 "
        "a 2025/26). Menos: {lg1}, {p1}. Más: {lg2}, {p2}. Las cinco grandes: {top}.",
    "Favourite wins only {p1} in {lg1}, {p2} in {lg2}.": "El favorito solo gana el {p1} en {lg1} y el {p2} en {lg2}.",
    "Europe's most unpredictable league?": "¿La liga más imprevisible de Europa?",
    "Which league feels most chaotic to you? Comment the league": "¿Qué liga te parece más loca? Comenta la liga",
    "Which football league is the hardest to predict?": "¿Qué liga de fútbol es la más difícil de predecir?",
    "#football #serieb #premierleague #seriea #footballstats": "#futbol #laliga #seriea #premierleague #estadisticas",
})

# ---------------------------------------------------------------- bottom_after_10
ES.update({
    "Bottom after 10 games": "¿Colista tras 10 jornadas",
    "= doomed?": "= condenado?",
    "We checked {n} seasons.": "Hemos revisado {n} temporadas.",
    "{k} European leagues · {a} to {b}": "{k} ligas europeas · de {a} a {b}",
    "Bottom of the table after ten games. Are you doomed?": "Colista después de diez jornadas. ¿Estás condenado?",
    "Then finished in the bottom three:": "Y acabaron en descenso:",
    "{team}: bottom after 10, finished {o} ({season})": "{team}: colista tras 10, acabó {o} ({season})",
    "escaped": "se salvó", "bottom three": "descenso",
    "Where they finished": "Dónde acabaron",
    "Bottom three": "En descenso", "Escaped": "Se salvaron",
    "All the way to the top half": "Hasta la mitad de arriba",
    "Doomed? Mostly. Not always.": "¿Condenados? Casi siempre. No siempre.",
    "Who's bottom in your league?": "¿Quién es colista en tu liga?",
    "Can they escape?": "¿Se salvará?",
    "Comment the team": "Comenta el equipo",
    "Who's bottom in your league? Can they escape?": "¿Quién es colista en tu liga? ¿Se salvará?",
    "Data: Epifani match database · {k} leagues · {a} to {b} · bottom three of the final table":
        "Datos: base de partidos de Epifani · {k} ligas · de {a} a {b} · tres últimos de la clasificación final",
    "We found the team bottom after 10 games in {n} seasons ({k} European leagues). {d} of {n} finished in the "
    "bottom three. {th} climbed into the top half, best of all {team}: bottom after 10, {o} at the end ({season}).":
        "Buscamos al colista tras 10 jornadas en {n} temporadas ({k} ligas europeas). {d} de {n} acabaron en "
        "descenso. {th} subieron hasta la mitad de arriba; el mejor, {team}: colista tras 10 y {o} al final ({season}).",
    "{d} of {n} finished bottom three. {team} went from bottom to {o}.":
        "{d} de {n} acabaron en descenso. {team} pasó de colista a {o}.",
    "Bottom after 10 games = doomed?": "¿Colista tras 10 jornadas = condenado?",
    "Who's bottom in your league right now? Can they escape?": "¿Quién es colista ahora en tu liga? ¿Se salvará?",
    "Is the team bottom after 10 games doomed?": "¿El colista tras 10 jornadas está condenado?",
})

# ---------------------------------------------------------------- manager_bounce
ES.update({
    "5 games before": "5 partidos antes", "5 games after": "5 partidos después",
    "points per game": "puntos por partido",
    "Sack the manager": "¿Echar al entrenador",
    "= instant bounce?": "= reacción inmediata?",
    "We checked {n} changes after a bad run.": "Hemos revisado {n} cambios tras una mala racha.",
    "{k} leagues · {a} to {b}": "{k} ligas · de {a} a {b}",
    "Sack the manager. Do you get an instant bounce?": "Echas al entrenador. ¿Llega la reacción inmediata?",
    "Changed manager after a bad run": "Cambiaron de entrenador tras una mala racha",
    "More than double. Bounce confirmed?": "Más del doble. ¿Reacción confirmada?",
    "Same bad run, KEPT the manager": "Misma mala racha, MANTUVIERON al entrenador",
    "They bounced too. Bad runs end on their own.": "También mejoraron. Las malas rachas se acaban solas.",
    "Your club's manager:": "El entrenador de tu equipo:",
    "keep or sack?": "¿seguir o fuera?",
    "Comment KEEP or SACK": "Comenta SIGUE o FUERA",
    "Your club's manager. Keep, or sack?": "El entrenador de tu equipo. ¿Sigue, o fuera?",
    "Data: Epifani match database · {k} leagues · bad run = 3 points or fewer in 5 games · points per game, "
    "5 games each side":
        "Datos: base de partidos de Epifani · {k} ligas · mala racha = 3 puntos o menos en 5 partidos · puntos "
        "por partido, 5 partidos antes y después",
    "After a bad run (3 points or fewer in 5 games), {n} teams changed manager: they went from {cb} to {ca} "
    "points per game. Teams on the same bad run that kept their manager went from {kb} to {ka}. The bounce "
    "comes anyway.":
        "Tras una mala racha (3 puntos o menos en 5 partidos), {n} equipos cambiaron de entrenador: pasaron de "
        "{cb} a {ca} puntos por partido. Los que, con la misma racha, mantuvieron al entrenador pasaron de {kb} a "
        "{ka}. La reacción llega igual.",
    "Changed manager: {cb} → {ca} points per game. Kept the manager: {kb} → {ka}.":
        "Cambio de entrenador: {cb} → {ca} puntos por partido. Sin cambio: {kb} → {ka}.",
    "Sack the manager = instant bounce?": "¿Echar al entrenador = reacción inmediata?",
    "Your club's manager: keep or sack?": "El entrenador de tu equipo: ¿sigue o fuera?",
    "Does sacking the manager really work?": "¿Echar al entrenador funciona de verdad?",
})

# ---------------------------------------------------------------- promoted
ES.update({
    "Premier League {seasons}: all three went down.": "Premier League {seasons}: bajaron los tres.",
    " and ": " y ",
    "Promoted teams": "¿Recién ascendidos",
    "= straight back down?": "= vuelta a bajar?",
    "Every promoted team in Europe's top 5 leagues: {n} of them.":
        "Todos los ascendidos en las 5 grandes ligas de Europa: {n}.",
    "{a} to {b}": "de {a} a {b}",
    "Do promoted teams go straight back down?": "¿Los recién ascendidos vuelven a bajar?",
    "Finished in the bottom three:": "Acabaron en descenso:",
    "stayed up": "se salvó",
    "Straight back down, by league": "Vuelta a bajar, por liga",
    "Toughest league to stay up in: {lg}.": "La liga más difícil para salvarse: {lg}.",
    "This season's new boys:": "Los recién llegados de este año:",
    "Your promoted team:": "Tu equipo ascendido:",
    "stay up or go down?": "¿se salva o baja?",
    "Who stays up? Comment": "¿Quién se salva? Coméntalo",
    "Who stays up this season?": "¿Quién se salva este año?",
    "Data: Epifani match database · top 5 leagues · {a} to {b} · bottom three of the final table":
        "Datos: base de partidos de Epifani · 5 grandes ligas · de {a} a {b} · tres últimos de la clasificación final",
    "{d} of {n} promoted teams in Europe's top five leagues ({a} to {b}) finished in the bottom three. By "
    "league: {by}.":
        "{d} de {n} recién ascendidos en las cinco grandes ligas de Europa (de {a} a {b}) acabaron en descenso. "
        "Por liga: {by}.",
    "{d} of {n} finished bottom three.": "{d} de {n} acabaron en descenso.",
    "{teams}: who stays up?": "{teams}: ¿quién se salva?",
    "Will your promoted team stay up?": "¿Se salvará tu equipo ascendido?",
    "Promoted teams = straight back down?": "¿Recién ascendidos = vuelta a bajar?",
    "#football #premierleague #seriea #laliga #bundesliga #footballstats":
        "#futbol #laliga #premierleague #seriea #bundesliga #estadisticas",
})
