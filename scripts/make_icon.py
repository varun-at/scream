"""Generate assets/Scream.icns (rounded gradient square with a waveform)."""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 1024
root = Path(__file__).resolve().parent.parent / "assets"


def draw() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    grad = Image.new("RGB", (SIZE, SIZE))
    px = grad.load()
    for y in range(SIZE):
        for x in range(SIZE):
            t = (x + y) / (2 * SIZE)
            px[x, y] = (int(40 + 150 * t), int(20 + 20 * t), int(110 + 70 * (1 - t)))
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((60, 60, SIZE - 60, SIZE - 60), radius=210, fill=255)
    img.paste(grad, mask=mask)
    d = ImageDraw.Draw(img)
    heights = [120, 260, 420, 300, 500, 300, 420, 260, 120]
    bar, gap = 54, 36
    total = len(heights) * bar + (len(heights) - 1) * gap
    x = (SIZE - total) // 2
    for h in heights:
        d.rounded_rectangle((x, SIZE // 2 - h // 2, x + bar, SIZE // 2 + h // 2), radius=bar // 2, fill=(255, 255, 255, 245))
        x += bar + gap
    return img


def badge(img: Image.Image, color: tuple, glyph: str | None = None) -> Image.Image:
    out = img.copy()
    d = ImageDraw.Draw(out)
    r = 230
    cx, cy = SIZE - 230, SIZE - 230
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 255))
    d.ellipse((cx - r + 40, cy - r + 40, cx + r - 40, cy + r - 40), fill=color)
    if glyph == "!":
        d.rounded_rectangle((cx - 28, cy - 110, cx + 28, cy + 20), radius=28, fill="white")
        d.ellipse((cx - 32, cy + 50, cx + 32, cy + 114), fill="white")
    return out


def menu_icons(base: Image.Image) -> None:
    out = root / "menu"
    out.mkdir(exist_ok=True)
    faded = base.copy()
    faded.putalpha(faded.getchannel("A").point(lambda a: int(a * 0.45)))
    variants = {
        "idle": base,
        "rec": badge(base, (230, 40, 40)),
        "locked": badge(base, (40, 120, 235)),
        "busy": faded,
        "warn": badge(base, (245, 160, 0), "!"),
    }
    for name, im in variants.items():
        im.resize((88, 88), Image.LANCZOS).save(out / f"{name}.png")


def main() -> None:
    iconset = root / "Scream.iconset"
    iconset.mkdir(parents=True, exist_ok=True)
    base = draw()
    menu_icons(base)
    for s in (16, 32, 128, 256, 512):
        base.resize((s, s), Image.LANCZOS).save(iconset / f"icon_{s}x{s}.png")
        base.resize((s * 2, s * 2), Image.LANCZOS).save(iconset / f"icon_{s}x{s}@2x.png")
    subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(root / "Scream.icns")], check=True)
    for f in iconset.iterdir():
        f.unlink()
    iconset.rmdir()
    print("wrote", root / "Scream.icns")


if __name__ == "__main__":
    sys.exit(main())
