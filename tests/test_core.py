import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import world
from localization.strings import S
assert not world.blocked(180, 800)
x, y = 180, 400
for _ in range(120): x, y = world.move(x, y, 1, 0, 1/60)
assert x <= 300 - world.R and y == 400          # wall stops the player
assert world.move(20, 800, -1, 0, 1)[0] >= world.R  # map edge
assert world.clamp_camera(0, 0, 800, 600) == (400, 300)
assert S["fa"].keys() == S["en"].keys()
print("core tests passed")
import random
from core.match import Match
random.seed(3)
m = Match(); m.player.human = False
while not m.over:
    m.update(.05)
    assert all(not world.blocked(s.x, s.y) for s in m.soldiers)
print("match ok, score", m.score, "time left", int(m.left))
for n in range(len(world.MAPS)):
    world.load(n); m = Match(); m.player.human = False
    assert not any(world.blocked(s.x, s.y) for s in m.soldiers)
    for _ in range(2400): m.update(.05)
    print("map", n, "score", m.score); assert sum(m.score) > 0
from core.match import MODES
for n in range(len(world.MAPS)):
    for mode in MODES:
        world.load(n); m = Match(mode); m.player.human = False
        while not m.over: m.update(.05)
        print(n, mode, m.score, int(m.left))
from core import profile
from core.match import WEAPONS
import tempfile
path = os.path.join(tempfile.mkdtemp(), "p.json")
profile.record(path, 10, 2, True)
assert profile.load(path)["xp"] == 750 and profile.level(profile.load(path)) == 2
for w in range(4):
    world.load(0); m = Match(weapon=w); assert m.player.ammo == WEAPONS[w][2]
    m.player.angle = 0; m.shoot(m.player); assert len(m.bullets) == WEAPONS[w][7]
print("weapons and profile ok")
world.load(0); m = Match(); p = m.player
p.x, p.y, p.angle = 700, 390, 0
for _ in range(60): p.cool = 0; p.ammo = 30; m.update(.03, fire=True)
assert any(world.WALLS[i][4] == "crate" for i in world.off)
d = m.doors[0]; p.x, p.y = 1100, 180; m.update(.01); assert d in world.off
print("doors and crates ok")
world.load(0); m = Match("ffa"); m.player.human = False; m.configure(2, 3, .5)
while not m.over: m.update(.05)
assert max(s.kills for s in m.soldiers) >= 1 and sum(s.dead > 100 for s in m.soldiers) == 4
print("free battle and custom rules ok")
