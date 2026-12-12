"""Share cards (og.jpg, 1200x630) for the main pages: what shows when someone posts a link.

Usage:  python -m scripts.page_images
Run it by hand after changing a card below, your portrait or the photos, then commit the new og.jpg
files. Blog posts make their own cards (post_images.py); each tool keeps the og.jpg in its folder.
Needs Chrome (or Chromium) and Pillow, like post_images.py.
"""
import html
import json
import sys
import tempfile
from pathlib import Path

from scripts.post_images import find_chrome, render

ROOT = Path(__file__).resolve().parent.parent

# folder ("" is the home page): label, big title, one line, and the prints beside it
CARDS = {
    "": ("Developer & SEO", "Mogdho Paul", "Small web tools, automations and SEO, from Bangladesh.", "portrait"),
    "about": ("About", "About me", "The story of Mogdho Paul: Brahmanbaria, Dhaka, code, SEO and a camera.", "portrait"),
    "projects": ("Projects", "Free tools", "Small Windows apps, Chrome extensions and web tools. All free.", None),
    "services": ("SEO · AEO · GEO", "SEO services", "Get found on Google, and inside the answers people get from AI.", None),
    "photos": ("Photos", "Travel photos", "Old towns, cities and quiet places.", "photos"),
    "blog": ("Blog", "Plain fixes", "Short how-to articles for Windows, Chrome and money matters.", None),
}

CSS = """
@font-face { font-family: "Card Serif"; src: url("ROOT_URL/fonts/young-serif-400.woff2"); }
@font-face { font-family: "Card Sans"; src: url("ROOT_URL/fonts/schibsted-grotesk.woff2"); font-weight: 400 700; }
@font-face { font-family: "Card Mono"; src: url("ROOT_URL/fonts/share-tech-mono-400.woff2"); }
html, body { margin: 0; width: 1200px; height: 630px; overflow: hidden; }
body { position: relative; color: #fdfdfe; background: #0072ce; background-size: 28px 28px; background-image:
  linear-gradient(rgba(255,255,255,.07) 1px, transparent 1px),
  linear-gradient(90deg, rgba(255,255,255,.07) 1px, transparent 1px); }
.brand { position: absolute; left: 83px; top: 64px; font: 400 30px "Card Serif"; }
.kicker { position: absolute; right: 78px; top: 74px; font: 400 22px "Card Mono"; letter-spacing: .28em;
          text-transform: uppercase; }
.text { position: absolute; left: 80px; top: 200px; }
h1 { margin: 0; font: 400 132px/1.05 "Card Serif"; letter-spacing: -.015em; white-space: nowrap; }
.with-prints h1 { font-size: 104px; }
p { margin: 22px 0 0 3px; width: 780px; font: 400 34px/1.45 "Card Sans"; }
.with-prints p { width: 600px; }
.stamp { position: absolute; left: 83px; bottom: 62px; padding: 10px 20px; border: 5px double #fdfdfe;
         font: 400 21px "Card Mono"; letter-spacing: .18em; text-transform: uppercase; transform: rotate(-1.5deg); }
.print { position: absolute; box-sizing: border-box; padding: 10px; background: #fff; box-shadow: 0 10px 30px rgba(4,16,36,.35); }
.print img { display: block; width: 100%; height: 100%; object-fit: cover; }
"""
PORTRAIT = [(800, 150, 310, 388, 2)]                                        # left, top, width, height, tilt
PRINTS = [(830, 130, 215, 270, -4), (965, 235, 205, 258, 3), (790, 345, 190, 238, 2)]


def card_html(folder, root):
    kicker, title, line, beside = CARDS[folder]
    url, prints = root.as_uri(), ""
    if beside == "portrait":
        pictures = list(zip(["/mogdhopaul.jpeg"], PORTRAIT))
    elif beside == "photos":
        photos = json.loads((root / "content" / "photos.json").read_text(encoding="utf-8"))
        newest = sorted(photos, key=lambda p: p["date"], reverse=True)
        pictures = list(zip([p["thumb"] for p in newest], PRINTS))
    else:
        pictures = []
    for src, (left, top, width, height, tilt) in pictures:
        prints += (f'<div class="print" style="left:{left}px;top:{top}px;width:{width}px;height:{height}px;'
                   f'transform:rotate({tilt}deg)"><img src="{url}{src}"></div>')
    address = "mogdhopaul.com" + (f"/{folder}" if folder else "")
    return (f'<!doctype html><meta charset="utf-8"><style>{CSS.replace("ROOT_URL", url)}</style>'
            f'<body class="{"with-prints" if pictures else ""}"><div class="brand">Mogdho Paul</div>'
            f'<div class="kicker">{html.escape(kicker)}</div>'
            f'<div class="text"><h1>{html.escape(title)}</h1><p>{html.escape(line)}</p></div>'
            f'{prints}<div class="stamp">{address}</div></body>')


def main(root=ROOT):
    chrome = find_chrome()
    try:
        from PIL import Image
    except ImportError:
        Image = None
    if not chrome or Image is None:
        print("Nothing made: needs Chrome and Pillow (pip install pillow).", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        for folder in CARDS:
            page, png = Path(tmp) / "card.html", Path(tmp) / "card.png"
            page.write_text(card_html(folder, root), encoding="utf-8")
            render(chrome, page, png)
            with Image.open(png) as im:
                im.convert("RGB").save(root / folder / "og.jpg", "JPEG", quality=86, optimize=True, progressive=True)
            print(f"Made /{folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
