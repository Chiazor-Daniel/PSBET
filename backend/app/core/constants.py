"""
Application Constants
Games list, deposit packages, and other static data
"""

# PlayStation and Mobile Games
PS_GAMES = [
    # ========== PLAYSTATION GAMES ==========
    # Sports
    {"id": "fc25", "name": "EA Sports FC 25", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "nba2k25", "name": "NBA 2K25", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "madden25", "name": "Madden NFL 25", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "mlb24", "name": "MLB The Show 24", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "ufc5", "name": "UFC 5", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "nhl25", "name": "NHL 25", "category": "Sports", "platform": "PlayStation", "popular": False},
    {"id": "pga2k23", "name": "PGA Tour 2K23", "category": "Sports", "platform": "PlayStation", "popular": False},
    {"id": "wwe2k24", "name": "WWE 2K24", "category": "Sports", "platform": "PlayStation", "popular": False},
    
    # Fighting
    {"id": "tekken8", "name": "Tekken 8", "category": "Fighting", "platform": "PlayStation", "popular": True},
    {"id": "sf6", "name": "Street Fighter 6", "category": "Fighting", "platform": "PlayStation", "popular": True},
    {"id": "mk1", "name": "Mortal Kombat 1", "category": "Fighting", "platform": "PlayStation", "popular": True},
    {"id": "ggst", "name": "Guilty Gear Strive", "category": "Fighting", "platform": "PlayStation", "popular": False},
    {"id": "dbfz", "name": "Dragon Ball FighterZ", "category": "Fighting", "platform": "PlayStation", "popular": False},
    {"id": "granblue", "name": "Granblue Fantasy Versus: Rising", "category": "Fighting", "platform": "PlayStation", "popular": False},
    
    # FPS/Shooters
    {"id": "cod_bo6", "name": "Call of Duty: Black Ops 6", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "cod_mw3", "name": "Call of Duty: MW3", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "warzone", "name": "Call of Duty: Warzone", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "apex", "name": "Apex Legends", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "fortnite", "name": "Fortnite", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "r6siege", "name": "Rainbow Six Siege", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "overwatch2", "name": "Overwatch 2", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "destiny2", "name": "Destiny 2", "category": "FPS", "platform": "PlayStation", "popular": False},
    {"id": "helldivers2", "name": "Helldivers 2", "category": "FPS", "platform": "PlayStation", "popular": True},
    
    # Racing
    {"id": "gt7", "name": "Gran Turismo 7", "category": "Racing", "platform": "PlayStation", "popular": True},
    {"id": "nfs_unbound", "name": "Need for Speed Unbound", "category": "Racing", "platform": "PlayStation", "popular": True},
    {"id": "f1_24", "name": "F1 24", "category": "Racing", "platform": "PlayStation", "popular": True},
    {"id": "forza", "name": "Forza Horizon 5", "category": "Racing", "platform": "PlayStation", "popular": False},
    
    # Battle Royale
    {"id": "pubg", "name": "PUBG: Battlegrounds", "category": "Battle Royale", "platform": "PlayStation", "popular": True},
    {"id": "fall_guys", "name": "Fall Guys", "category": "Battle Royale", "platform": "PlayStation", "popular": False},
    
    # Action/Adventure
    {"id": "gta5", "name": "GTA V Online", "category": "Action", "platform": "PlayStation", "popular": True},
    {"id": "rdr2", "name": "Red Dead Redemption 2 Online", "category": "Action", "platform": "PlayStation", "popular": False},
    
    # Strategy/MOBA
    {"id": "rocket_league", "name": "Rocket League", "category": "Sports", "platform": "PlayStation", "popular": True},
    
    # ========== MOBILE GAMES ==========
    # Battle Royale / Shooters (Mobile)
    {"id": "pubg_mobile", "name": "PUBG Mobile", "category": "Battle Royale", "platform": "Mobile", "popular": True},
    {"id": "cod_mobile", "name": "Call of Duty: Mobile", "category": "FPS", "platform": "Mobile", "popular": True},
    {"id": "free_fire", "name": "Free Fire", "category": "Battle Royale", "platform": "Mobile", "popular": True},
    {"id": "apex_mobile", "name": "Apex Legends Mobile", "category": "Battle Royale", "platform": "Mobile", "popular": True},
    
    # MOBA (Mobile)
    {"id": "mobile_legends", "name": "Mobile Legends: Bang Bang", "category": "MOBA", "platform": "Mobile", "popular": True},
    {"id": "wild_rift", "name": "League of Legends: Wild Rift", "category": "MOBA", "platform": "Mobile", "popular": True},
    {"id": "arena_of_valor", "name": "Arena of Valor", "category": "MOBA", "platform": "Mobile", "popular": True},
    
    # Sports (Mobile)
    {"id": "fifa_mobile", "name": "FIFA Mobile", "category": "Sports", "platform": "Mobile", "popular": True},
    {"id": "efootball_mobile", "name": "eFootball Mobile", "category": "Sports", "platform": "Mobile", "popular": True},
    {"id": "nba2k_mobile", "name": "NBA 2K Mobile", "category": "Sports", "platform": "Mobile", "popular": True},
    
    # Battle/Strategy (Mobile)
    {"id": "clash_royale", "name": "Clash Royale", "category": "Strategy", "platform": "Mobile", "popular": True},
    {"id": "brawl_stars", "name": "Brawl Stars", "category": "Action", "platform": "Mobile", "popular": True},
]

# Deposit Packages
DEPOSIT_PACKAGES = {
    "small": {"amount": 10.0, "bonus": 0},
    "medium": {"amount": 25.0, "bonus": 2.5},
    "large": {"amount": 50.0, "bonus": 7.5},
    "premium": {"amount": 100.0, "bonus": 20.0}
}


def get_game_name(game_id: str) -> str:
    """Get game name by ID"""
    for game in PS_GAMES:
        if game["id"] == game_id:
            return game["name"]
    return "Unknown Game"


def get_game_by_id(game_id: str) -> dict:
    """Get full game info by ID"""
    for game in PS_GAMES:
        if game["id"] == game_id:
            return game
    return None

