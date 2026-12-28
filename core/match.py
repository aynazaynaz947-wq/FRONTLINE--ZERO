"""Team Deathmatch and bot AI (pure logic)."""
import math, random
from collections import deque
from core import world

C, COLS, ROWS = 40, world.W//40, world.H//40
FREE = set()

def visible(a, b):
    n = int(math.dist((a.x,a.y), (b.x,b.y))//15)+1
    for k in range(n+1):
        x, y = a.x+(b.x-a.x)*k/n, a.y+(b.y-a.y)*k/n
        if any(wx<=x<=wx+w and wy<=y<=wy+h for wx,wy,w,h,_ in world.solid()):
            return False
    return True

def next_step(a, b):
    """Breadth-first search; returns the next waypoint from a to b."""
    start, goal = (int(a.x//C), int(a.y//C)), (int(b.x//C), int(b.y//C))
    came, q = {goal: goal}, deque([goal])
    while q and start not in came:
        i, j = q.popleft()
        for n in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
            if n in FREE and n not in came:
                came[n] = (i,j); q.append(n)
    i, j = came.get(start, goal)
    return i*C+C/2, j*C+C/2

MODES = ["tdm", "dom", "ctf", "surv", "ffa"]
LIMITS = {"tdm": 30, "dom": 200, "ctf": 3, "surv": 20, "ffa": 15}
LEVELS = [(4, .45), (2.5, .3), (1.2, .2)]  # bot (spread, fire delay)

# damage, delay, magazine, reload, spread, speed, life, pellets
WEAPONS = [(20,.14,30,1.5,3,900,.8,1), (12,.08,40,1.2,6,850,.55,1),
           (11,.7,6,2.0,9,800,.4,6), (90,1.0,5,2.2,.5,1400,.9,1)]

class P:
    def __init__(self, x, y): self.x, self.y = x, y

def near(x, y):
    i, j = min(FREE, key=lambda c: (c[0]*C+C/2-x)**2 + (c[1]*C+C/2-y)**2)
    return i*C+C/2, j*C+C/2

class Soldier:
    def __init__(self, team, slot, human=False):
        self.team, self.slot, self.human = team, slot, human
        self.kills = self.deaths = 0
        self.input, self.weapon = None, slot % 3
        self.skin = self.helmet = self.mask = self.gun = 0
        self.name = ''
        self.spawn()

    def spawn(self):
        self.x = 150 if self.team == 0 else world.W-150
        self.y = 500 + self.slot*190
        self.hp, self.ammo, self.reload, self.cool, self.dead = 100, WEAPONS[self.weapon][2], 0, 0, 0
        self.angle = 0 if self.team == 0 else 180
        self.walk, self.think, self.way = 0, 0, None

class Match:
    TIME = 300

    def __init__(self, mode='tdm', level=1, weapon=0, team=0, limit=None):
        self.limit = limit or LIMITS[mode]
        self.size = 4  # soldiers per team (humans are always kept)
        self.mode, self.level, self.tick = mode, level, 0
        self.wait = 0  # -1 lobby, >0 countdown, 0 playing
        self.doors = [i for i, w in enumerate(world.WALLS) if w[4] == "door"]
        world.off.clear()
        world.off.update(self.doors)  # bots plan paths through doors
        self.crates = {}
        FREE.clear()
        FREE.update((i,j) for i in range(COLS) for j in range(ROWS)
                    if not world.blocked(i*C+C/2, j*C+C/2))
        world.off.clear()
        self.soldiers = [Soldier(t, i, t == 0 and i == 0) for t in (0,1) for i in range(4)]
        self.player = self.soldiers[team*4]
        self.soldiers[0].human = False
        self.player.human, self.chat = True, []
        self.equip(self.player, weapon)
        self.bullets, self.score, self.left = [], [0,0], 120 if mode == 'surv' else self.TIME
        xs = {"dom": (600,1200,1800), "ctf": (250,2150)}.get(mode, ())
        self.marks = [[*near(x, 180 if mode == "ctf" else 800), -1 if mode == "dom" else i] for i, x in enumerate(xs)]
        self.homes = [m[:2] for m in self.marks]
        self.carry = [None, None]
        # jeeps: [x, y, angle, hp, driver index, respawn timer]
        self.parking = [near(250,400), near(2150,400)]
        self.cars = [[x, y, 0, 250, -1, 0] for x, y in self.parking]

    def equip(self, s, w):
        s.weapon, s.ammo, s.reload = w, WEAPONS[w][2], 0

    @property
    def over(self):
        if self.mode == "surv":
            return self.left <= 0 or self.score[1] >= LIMITS["surv"]
        if self.mode == "ffa":
            return self.left <= 0 or max(s.kills for s in self.soldiers) >= self.limit
        return self.left <= 0 or max(self.score) >= self.limit

    def winner(self):
        if self.mode == "surv":
            return int(self.score[1] >= LIMITS["surv"])
        a, b = self.score
        return None if a == b else int(b > a)

    def configure(self, size, minutes, factor):
        self.size = size
        if self.mode != "surv":
            self.left = minutes*60
            self.limit = max(1, round(LIMITS[self.mode]*factor))

    def enemy(self, a, b):
        return a is not b if self.mode == "ffa" else a.team != b.team

    def won(self, p):
        """True, False or None (draw) from this soldier's point of view."""
        if self.mode == "ffa":
            best = max(s.kills for s in self.soldiers if s is not p)
            return None if p.kills == best else p.kills > best
        w = self.winner()
        return None if w is None else w == p.team

    def objective(self, s):
        if self.mode == "dom":
            todo = [P(*m[:2]) for m in self.marks if m[2] != s.team]
        elif self.mode == "ctf":
            carrying = self.carry[1-s.team] is s
            mate = self.carry[1-s.team]
            spot = self.marks[1-s.team][:2]
            if carrying: spot = self.homes[s.team]
            elif mate: spot = self.marks[s.team][:2]  # recover or defend our flag
            todo = [P(*spot)]
        else:
            return None
        return min(todo, key=lambda o: math.dist((s.x,s.y), (o.x,o.y)), default=None)

    def objectives(self, dt):
        alive = [s for s in self.soldiers if not s.dead]
        close = lambda s, m: math.dist((s.x,s.y), m[:2]) < 60
        if self.mode == "dom":
            for m in self.marks:
                teams = {s.team for s in alive if close(s, m)}
                if len(teams) == 1: m[2] = teams.pop()
            self.tick += dt
            if self.tick >= 1:
                self.tick -= 1
                for m in self.marks:
                    if m[2] >= 0: self.score[m[2]] += 1
        elif self.mode == "ctf":
            for t, m in enumerate(self.marks):
                c = self.carry[t]
                if c and (c.dead or c not in alive):
                    self.carry[t], m[:2] = None, self.homes[t]
                elif c:
                    m[:2] = c.x, c.y
                    if close(c, self.homes[1-t]) and not self.carry[1-t]:
                        self.score[1-t] += 1
                        self.carry[t], m[:2] = None, self.homes[t]
                else:
                    self.carry[t] = next((s for s in alive if s.team != t and close(s, m)), None)

    def car_of(self, s):
        i = self.soldiers.index(s)
        return next((c for c in self.cars if c[4] == i), None)

    def toggle(self, s):
        """Get into a nearby empty jeep, or leave the current one."""
        if s.dead or self.wait or self.over:
            return
        car = self.car_of(s)
        if car:
            car[4] = -1
            return
        for c in self.cars:
            if c[3] > 0 and c[4] < 0 and math.dist((s.x,s.y), c[:2]) < 70:
                c[4] = self.soldiers.index(s)
                s.x, s.y = c[:2]
                return

    def walk_to(self, s, dx, dy, dt):
        old = s.x, s.y
        car = self.car_of(s)
        s.x, s.y = world.move(s.x, s.y, dx, dy, dt*1.8 if car else dt)
        if car and old != (s.x, s.y):
            car[:3] = s.x, s.y, math.degrees(math.atan2(s.y-old[1], s.x-old[0]))
        s.walk = s.walk+dt*8 if old != (s.x, s.y) else 0

    def shoot(self, s):
        if s.dead or s.cool > 0 or s.reload > 0:
            return
        dmg, delay, mag, rel, spread, speed, life, pellets = WEAPONS[s.weapon]
        if s.ammo == 0:
            s.reload = rel; return
        s.ammo -= 1
        s.cool = delay if s.human else delay + LEVELS[self.level][1]*.6
        for _ in range(pellets):
            wide = spread if s.human else spread + LEVELS[self.level][0]*2
            t = math.radians(s.angle + random.uniform(-wide, wide))
            self.bullets.append([s.x, s.y, math.cos(t)*speed, math.sin(t)*speed, s, life, dmg])

    def bot(self, s, dt):
        foes = [o for o in self.soldiers if self.enemy(s, o) and not o.dead]
        if not foes:
            return
        seen = [o for o in foes if math.dist((s.x,s.y),(o.x,o.y)) < 520 and visible(s,o)]
        o = min(seen or foes, key=lambda o: math.dist((s.x,s.y),(o.x,o.y)))
        goal = self.objective(s)
        if seen:
            s.angle = math.degrees(math.atan2(o.y-s.y, o.x-s.x))
            self.shoot(s)
            if not goal:
                if math.dist((s.x,s.y),(o.x,o.y)) > 280:
                    self.walk_to(s, (o.x-s.x)/900, (o.y-s.y)/900, dt)
                return
        o = goal or o
        if math.dist((s.x,s.y), (o.x,o.y)) < 30:
            return
        s.think -= dt
        if s.think <= 0 or not s.way or math.dist((s.x,s.y), s.way) < 8:
            s.way, s.think = next_step(s, o), .4
        dx, dy = s.way[0]-s.x, s.way[1]-s.y
        n = math.hypot(dx, dy) or 1
        if not seen: s.angle = math.degrees(math.atan2(dy, dx))
        self.walk_to(s, dx/n*.75, dy/n*.75, dt)

    def update(self, dt, move=(0,0), fire=False):
        if self.over:
            return
        dt = min(dt, .05)
        if self.wait:
            if self.wait > 0: self.wait = max(0, self.wait-dt)
            return
        self.left -= dt
        for s in self.soldiers:
            if not (s.human or s.slot < self.size):
                s.dead, s.hp = 1e9, 0
                continue
            if s.dead > 100:  # a player took over a disabled slot
                s.spawn()
            if s.dead:
                s.dead -= dt
                if s.dead <= 0: s.spawn()
                continue
            s.cool -= dt
            if s.reload > 0:
                s.reload -= dt
                if s.reload <= 0: s.ammo = WEAPONS[s.weapon][2]
            if s is self.player and s.human:
                self.walk_to(s, *move, dt)
                if fire: self.shoot(s)
            elif s.input:
                dx, dy, f, s.angle, r = s.input
                self.walk_to(s, max(-1,min(1,dx)), max(-1,min(1,dy)), dt)
                if r and s.ammo < WEAPONS[s.weapon][2] and s.reload <= 0: s.reload = WEAPONS[s.weapon][3]
                if f: self.shoot(s)
            else:
                self.bot(s, dt)
        for c, home in zip(self.cars, self.parking):
            if c[4] >= 0 and self.soldiers[c[4]].dead:
                c[4] = -1
            if c[3] <= 0:
                c[5] -= dt
                if c[5] <= 0: c[:] = [*home, 0, 250, -1, 0]
        for i in self.doors:
            x, y, w, h, _ = world.WALLS[i]
            near_door = any(not s.dead and math.dist((s.x, s.y),
                            (max(x, min(s.x, x+w)), max(y, min(s.y, y+h)))) < 90 for s in self.soldiers)
            (world.off.add if near_door else world.off.discard)(i)
        self.objectives(dt)
        for b in self.bullets[:]:
            b[5] -= dt
            for _ in range(3):
                b[0] += b[2]*dt/3; b[1] += b[3]*dt/3
                idx = next((i for i, (x,y,w,h,_) in enumerate(world.WALLS)
                            if i not in world.off and x<=b[0]<=x+w and y<=b[1]<=y+h), None)
                wall = idx is not None
                if wall and world.WALLS[idx][4] == "crate":
                    self.crates[idx] = self.crates.get(idx, 60) - b[6]
                    if self.crates[idx] <= 0: world.off.add(idx)
                hit = next((s for s in self.soldiers if self.enemy(b[4], s) and not s.dead
                            and math.hypot(s.x-b[0], s.y-b[1]) < world.R), None)
                if hit:
                    dmg, car = b[6], self.car_of(hit)
                    if car:  # the jeep absorbs damage until it explodes
                        car[3] -= dmg; dmg = 0
                        if car[3] <= 0: car[4], car[5], dmg = -1, 15, 40
                    hit.hp -= dmg
                    if hit.hp <= 0:
                        hit.dead = 3; hit.deaths += 1
                        b[4].kills += 1
                        if self.mode in ('tdm','surv'): self.score[b[4].team] += 1
                if hit or wall or b[5] <= 0:
                    self.bullets.remove(b); break
