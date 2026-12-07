"""
Temporary lifestyle images cut from the approved page designs (client decision, 2026-12-05).

    backend/.venv/Scripts/python scripts/crop_reference_images.py

The designs live in brand/reference-mockups/. The crops are stand-ins until the real
photography arrives; upload those in the admin (Content → Media slots) and the site
uses them instead. Product and collection pictures always stay the real product renders.
"""

from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "brand" / "reference-mockups"
OUT = ROOT / "frontend" / "public" / "images" / "ref"

# name: (design, (left, top, right, bottom))
CROPS = {
    "about-hero": ("12.png", (40, 86, 624, 364)),
    "craft-wood": ("12.png", (496, 404, 1018, 552)),
    "craft-leather": ("12.png", (40, 572, 565, 724)),
    "craft-nameplate": ("12.png", (502, 744, 1018, 895)),
    "nameplate-banner": ("12.png", (40, 1096, 1018, 1282)),
    "craft-brass": ("3.png", (368, 1082, 660, 1144)),
    "corporate-hero": ("8.png", (0, 74, 758, 377)),
    "nameplate-photo": ("9.png", (609, 226, 1405, 813)),
    "order-desk": ("18.png", (0, 840, 1199, 1115)),
    "hero-dark": ("15.png", (0, 77, 1536, 814)),
    "hero-light": ("16.png", (0, 78, 1536, 826)),
}

# Temporary set-card photos from the home design (25.png), until the real photography arrives.
# `manage.py seed_demo_shop` puts them on the sets' "card photo". name: (design, box)
CARDS_OUT = ROOT / "backend" / "seed" / "demo" / "cards"
CARD_CROPS = {
    "filora": ("25.png", (26, 347, 341, 560)),
    "leyenda-12": ("25.png", (358, 347, 669, 560)),
    "leyenda-14": ("25.png", (685, 347, 1000, 560)),
    "trust": ("25.png", (26, 748, 341, 960)),
    "lilac": ("25.png", (358, 748, 669, 960)),
    "cardian-pino": ("25.png", (685, 748, 1000, 960)),
}

# Design text baked into a crop, painted out with the wall around it (crop coordinates).
TEXT_BOXES = {
    "corporate-hero": [(500, 40, 758, 192), (600, 192, 758, 214)],
    "order-desk": [(288, 22, 912, 92), (402, 104, 798, 142)],
    "hero-dark": [(866, 40, 1498, 398), (18, 636, 248, 714), (1432, 660, 1498, 706)],
    "hero-light": [(866, 40, 1498, 398), (18, 636, 248, 714), (1432, 660, 1498, 706)],
}

# Large painted areas get a soft blur so they read as diffuse wall light.
SOFTEN = {"hero-dark", "hero-light", "corporate-hero"}


def save(im: Image.Image, name: str):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.webp"
    im.convert("RGB").save(path, "WEBP", quality=86, method=6)
    print(f"{path.relative_to(ROOT)}  {im.width}x{im.height}  {path.stat().st_size // 1024} KB")


def fill_box(im: Image.Image, box) -> Image.Image:
    """Paint a box with a vertical blend of the rows just above and below it."""
    im = im.convert("RGB")
    left, top, right, bottom = box
    px = im.load()
    for x in range(left, min(right, im.width)):
        a, b = px[x, max(0, top - 1)], px[x, min(im.height - 1, bottom)]
        for y in range(top, bottom):
            t = (y - top) / max(1, bottom - top)
            px[x, y] = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return im


def soften(im: Image.Image, box, radius=16, feather=24) -> Image.Image:
    """Blur a painted box, feathering into the photo around it."""
    left, top, right, bottom = box
    mask = Image.new("L", im.size)
    mask.paste(255, (left, top, right, bottom))
    mask = mask.filter(ImageFilter.GaussianBlur(feather))
    return Image.composite(im.filter(ImageFilter.GaussianBlur(radius)), im, mask)


def blank_engraving(im: Image.Image, box) -> Image.Image:
    """Remove the gold sample text from the nameplate so the site can engrave live text."""
    im = im.convert("RGB")
    region = im.crop(box)
    mask = Image.new("L", region.size)
    src, m = region.load(), mask.load()
    for y in range(region.height):
        for x in range(region.width):
            r, g, b = src[x, y]
            if r > 95 and r - b > 40:  # gold strokes on the dark leather
                m[x, y] = 255
    mask = mask.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.5))
    leather = region.filter(ImageFilter.MedianFilter(25))
    for _ in range(2):
        leather = leather.filter(ImageFilter.MedianFilter(25))
    region = Image.composite(leather, region, mask)
    im.paste(region, box[:2])
    return im


def main():
    for name, (design, box) in CROPS.items():
        im = Image.open(SRC / design).crop(box)
        if name == "nameplate-photo":
            im = blank_engraving(im, (300, 220, 520, 330))
        for box in TEXT_BOXES.get(name, []):
            im = fill_box(im, box)
            if name in SOFTEN:
                im = soften(im, box)
        save(im, name)
    CARDS_OUT.mkdir(parents=True, exist_ok=True)
    for name, (design, box) in CARD_CROPS.items():
        im = Image.open(SRC / design).convert("RGB").crop(box)
        # The mockup is small: double it so cards stay smooth at 3 columns.
        im = im.resize((im.width * 2, im.height * 2), Image.Resampling.LANCZOS)
        im.save(CARDS_OUT / f"{name}.webp", "WEBP", quality=88, method=6)


if __name__ == "__main__":
    main()
