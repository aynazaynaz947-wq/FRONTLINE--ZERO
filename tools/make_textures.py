"""Original procedural textures (Pillow)."""
import random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
random.seed(7)
S = 256
def noisy(color, amount=18):
    base = Image.new("RGB", (S,S), color)
    n = Image.effect_noise((S,S), amount*2).convert("RGB")
    fine = ImageChops.add(base, n, 1, -128)
    soft = n.resize((16,16)).resize((S,S), Image.BICUBIC)
    return ImageChops.add(fine, soft, 1, -128)

def save(im, name): im.save(f"assets/{name}.png")

for i, color in enumerate([(188,156,104), (82,84,88), (222,228,236), (78,104,56), (132,130,124)]):
    im = noisy(color, 12); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(90):
        x, y = random.randrange(8, S-14), random.randrange(8, S-14)
        if i == 3: d.line((x,y,x+random.randint(-4,4),y-7), fill=(130,165,80,200), width=2)
        else: d.ellipse((x,y,x+random.randint(2,5),y+random.randint(2,4)), fill=(0,0,0,45))
    if i in (1,4):  # slabs and cracks
        for p in (0, 128): d.line((p,0,p,S), fill=(0,0,0,70), width=2); d.line((0,p,S,p), fill=(0,0,0,70), width=2)
        d.line([(30,40),(60,70),(55,95),(90,120)], fill=(20,20,20,150), width=2)
    save(im, f"ground{i}")

roof = noisy((112,116,100), 9); d = ImageDraw.Draw(roof, "RGBA")
for x in range(0, S, 32):
    d.line((x,0,x,S), fill=(0,0,0,110), width=4); d.line((x+4,0,x+4,S), fill=(255,255,255,45), width=2)
    for y in range(16, S, 64): d.ellipse((x+12,y,x+17,y+5), fill=(40,40,35,200))
save(roof, "roof")
crate = noisy((140,96,48), 10); d = ImageDraw.Draw(crate)
for y in range(0,S,51): d.line((0,y,S,y), fill=(80,52,26), width=6)
d.line((20,20,236,236), fill=(96,64,32), width=34); d.rectangle((0,0,255,255), outline=(70,46,24), width=26)
save(crate, "crate")
bags = Image.new("RGB", (128,128), (96,84,52)); d = ImageDraw.Draw(bags)
for row in range(4):
    for x in range(-64 if row%2 else -32, 160, 64):
        d.rounded_rectangle((x+2,row*32+2,x+62,row*32+30), 14, fill=(160,140,94), outline=(78,68,42), width=3)
        d.line((x+16,row*32+9,x+46,row*32+9), fill=(188,168,120), width=4)
save(bags, "bags")
tree = Image.new("RGBA", (S,S))
d = ImageDraw.Draw(tree)
for k, color in enumerate([(30,62,30),(46,88,40),(72,116,52)]):
    for _ in range(40):
        r = random.randint(18,34-k*5); spread = 82-k*24
        x, y = 128-k*14+random.randint(-spread,spread), 128-k*14+random.randint(-spread,spread)
        d.ellipse((x-r,y-r,x+r,y+r), fill=color+(255,))
save(tree.filter(ImageFilter.SMOOTH_MORE), "tree")
