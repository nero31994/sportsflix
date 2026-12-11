import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

from sportsflix.roxie import scrape, urls

OUTPUT = Path("roxie.m3u")


def build_playlist(entries: dict) -> str:
    lines = ["#EXTM3U"]

    for key, entry in sorted(entries.items()):
        url = entry.get("url")
        if not url:
            continue

        # key looks like "[NBA] Lakers vs Celtics (ROXIE)"
        name = key.split("] ", 1)[1] if "] " in key else key
        name = name.removesuffix(" (ROXIE)")

        group = key[1:].split("]", 1)[0] if key.startswith("[") else "Live Event"

        ph_time = entry.get("ph_time")
        title = f"{name} (PH {ph_time})" if ph_time else name

        logo = entry.get("logo") or ""
        tvg_id = entry.get("id") or "Live.Event.us"

        lines.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-logo="{logo}" '
            f'group-title="{group}",{title}'
        )
        lines.append(f"#EXTVLCOPT:http-referrer={entry.get('base', '')}/")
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
