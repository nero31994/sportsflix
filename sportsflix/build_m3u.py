import asyncio
from pathlib import Path
from urllib.parse import urlparse

import httpx
from playwright.async_api import async_playwright

from sportsflix.roxie import scrape, urls

OUTPUT = Path("roxie.m3u")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
REFERRER = "https://roxiestreams.su"
CHECK_HEADERS = {
    "User-Agent": UA,
    "Referer": REFERRER + "/",
    "Origin": REFERRER,
    "Accept": "*/*",
}


def is_playable(url: str, client: httpx.Client) -> bool:
    """True only if the host returns an HLS playlist (HTTP 200 + #EXTM3U)."""
    try:
        resp = client.get(url, headers=CHECK_HEADERS, timeout=10)
    except httpx.HTTPError:
        return False
    return resp.status_code == 200 and resp.text.lstrip().startswith("#EXTM3U")


def build_playlist(entries: dict) -> str:
    lines = ["#EXTM3U"]
    kept = 0
    dropped = 0

    with httpx.Client(follow_redirects=True) as client:
        for key, entry in sorted(entries.items()):
            url = entry.get("url")
            if not url:
                continue

            if not is_playable(url, client):
                dropped += 1
                print(f"Dropped (not playable): {key}")
                continue

            kept += 1
            name = key.split("] ", 1)[1] if "] " in key else key
            name = name.removesuffix(" (ROXIE)")
            group = key[1:].split("]", 1)[0] if key.startswith("[") else "Live Event"

            ph_time = entry.get("ph_time")
            title = f"{name} ({ph_time})" if ph_time else name

            logo = entry.get("logo") or ""
            tvg_id = entry.get("id") or "Live.Event.us"

            lines.append(
                f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{title}" '
                f'tvg-logo="{logo}" group-title="{group}",{title}'
            )
            lines.append(f"#EXTVLCOPT:http-user-agent={UA}")
            lines.append(f"#EXTVLCOPT:http-referrer={REFERRER}")
            lines.append(f"#EXTVLCOPT:http-origin={REFERRER}")
            lines.append(url)

    print(f"Playable: {kept}, dropped: {dropped}")
    return "\n".join(lines) + "\n"


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            await scrape(browser)
        finally:
            await browser.close()

    playlist = build_playlist(urls)
    OUTPUT.write_text(playlist, encoding="utf-8")

    count = playlist.count("#EXTINF")
    print(f"Wrote {count} stream(s) to {OUTPUT}")


if __name__ == "__main__":
    asyncio.run(main())
