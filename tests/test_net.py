import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import net
from core.match import Match
h, m = net.Host(50999), Match()
cs = [(net.Client("127.0.0.1", 50999), Match()) for _ in range(4)]
x0 = m.soldiers[4].x
for _ in range(40):
    for c, _m in cs: c.send(-1, 0, False, 180, False)
    time.sleep(.02); h.receive(m); m.update(.02); h.send(m)
    time.sleep(.005)
    for c, cm in cs: c.receive(cm, .02)
assert len(h.peers) == 3 and sum(c.full for c, _ in cs) == 1
assert m.soldiers[4].x < x0 - 50
assert all(c.online for c, _ in cs if not c.full)
net.TIMEOUT = .05; time.sleep(.1); h.receive(m)
assert not h.peers and not any(s.input for s in m.soldiers)
print("network test passed")
net.TIMEOUT = 3
h.close(); h, m = net.Host(50998), Match(); m.wait = -1
c, cm = net.Client("127.0.0.1", 50998), Match()
for _ in range(10):
    c.send(1, 0, False, 0, False, 0, [1,1], "علی"); time.sleep(.04); h.receive(m); m.update(.05); h.send(m); time.sleep(.01); c.receive(cm, .05)
assert m.left == 300 and cm.wait == -1 and cm.soldiers[4].name == "علی"
m.wait = 3
for _ in range(70): m.update(.05)
assert m.wait == 0 and m.left < 300
print("lobby test passed")
h.close(); h, m = net.Host(50997), Match(team=1)
c, cm = net.Client("127.0.0.1", 50997), Match()
c.say("سلام")
for _ in range(10):
    c.send(0, 0, False, 0, False, 0, (0,0), "Ali", 1); time.sleep(.04); h.receive(m); h.send(m); time.sleep(.01); c.receive(cm, .05)
assert m.player.team == 1 and cm.player.team == 1 and cm.player is not cm.soldiers[4]
assert cm.chat == ["Ali: سلام"]
print("team and chat test passed")
world_match = m
s = m.soldiers[4] if cm.player is cm.soldiers[4] else m.soldiers[cm.soldiers.index(cm.player)]
s.x, s.y = m.cars[1][:2]; c.uses += 1
for _ in range(8):
    c.send(-1, 0, False, 180, False, 0, (0,0), "Ali", 1); time.sleep(.04); h.receive(m); m.update(.05); h.send(m); time.sleep(.01); c.receive(cm, .05)
assert m.car_of(s) and cm.cars[1][4] == m.soldiers.index(s) and cm.cars[1][0] < m.parking[1][0]
print("vehicle test passed")
f = net.Finder(50997, ["127.0.0.1"])
for _ in range(5):
    f.poll(); time.sleep(.04); h.receive(m); time.sleep(.01)
assert f.poll()["127.0.0.1"][1] == 2
print("discovery test passed")
for _ in range(5):
    c.vote = [1, 3, 2]; c.send(0, 0, False, 0, False); time.sleep(.04); h.receive(m); h.send(m); time.sleep(.01); c.receive(cm, .05)
assert h.ready() == (1, 1) and list(cm and c.ready) == [1, 1]
assert h.tally([1, 0, 0]) == (0, 0)  # tie goes to the host
h.peers[("x", 1)] = {"v": [1, 3, 2]}
assert h.tally([1, 0, 0]) == (3, 2)
print("vote test passed")
