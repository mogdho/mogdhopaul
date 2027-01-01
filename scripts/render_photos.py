"""Markup for the travel photos: the tiles on the Photos page and the carousel on the home page."""
import html
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA_WIDTHS = (450, 800)  # made by scripts/photo_sizes.py, beside the 600 and 1200 that the admin uploads

EMPTY = '<p class="empty-note">Photos from the road are on their way.</p>'
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def _date(photo):
    return date.fromisoformat(photo["date"])


def alt_text(photo):
    d = _date(photo)
    when = f"{MONTHS[d.month - 1]} {d.year}"
    if photo.get("place"):
        return f"Travel photo by Mogdho Paul in {photo['place']}, {when}"
    return f"Travel photo by Mogdho Paul, {when}"


def extra_size(photo, width):
    """Address of the copy of a photo that is `width` pixels wide."""
    return f"{photo['thumb'].rsplit('.', 1)[0].removesuffix('-600')}-{width}.webp"


def _srcset(photo):
    """Every size of the photo that exists, smallest first; the browser takes the one that fits."""
    sizes = {600: photo["thumb"], photo["width"]: photo["src"]}
    for width in EXTRA_WIDTHS:
        if (ROOT / extra_size(photo, width).lstrip("/")).exists():
            sizes[width] = extra_size(photo, width)
    return ", ".join(f"{html.escape(src)} {width}w" for width, src in sorted(sizes.items()))


def first_on_home(photos):
    """The photo marked "first_on_home" always opens the home page's carousel; the others keep their order."""
    return sorted(photos, key=lambda p: not p.get("first_on_home"))


def _focus_style(photo):
    """Crop position chosen in the admin; nothing for the default centre."""
    f = photo.get("focus")
    if not f or (f["x"], f["y"]) == (50, 50):
        return ""
    return f'style="object-position: {int(f["x"])}% {int(f["y"])}%" '


def render_items(photos, limit, eager=0):
    """Photos as plain tiles side by side, with nothing written on them; each opens whole (photos.js). The first
    `eager` images load immediately. Each tile has the id that the home page's carousel links to."""
    shown = photos[:limit] if limit else photos
    if not shown:
        return EMPTY
    e = html.escape
    out = []
    for i, p in enumerate(shown):
        load = 'fetchpriority="high" ' if i == 0 and eager else ("" if i < eager else 'loading="lazy" ')
        out.append(
            f'<a class="photo" id="photo-{e(p["id"])}" href="{e(p["src"])}">'
            f'<img src="{e(p["thumb"])}" srcset="{_srcset(p)}" {_focus_style(p)}'
            f'sizes="(min-width: 72rem) 24rem, 33vw" alt="{e(alt_text(p))}" '
            f'width="{p["width"]}" height="{p["height"]}" {load}decoding="async"></a>'
        )
    return "\n".join(out)


ARROW = ('<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.2" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{}"/></svg>')


def render_carousel(photos, link):
    """All photos for the home page's carousel (carousel.js), without frames or stamps. Each photo opens the
    page at `link` at the same photo."""
    if not photos:
        return EMPTY
    e = html.escape
    items = "\n".join(
        f'    <a class="carousel__item" href="{e(link)}#photo-{e(p["id"])}" draggable="false">'
        f'<img src="{e(p["thumb"])}" srcset="{_srcset(p)}" {_focus_style(p)}'
        f'sizes="(min-width: 48rem) 22rem, 60vw" alt="{e(alt_text(p))}" width="{p["width"]}" height="{p["height"]}" '
        'loading="lazy" decoding="async" draggable="false"></a>' for p in first_on_home(photos))
    arrows = "".join(
        f'\n  <button class="carousel__arrow carousel__{name}" type="button" aria-label="{label}">{ARROW.format(path)}</button>'
        for name, label, path in (("back", "Previous photo", "M15 5l-7 7 7 7"), ("next", "Next photo", "M9 5l7 7-7 7"))
    ) if len(photos) > 1 else ""
    return (f'<div class="carousel" role="group" aria-roledescription="carousel" aria-label="Travel photos">\n'
            f'  <div class="carousel__stage">\n{items}\n  </div>{arrows}\n</div>')
