"""
Club names as fans say them, and their main kit colour, for the reels' animations (no logos: just a
colour chip next to the name). Keys are the names in the league files; a club missing here keeps its
file name and a neutral colour.
"""
NEUTRAL = (120, 120, 132)

NAMES = {
    "Ath Madrid": "Atlético Madrid", "Ath Bilbao": "Athletic Club", "Sociedad": "Real Sociedad",
    "Espanol": "Espanyol", "Vallecano": "Rayo Vallecano", "Celta": "Celta Vigo", "Alaves": "Alavés",
    "Cadiz": "Cádiz", "Almeria": "Almería", "La Coruna": "Deportivo", "Leganes": "Leganés",
    "Malaga": "Málaga", "Ein Frankfurt": "Eintracht Frankfurt", "M'gladbach": "Gladbach", "FC Koln": "Köln",
    "Greuther Furth": "Greuther Fürth", "Paris SG": "PSG", "St Etienne": "Saint-Étienne",
    "Sp Lisbon": "Sporting CP", "Sp Braga": "Braga", "Guimaraes": "Vitória SC", "Famalicao": "Famalicão",
    "Pacos Ferreira": "Paços Ferreira", "Buyuksehyr": "Başakşehir", "Ad. Demirspor": "Adana Demirspor",
    "Goztep": "Göztepe", "Fenerbahce": "Fenerbahçe", "Besiktas": "Beşiktaş", "Ankaragucu": "Ankaragücü",
    "Karagumruk": "Karagümrük", "Kasimpasa": "Kasımpaşa", "Genclerbirligi": "Gençlerbirliği",
    "Eyupspor": "Eyüpspor", "Nott'm Forest": "Nottingham Forest", "St. Gilloise": "Union SG",
    "PSV Eindhoven": "PSV", "For Sittard": "Fortuna Sittard", "Nijmegen": "NEC",
    "SK Rapid": "Rapid Wien", "Austria Vienna": "Austria Wien", "Zurich": "FC Zürich",
}

_C = {
    # England
    "Arsenal": (239, 1, 7), "Aston Villa": (149, 191, 229), "Bournemouth": (218, 41, 28),
    "Brentford": (227, 6, 19), "Brighton": (0, 87, 184), "Burnley": (108, 29, 69), "Chelsea": (3, 70, 148),
    "Crystal Palace": (27, 69, 143), "Everton": (0, 51, 153), "Fulham": (230, 230, 230), "Leeds": (255, 205, 0),
    "Leicester": (0, 83, 160), "Liverpool": (200, 16, 46), "Luton": (247, 143, 30), "Man City": (108, 171, 221),
    "Man United": (218, 41, 28), "Newcastle": (240, 240, 240), "Norwich": (255, 242, 0),
    "Nott'm Forest": (221, 0, 0), "Sheffield United": (238, 39, 55), "Southampton": (215, 25, 32),
    "Sunderland": (235, 23, 47), "Tottenham": (240, 240, 240), "Watford": (251, 238, 35),
    "West Ham": (122, 38, 58), "Wolves": (253, 185, 19), "Ipswich": (0, 87, 168),
    # Spain
    "Alaves": (0, 82, 159), "Ath Bilbao": (238, 37, 35), "Ath Madrid": (203, 53, 36), "Barcelona": (165, 0, 68),
    "Betis": (0, 149, 76), "Celta": (138, 195, 238), "Espanol": (0, 122, 201), "Getafe": (0, 93, 170),
    "Girona": (205, 33, 42), "Las Palmas": (255, 230, 0), "Mallorca": (226, 6, 19), "Osasuna": (210, 0, 42),
    "Real Madrid": (240, 240, 240), "Sevilla": (240, 240, 240), "Sociedad": (0, 103, 177),
    "Valencia": (240, 240, 240), "Valladolid": (146, 31, 133), "Vallecano": (240, 240, 240),
    "Villarreal": (255, 230, 0), "Cadiz": (255, 222, 0), "Granada": (213, 0, 50), "Elche": (0, 133, 63),
    # Italy
    "Atalanta": (30, 113, 184), "Bologna": (162, 28, 38), "Cagliari": (173, 0, 47), "Como": (0, 76, 152),
    "Empoli": (0, 89, 175), "Fiorentina": (72, 46, 146), "Genoa": (171, 29, 46), "Inter": (0, 104, 168),
    "Juventus": (240, 240, 240), "Lazio": (135, 206, 235), "Lecce": (255, 220, 0), "Milan": (251, 9, 11),
    "Monza": (228, 0, 43), "Napoli": (18, 160, 215), "Parma": (255, 230, 0), "Roma": (142, 31, 47),
    "Salernitana": (138, 21, 56), "Sampdoria": (0, 89, 168), "Sassuolo": (0, 165, 81), "Torino": (138, 30, 3),
    "Udinese": (240, 240, 240), "Venezia": (240, 128, 0), "Verona": (255, 221, 0), "Cremonese": (196, 22, 28),
    # Germany
    "Augsburg": (186, 55, 51), "Bayern Munich": (220, 5, 45), "Bochum": (0, 86, 162), "Dortmund": (253, 225, 0),
    "Ein Frankfurt": (225, 0, 15), "FC Koln": (237, 28, 36), "Freiburg": (230, 0, 50), "Hamburg": (0, 92, 169),
    "Heidenheim": (227, 0, 15), "Hertha": (0, 91, 169), "Hoffenheim": (23, 92, 168), "Leverkusen": (227, 34, 25),
    "M'gladbach": (240, 240, 240), "Mainz": (237, 28, 36), "RB Leipzig": (221, 1, 63), "Schalke 04": (0, 75, 156),
    "St Pauli": (98, 64, 50), "Stuttgart": (227, 34, 25), "Union Berlin": (235, 25, 35),
    "Werder Bremen": (29, 144, 83), "Wolfsburg": (101, 179, 46), "Holstein Kiel": (0, 84, 159),
    # France
    "Lens": (255, 214, 0), "Lille": (226, 0, 26), "Lyon": (240, 240, 240), "Marseille": (44, 191, 239),
    "Monaco": (226, 0, 26), "Nantes": (252, 228, 0), "Nice": (213, 0, 50), "Paris SG": (0, 65, 112),
    "Reims": (238, 34, 43), "Rennes": (226, 0, 26), "St Etienne": (0, 151, 68), "Strasbourg": (0, 158, 224),
    "Toulouse": (99, 49, 140), "Brest": (227, 6, 19), "Montpellier": (0, 51, 153), "Lorient": (243, 120, 30),
    "Auxerre": (0, 105, 180), "Angers": (240, 240, 240), "Le Havre": (0, 112, 186),
    # Netherlands, Portugal, Scotland
    "Ajax": (210, 18, 46), "Feyenoord": (230, 0, 18), "PSV Eindhoven": (237, 28, 36), "AZ Alkmaar": (219, 0, 0),
    "Twente": (228, 0, 15), "Utrecht": (225, 0, 26), "Benfica": (232, 0, 30), "Porto": (0, 66, 140),
    "Sp Lisbon": (0, 132, 75), "Sp Braga": (219, 0, 21), "Guimaraes": (240, 240, 240),
    "Celtic": (0, 135, 81), "Rangers": (27, 69, 143), "Aberdeen": (200, 16, 46), "Hearts": (128, 27, 48),
    "Hibernian": (0, 112, 60),
    # Turkey, Austria, Belgium, Switzerland
    "Galatasaray": (169, 4, 50), "Fenerbahce": (0, 33, 105), "Besiktas": (240, 240, 240),
    "Trabzonspor": (128, 0, 64), "Buyuksehyr": (237, 112, 0), "Salzburg": (220, 5, 45),
    "Sturm Graz": (240, 240, 240), "SK Rapid": (0, 133, 63), "LASK": (240, 240, 240),
    "Club Brugge": (0, 104, 183), "Anderlecht": (91, 44, 134), "Genk": (0, 82, 164), "Gent": (0, 82, 160),
    "Antwerp": (226, 0, 26), "Standard": (226, 0, 26), "St. Gilloise": (255, 220, 0),
    "Young Boys": (255, 220, 0), "Basel": (220, 0, 40), "Servette": (128, 0, 32), "Lugano": (20, 20, 20),
}


def name(team: str) -> str:
    return NAMES.get(team, team)


def colour(team: str) -> tuple:
    return _C.get(team, NEUTRAL)
