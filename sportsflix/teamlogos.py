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
from PIL import Image, ImageDraw, ImageFont

LOGO_DIR = Path("logos")
RAW_BASE = "https://raw.githubusercontent.com/nero31994/sportsflix-logos/main/logos"
TEAM_LOGO = "https://a.espncdn.com/i/teamlogos/{league}/500/{code}.png"
SIZE = (400, 200)
SLOT = (160, 160)
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]


def _font(size: int):
    for path in FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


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


def sport_logo(name: str, label: str) -> str:
    """Build (once) a plain badge PNG for a whole category and return its URL."""
    name_file = f"{name}.png"
    path = LOGO_DIR / name_file

    if not path.exists():
        canvas = Image.new("RGBA", SIZE, (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        font = _font(56)
        x0, y0, x1, y1 = draw.textbbox((0, 0), label, font=font)
        tw, th = x1 - x0, y1 - y0
        draw.text(
            (SIZE[0] // 2 - tw // 2 - x0, SIZE[1] // 2 - th // 2 - y0),
            label,
            font=font,
            fill="white",
        )
        LOGO_DIR.mkdir(exist_ok=True)
        canvas.save(path)

    return f"{RAW_BASE}/{name_file}"


def matchup_logo(sport: str, event: str) -> str | None:
    """Build (once) a PNG with both team logos and 'vs', return its URL or None."""
    badges = {
        "Fighting": ("fighting", "FIGHT"),
        "Racing": ("racing", "RACING"),
        "Soccer": ("soccer", "SOCCER"),
    }
    if sport in badges:
        name, label = badges[sport]
        return sport_logo(name, label)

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

        # Team logos centered at x=100 and x=300
        canvas.paste(
            left_img,
            (100 - left_img.width // 2, (SIZE[1] - left_img.height) // 2),
            left_img,
        )
        canvas.paste(
            right_img,
            (300 - right_img.width // 2, (SIZE[1] - right_img.height) // 2),
            right_img,
        )

        # "vs" centered between them
        draw = ImageDraw.Draw(canvas)
        font = _font(44)
        x0, y0, x1, y1 = draw.textbbox((0, 0), "vs", font=font)
        tw, th = x1 - x0, y1 - y0
        draw.text(
            (200 - tw // 2 - x0, 100 - th // 2 - y0),
            "vs",
            font=font,
            fill="white",
        )

        LOGO_DIR.mkdir(exist_ok=True)
        canvas.save(path)

    return f"{RAW_BASE}/{name}"
