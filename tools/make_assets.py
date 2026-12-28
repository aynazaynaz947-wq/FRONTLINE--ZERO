"""Generates the original art (requires Pillow)."""
import random
from PIL import Image, ImageDraw
SKINS = [((92,105,62),(110,122,74)), ((168,140,92),(188,160,112)), ((45,48,55),(62,66,74)), ((200,205,210),(225,228,232))]
for skin, i, step in [(k, i, s) for k in range(4) for i, s in enumerate([0, 9, 0, -9])]:
    im = Image.new("RGBA", (256, 256)); d = ImageDraw.Draw(im)
    def box(c, xy, r=14): d.rounded_rectangle(xy, r, fill=c, outline=(25,28,20), width=4)
    d.ellipse((60,70,200,196), fill=(0,0,0,60))                       # shadow
    box((45,40,32), (108+step*3,78,150+step*3,108))                   # boots
    box((45,40,32), (108-step*3,148,150-step*3,178))
    box((66,72,48), (62,92,104,164))                                  # backpack
    box(SKINS[skin][0], (90,66,142,190), 26)                             # torso
    box(SKINS[skin][1], (120,66,188,94)); box(SKINS[skin][1], (120,148,190,176))
    box((35,37,40), (140,132,238,150), 5)                             # rifle
    box((198,150,112), (172,126,196,152), 10)
    for y in (84, 118, 152):
        box((60,66,44), (146,y-4,166,y+20), 5)                        # vest pouches
    box((62,64,68), (182,130,204,160), 4)                             # magazine
    d.rectangle((232,135,252,143), fill=(20,20,22))                   # muzzle
    d.line((142,135,230,135), fill=(105,110,118), width=3)
    box((48,52,40), (146,128,174,152), 8)                             # glove
    d.ellipse((94,94,166,162), fill=(75,88,52), outline=(25,28,20), width=5)  # helmet
    d.ellipse((108,102,140,128), fill=(255,255,255,40))
    d.rectangle((150,112,162,146), fill=(30,55,65))
    d.arc((106,106,154,150), 190, 320, fill=(140,155,100), width=6)
    im.resize((128,128), Image.LANCZOS).save(f"assets/soldier{i}.png" if skin == 0 else f"assets/soldier{i}_{skin}.png")
random.seed(1)
im = Image.new("RGB", (256,256), (190,158,107)); d = ImageDraw.Draw(im)
for _ in range(2600):
    x, y, v = random.randrange(254), random.randrange(254), random.randint(-18,18)
    d.rectangle((x,y,x+1,y+1), fill=(190+v,158+v,107+v))
im.save("assets/sand.png")
