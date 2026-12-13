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


def main() -> None:
    iconset = root / "Scream.iconset"
    iconset.mkdir(parents=True, exist_ok=True)
    base = draw()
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
