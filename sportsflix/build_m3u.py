import asyncio
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import async_playwright

from sportsflix.roxie import scrape, urls

OUTPUT = Path("roxie.m3u")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"


def build_playlist(entries: dict) -> str:
    lines = ["#EXTM3U"]

    for key, entry in sorted(entries.items()):
        url = entry.get("url")
        if not url:
            continue

        name = key.split("] ", 1)[1] if "] " in key else key
        name = name.removesuffix(" (ROXIE)")
        group = key[1:].split("]", 1)[0] if key.startswith("[") else "Live Event"

        ph_time = entry.get("ph_time")
        title = f"{name} ({ph_time})" if ph_time else name

        logo = entry.get("logo") or ""
        tvg_id = entry.get("id") or "Live.Event.us"

        link = entry.get("link") or ""
        parsed = urlparse(link)
        origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else ""

        lines.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{title}" '
            f'tvg-logo="{logo}" group-title="{group}",{title}'
        )
        lines.append(f"#EXTVLCOPT:http-user-agent={UA}")
        if link:
            lines.append(f"#EXTVLCOPT:http-referrer={link}")
        if origin:
            lines.append(f"#EXTVLCOPT:http-origin={origin}")
        lines.append(url)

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
