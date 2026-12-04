"""Builds jobhunter.ico (used by the Desktop / Start-menu shortcuts) from static/icon.png.
Replace static/icon.png with any square image to change the app icon, then run install.bat again."""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(ROOT, "static", "icon.png")
out = os.path.join(ROOT, "jobhunter.ico")

if os.path.isfile(src):
    img = Image.open(src).convert("RGBA")
else:  # fallback: plain briefcase
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((16, 16, 240, 240), radius=56, fill=(39, 66, 200, 255))
    d.rectangle((72, 104, 184, 184), fill=(255, 255, 255, 255))
    d.rectangle((104, 76, 152, 104), outline=(255, 255, 255, 255), width=12)
img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icon:", out)
