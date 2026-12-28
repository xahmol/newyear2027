#!/usr/bin/env python3
"""GitHub's social preview (1280 x 640), in the layout of the other idi8b projects.
From screenshots/card.png; writes screenshots/social-preview.png, to upload under
the repository's Settings > General > Social preview."""
import os
from PIL import Image, ImageDraw, ImageFont
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FONT = "/usr/share/fonts/truetype/ubuntu/UbuntuMono[wght].ttf"
GREEN, X = (15, 235, 16), 760

o = Image.new("RGB", (1280, 640), (16, 16, 16)); d = ImageDraw.Draw(o)
shot = Image.open("screenshots/card.png").convert("RGB").resize((384, 256), 0)
shot = shot.resize((768, 512), 0).resize((696, 464), Image.LANCZOS)
d.rectangle([28, 84, 731, 555], outline=GREEN, width=4); o.paste(shot, (32, 88))
logo = Image.open("assets/idi8b-logo.png").convert("RGBA"); logo = logo.resize((logo.width * 2, logo.height * 2), 0)
o.paste(logo, (X, 80), logo)
for y, size, colour, text in ((320, 46, (16, 235, 235), "Happy new year 2027"), (390, 40, (235, 235, 16), "v1.0.0"),
                              (447, 26, (235, 235, 235), "A card for the Ultimate 64:"),
                              (481, 26, (235, 235, 235), "Utrecht by night, with fireworks"),
                              (515, 26, (235, 235, 235), "and Auld Lang Syne"), (593, 24, GREEN, "github.com/xahmol/newyear2027")):
    d.text((X, y), text, font=ImageFont.truetype(FONT, size), fill=colour)
o.save("screenshots/social-preview.png")
