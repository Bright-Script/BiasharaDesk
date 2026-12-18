"""Draw the BiasharaDesk icon. Run once: python scripts/make_icon.py"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SIZE = 512


def draw() -> Image.Image:
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((16, 16, SIZE - 16, SIZE - 16), radius=110, fill="#1f7a5c")
    pen.rounded_rectangle((16, SIZE // 2, SIZE - 16, SIZE - 16), radius=110, fill="#17624a")
    pen.rectangle((16, SIZE // 2, SIZE - 16, SIZE // 2 + 110), fill="#17624a")
    pen.rounded_rectangle((16, 16, SIZE - 16, SIZE // 2 + 60), radius=110, fill="#1f7a5c")
    font = ImageFont.truetype(FONT, 330)
    pen.text((SIZE // 2, SIZE // 2 - 10), "B", font=font, fill="white", anchor="mm")
    pen.rounded_rectangle((150, 400, 362, 418), radius=9, fill="#f2c94c")
    return image


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "assets"
    target.mkdir(exist_ok=True)
    icon = draw()
    icon.save(target / "icon.png")
    icon.save(target / "icon.ico", sizes=[(s, s) for s in (16, 32, 48, 64, 128, 256)])
