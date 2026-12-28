"""Pure game logic (no Kivy), shared by all platforms."""
import math
W, H, R = 2400, 1600, 18
SPEED = 230
# Desert Military Base: (x, y, width, height, kind)
WALLS = [(300,300,320,200,"building"),(300,1100,320,200,"building"),
 (1780,300,320,200,"building"),(1780,1100,320,200,"building"),
 (1060,680,280,240,"building"),(800,350,80,80,"crate"),(880,350,80,80,"crate"),
 (1500,1170,80,80,"crate"),(1500,1090,80,80,"crate"),(750,760,40,260,"bags"),
 (1610,580,40,260,"bags"),(1050,1250,300,40,"bags"),(1050,310,300,40,"bags")]

def blocked(x, y):
    if not (R <= x <= W-R and R <= y <= H-R):
        return True
    for wx, wy, w, h, _ in solid():
        nx, ny = max(wx, min(x, wx+w)), max(wy, min(y, wy+h))
        if (x-nx)**2 + (y-ny)**2 < R*R:
            return True
    return False

def move(x, y, dx, dy, dt):
    """Move with wall sliding; dx/dy is the input direction."""
    n = math.hypot(dx, dy)
    if n > 1:
        dx, dy = dx/n, dy/n
    dt = min(dt, .1)
    steps = max(1, int(SPEED*dt/6)+1)
    for _ in range(steps):
        sx, sy = dx*SPEED*dt/steps, dy*SPEED*dt/steps
        if not blocked(x+sx, y): x += sx
        if not blocked(x, y+sy): y += sy
    return x, y

def clamp_camera(x, y, view_w, view_h):
    def axis(p, view, size):
        return size/2 if view >= size else max(view/2, min(p, size-view/2))
    return axis(x, view_w, W), axis(y, view_h, H)

def _mirror(left):
    return [w for x,y,a,b,k in left for w in ((x,y,a,b,k), (W-x-a,y,a,b,k))]

MAPS = [list(WALLS),
  _mirror([(360,200,240,360,"building"),(360,1040,240,360,"building"),(760,660,120,280,"building"),
           (950,300,200,200,"building"),(950,1100,200,200,"building"),(1100,760,80,80,"crate")]),
  _mirror([(420,420,80,80,"crate"),(420,1100,80,80,"crate"),(700,200,300,160,"building"),
           (700,1240,300,160,"building"),(780,620,40,360,"bags"),(1000,780,160,40,"bags")])]
MAPS += [
  _mirror([(x,y,90,90,"tree") for x,y in ((380,250),(560,500),(400,900),(620,1150),(420,1350),(850,300),(900,720),(1000,1050),(1080,420),(850,1350))]),
  _mirror([(400,250,400,120,"building"),(400,1230,400,120,"building"),(600,650,80,300,"building"),(950,500,120,120,"crate"),(950,980,120,120,"crate")]),
  _mirror([(350,420,600,60,"building"),(350,1120,600,60,"building"),(1100,150,100,500,"building"),(1100,950,100,500,"building"),(700,700,60,200,"bags")]),
  _mirror([(400,200,200,200,"building"),(500,700,60,300,"bags"),(800,1150,300,40,"bags"),(850,450,80,80,"crate"),(930,450,80,80,"crate"),(400,1300,240,160,"building")]),
  _mirror([(960,560,200,100,"building"),(960,940,200,100,"building"),(600,300,160,160,"building"),(600,1140,160,160,"building"),(500,750,100,100,"crate")])]
TINTS = [(1,1,1), (.62,.64,.68), (1.15,1.25,1.4), (.42,.62,.34), (.7,.6,.52), (.4,.42,.48), (.95,1,1.05), (.7,.85,.6)]
current = 0

def load(n):
    global current
    current = n % len(MAPS)
    WALLS[:] = MAPS[current]

off = set()  # indexes of open doors and destroyed crates
DOORS = [(1180,90,40,180,"door"), (1180,1330,40,180,"door")]
for _m in MAPS:
    _m.extend(DOORS)

def solid():
    return (w for i, w in enumerate(WALLS) if i not in off)

def load(n):
    global current
    current = n % len(MAPS)
    WALLS[:] = MAPS[current]
    off.clear()

load(0)
