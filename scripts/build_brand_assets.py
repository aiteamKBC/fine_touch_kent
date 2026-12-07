"""
Build the web logo assets from the client's original in brand/source/.

    backend/.venv/Scripts/python scripts/build_brand_assets.py

The original logo is white "Kent" with an orange bird and "Fine Touch" script. On the
site the orange accent is shown in the site's gold (client decision, 2026-12-05):

* kent-logo-on-dark.png  — white "Kent" + gold #C9A45C accent (dark theme, emails, admin dark)
* kent-logo-on-light.png — black "Kent" + gold #9C7A35 accent (light theme, admin light)
* favicon-32.png, apple-touch-icon.png, kent-icon.png — the gold bird on the dark background

Both versions come from kent-logo-color-on-black.png, the only original that tells the
accent apart from the wordmark. Logos are cropped to their ink and never mirrored (spec §6.6).
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "brand" / "source"
FRONT = ROOT / "frontend" / "src" / "assets" / "brand"
PUBLIC = ROOT / "frontend" / "public"
STATIC = ROOT / "backend" / "static" / "brand"

# Site tokens (frontend/src/styles/tokens.css, spec §6.1)
GOLD_ON_DARK = (201, 164, 92)  # --gold, dark theme
GOLD_ON_LIGHT = (156, 122, 53)  # --gold, light theme (3.6:1 on --bg: fine for a graphic)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
STAGE = (14, 13, 12)  # --bg (dark)
MAX_HEIGHT = 200  # px; displayed at ≤ 64 px on the site (≥ 3× for high-DPI) and 80 px in emails


def smoothstep(v, lo, hi):
    t = min(1.0, max(0.0, (v - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


def separate_from_black(im: Image.Image) -> tuple[Image.Image, Image.Image]:
    """Artwork on black → (coverage, accent mask), both greyscale.

    Coverage follows brightness, so the soft glow around the letters falls away.
    The accent mask marks the orange parts (bird and script); the rest is the wordmark."""
    rgb = im.convert("RGB")
    coverage, accent = Image.new("L", rgb.size), Image.new("L", rgb.size)
    src, cov, acc = rgb.load(), coverage.load(), accent.load()
    w, h = rgb.size
    for y in range(h):
        for x in range(w):
            r, g, b = src[x, y]
            peak = max(r, g, b)
            alpha = smoothstep(peak, 70, 205)
            cov[x, y] = round(alpha * 255)
            acc[x, y] = 255 if alpha and (r - b) > 0.35 * peak else 0
    return coverage, accent


def paint(coverage: Image.Image, accent: Image.Image, word, accent_colour) -> Image.Image:
    """Fill the wordmark and the accent with flat colours, keeping the original coverage."""
    word_layer = Image.new("RGB", coverage.size, word)
    accent_layer = Image.new("RGB", coverage.size, accent_colour)
    out = Image.composite(accent_layer, word_layer, accent).convert("RGBA")
    out.putalpha(coverage)
    return out


def crop_box(coverage: Image.Image, pad_ratio=0.03):
    box = coverage.point(lambda v: 255 if v > 12 else 0).getbbox()
    pad = round(max(box[2] - box[0], box[3] - box[1]) * pad_ratio)
    w, h = coverage.size
    return (max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad), min(h, box[3] + pad))


def fit_height(im: Image.Image, height=MAX_HEIGHT) -> Image.Image:
    if im.height <= height:
        return im
    return im.resize((round(im.width * height / im.height), height), Image.LANCZOS)


def bird_icon(coverage: Image.Image, accent: Image.Image, size: int) -> Image.Image:
    """The gold bird alone, centred on a rounded dark square."""
    w, h = coverage.size
    # The bird is the accent shape in the upper right; the script sits in the lower half.
    region = (int(w * 0.6), 0, w, int(h * 0.45))
    bird_mask = Image.new("L", coverage.size)
    bird_mask.paste(accent.crop(region), region[:2])
    box = bird_mask.getbbox()
    alpha = Image.composite(coverage, Image.new("L", coverage.size), bird_mask).crop(box)
    bird = Image.new("RGBA", alpha.size, (*GOLD_ON_DARK, 0))
    bird.putalpha(alpha)

    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(tile).rounded_rectangle(
        (0, 0, size - 1, size - 1), radius=round(size * 0.18), fill=(*STAGE, 255)
    )
    scale = round(size * 0.72) / max(bird.size)
    bird = bird.resize(
        (max(1, round(bird.width * scale)), max(1, round(bird.height * scale))), Image.LANCZOS
    )
    tile.alpha_composite(bird, ((size - bird.width) // 2, (size - bird.height) // 2))
    return tile


def save(im: Image.Image, *paths: Path):
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path, optimize=True)
        print(f"{path.relative_to(ROOT)}  {im.width}x{im.height}  {path.stat().st_size // 1024} KB")


def main():
    coverage, accent = separate_from_black(Image.open(SRC / "kent-logo-color-on-black.png"))
    box = crop_box(coverage)
    coverage, accent = coverage.crop(box), accent.crop(box)

    on_dark = fit_height(paint(coverage, accent, WHITE, GOLD_ON_DARK))
    on_light = fit_height(paint(coverage, accent, BLACK, GOLD_ON_LIGHT))
    save(on_dark, FRONT / "kent-logo-on-dark.png", STATIC / "kent-logo-on-dark.png")
    save(on_light, FRONT / "kent-logo-on-light.png", STATIC / "kent-logo-on-light.png")
    save(bird_icon(coverage, accent, 32), PUBLIC / "favicon-32.png")
    save(bird_icon(coverage, accent, 180), PUBLIC / "apple-touch-icon.png")
    save(bird_icon(coverage, accent, 64), STATIC / "kent-icon.png")


if __name__ == "__main__":
    main()
