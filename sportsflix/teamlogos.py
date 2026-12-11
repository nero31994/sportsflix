NBA = {
    "Atlanta Hawks": "atl", "Boston Celtics": "bos", "Brooklyn Nets": "bkn",
    "Charlotte Hornets": "cha", "Chicago Bulls": "chi", "Cleveland Cavaliers": "cle",
    "Dallas Mavericks": "dal", "Denver Nuggets": "den", "Detroit Pistons": "det",
    "Golden State Warriors": "gs", "Houston Rockets": "hou", "Indiana Pacers": "ind",
    "Los Angeles Clippers": "lac", "Los Angeles Lakers": "lal", "Memphis Grizzlies": "mem",
    "Miami Heat": "mia", "Milwaukee Bucks": "mil", "Minnesota Timberwolves": "min",
    "New Orleans Pelicans": "no", "New York Knicks": "ny", "Oklahoma City Thunder": "okc",
    "Orlando Magic": "orl", "Philadelphia 76ers": "phi", "Phoenix Suns": "phx",
    "Portland Trail Blazers": "por", "Sacramento Kings": "sac", "San Antonio Spurs": "sa",
    "Toronto Raptors": "tor", "Utah Jazz": "utah", "Washington Wizards": "wsh",
}

NHL = {
    "Anaheim Ducks": "ana", "Boston Bruins": "bos", "Buffalo Sabres": "buf",
    "Calgary Flames": "cgy", "Carolina Hurricanes": "car", "Chicago Blackhawks": "chi",
    "Colorado Avalanche": "col", "Columbus Blue Jackets": "cbj", "Dallas Stars": "dal",
    "Detroit Red Wings": "det", "Edmonton Oilers": "edm", "Florida Panthers": "fla",
    "Los Angeles Kings": "la", "Minnesota Wild": "min", "Montreal Canadiens": "mtl",
    "Nashville Predators": "nsh", "New Jersey Devils": "nj", "New York Islanders": "nyi",
    "New York Rangers": "nyr", "Ottawa Senators": "ott", "Philadelphia Flyers": "phi",
    "Pittsburgh Penguins": "pit", "San Jose Sharks": "sj", "Seattle Kraken": "sea",
    "St. Louis Blues": "stl", "Tampa Bay Lightning": "tb", "Toronto Maple Leafs": "tor",
    "Utah Mammoth": "uta", "Vancouver Canucks": "van", "Vegas Golden Knights": "vgk",
    "Washington Capitals": "wsh", "Winnipeg Jets": "wpg",
}

LEAGUES = {"NBA": ("nba", NBA), "NHL": ("nhl", NHL)}

from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image

LOGO_DIR = Path("logos")
RAW_BASE = "https://raw.githubusercontent.com/nero31994/sportsflix/main/logos"
TEAM_LOGO = "https://a.espncdn.com/i/teamlogos/{league}/500/{code}.png"
SIZE = (400, 200)
SLOT = (190, 190)


def _team_image(league: str, code: str) -> Image.Image:
    resp = httpx.get(
        TEAM_LOGO.format(league=league, code=code),
        timeout=10,
        follow_redirects=True,
    )
    resp.raise_for_status()
    img = Image.open(BytesIO(resp.content)).convert("RGBA")
    img.thumbnail(SLOT)
    return img


def matchup_logo(sport: str, event: str) -> str | None:
    """Build (once) a PNG with both team logos and return its URL, or None."""
    if sport not in LEAGUES or " vs " not in event:
        return None

    league, teams = LEAGUES[sport]
    left, right = (part.strip() for part in event.split(" vs ", 1))
    a, b = teams.get(left), teams.get(right)

    if not a or not b:
        return None

    name = f"{league}-{a}-{b}.png"
    path = LOGO_DIR / name

    if not path.exists():
        try:
            left_img = _team_image(league, a)
            right_img = _team_image(league, b)
        except Exception:
            return None

        canvas = Image.new("RGBA", SIZE, (0, 0, 0, 0))
        canvas.paste(left_img, (5, (SIZE[1] - left_img.height) // 2), left_img)
        canvas.paste(
            right_img,
            (SIZE[0] - right_img.width - 5, (SIZE[1] - right_img.height) // 2),
            right_img,
        )
        LOGO_DIR.mkdir(exist_ok=True)
        canvas.save(path)

    return f"{RAW_BASE}/{name}"
