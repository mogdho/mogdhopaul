"""Small copies of the travel photos, so a phone never downloads a bigger picture than it can show.

    python -m scripts.photo_sizes

The admin uploads each photo 1200 and 600 pixels wide. This adds <name>-450.webp and <name>-800.webp beside them
when they are missing. It runs before every build (.github/workflows/build.yml) and needs Pillow."""
import sys

from scripts.content import load_content
from scripts.render_photos import EXTRA_WIDTHS, ROOT, extra_size


def main():
    from PIL import Image
    made = 0
    for photo in load_content(ROOT)["photos"]:
        for width in EXTRA_WIDTHS:
            out = ROOT / extra_size(photo, width).lstrip("/")
            source = ROOT / photo["src"].lstrip("/")
            if out.exists() or not source.exists() or photo["width"] <= width:
                continue
            with Image.open(source) as im:
                height = round(im.height * width / im.width)
                im.convert("RGB").resize((width, height), Image.LANCZOS).save(out, "WEBP", quality=78, method=6)
            made += 1
    print(f"Made {made} photo size(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
