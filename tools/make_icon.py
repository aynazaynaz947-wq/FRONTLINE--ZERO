import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = 1024
im = Image.new("RGB", (S,S)); d = ImageDraw.Draw(im)
for r in range(730, 0, -6):
    k = r/730
    d.ellipse((512-r,512-r,512+r,512+r), fill=(int(70-60*k), int(92-80*k), int(62-54*k)))
gold, dark = (244,185,58), (14,20,16)
shield = [(512,90),(870,220),(825,660),(512,940),(199,660),(154,220)]
glow = Image.new("L", (S,S)); ImageDraw.Draw(glow).polygon(shield, fill=200)
im.paste((255,140,30), mask=glow.filter(ImageFilter.GaussianBlur(45)))
d.polygon(shield, fill=dark); d.line(shield+shield[:2], fill=gold, width=30, joint="curve")
d.ellipse((277,270,747,740), outline=(90,130,85), width=16)
for a in range(0,360,90):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    d.line((512+c*195,505+s*195,512+c*285,505+s*285), fill=gold, width=24)
z = [(370,345),(665,345),(665,420),(480,590),(665,590),(665,670),(355,670),(355,595),(540,420),(370,420)]
d.polygon([(x+14,y+16) for x,y in z], fill=(150,70,20)); d.polygon(z, fill=gold)
d.line((300,745,724,275), fill=(230,70,40), width=14)
im.resize((512,512), Image.LANCZOS).save("assets/icon.png")
