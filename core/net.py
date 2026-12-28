"""LAN/hotspot play over non-blocking UDP. The host is authoritative."""
import json, math, socket, time
from core import world

PORT, TIMEOUT = 50505, 3.0
GUESTS = 3  # joining players, plus the host
FIELDS = ("x","y","angle","hp","dead","ammo","reload","walk","weapon","skin","helmet","mask","gun","kills","deaths")

def udp():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setblocking(False)
    return s

def packets(sock):
    for _ in range(100):
        try:
            data, addr = sock.recvfrom(65535)
            yield json.loads(data), addr
        except BlockingIOError:
            return
        except (OSError, ValueError):
            continue

def local_ip():
    s = udp()
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "?"
    finally:
        s.close()

class Host:
    def __init__(self, port=PORT):
        self.sock = udp()
        self.sock.bind(("0.0.0.0", port))
        self.peers, self.seq, self.last, self.log = {}, 0, 0, []

    def ready(self):
        """(ready guests, total guests)"""
        return sum(p.get('v', (0,0,0))[0] for p in self.peers.values()), len(self.peers)

    def tally(self, own):
        """Majority vote for (map, mode); the host's choice wins ties."""
        def winner(i):
            votes = [own[i]] + [p['v'][i] for p in self.peers.values() if 'v' in p]
            return max(votes, key=votes.count)
        return winner(1), winner(2)

    def say(self, name, text):
        text = ' '.join(str(text).split())[:60]
        if text:
            self.log = (self.log + [f'{str(name)[:12] or "?"}: {text}'])[-5:]

    def receive(self, match):
        now = time.monotonic()
        for msg, addr in packets(self.sock):
            if isinstance(msg, dict) and "find" in msg:
                reply = {"room": match.player.name, "n": 1+len(self.peers)}
                try:
                    self.sock.sendto(json.dumps(reply).encode(), addr)
                except OSError:
                    pass
                continue
            try:
                dx, dy, fire, angle, reload = msg["i"]
                dx, dy, angle = float(dx), float(dy), float(angle)
                if not all(map(math.isfinite, (dx, dy, angle))):
                    continue
            except (KeyError, TypeError, ValueError):
                continue
            if addr not in self.peers:
                taken = [match.player.slot + match.player.team*4] + [p["slot"] for p in self.peers.values()]
                first = 0 if msg.get("t") == 0 else 4
                free = [n for n in (*range(first, first+4), *range(4-first, 8-first)) if n not in taken]
                if len(self.peers) >= GUESTS:
                    self.sock.sendto(b'{"full":1}', addr); continue
                self.peers[addr] = {"slot": free[0]}
            w = msg.get('w', 0)
            self.peers[addr]['w'] = w if w in (0,1,2,3) else 0
            k = msg.get('k')
            ok = isinstance(k, list) and len(k) <= 4 and all(v in (0,1,2,3) for v in k)
            self.peers[addr]['k'] = ((list(k) if ok else []) + [0,0,0,0])[:4]
            self.peers[addr]['name'] = str(msg.get('name', ''))[:12]
            peer, chat = self.peers[addr], msg.get('c')
            if isinstance(chat, list) and len(chat) == 2 and chat[0] != peer.get('said', 0):
                peer['said'] = chat[0]
                self.say(msg.get('name', ''), chat[1])
            if isinstance(msg.get('u'), int) and msg['u'] != peer.get('used', 0):
                peer['used'] = msg['u']
                match.toggle(match.soldiers[peer['slot']])
            v = msg.get('v')
            if isinstance(v, list) and len(v) == 3 and all(isinstance(x, int) and 0 <= x < n for x, n in zip(v, (2, 8, 5))):
                peer['v'] = v
            self.peers[addr].update(seen=now, i=(dx, dy, bool(fire), angle, bool(reload)))
        self.peers = {a: p for a, p in self.peers.items() if now-p["seen"] < TIMEOUT}
        humans = {p["slot"]: p["i"] for p in self.peers.values()}
        match.chat = self.log
        for n, s in enumerate(match.soldiers):  # empty slots go back to bots
            if s is match.player:
                continue
            s.human, s.input = n in humans, humans.get(n)
            if not s.human: s.name = ''
            for p in self.peers.values():
                if p['slot'] == n: s.skin, s.helmet, s.mask, s.gun = map(int, p['k'])
                if p['slot'] == n: s.name = p['name']
                if p['slot'] == n and s.weapon != p['w']: match.equip(s, int(p['w']))

    def send(self, match):
        now = time.monotonic()
        if now-self.last < 1/30:
            return
        self.last, self.seq = now, self.seq+1
        state = {"n": self.seq, "map": world.current, "chat": self.log, "ready": self.ready(), "off": sorted(world.off), "cars": match.cars, "wait": match.wait, "names": [s.name for s in match.soldiers], "mode": match.mode, "marks": match.marks, "score": match.score, "left": match.left,
                 "s": [[round(getattr(s, f), 2) for f in FIELDS] for s in match.soldiers],
                 "b": [[round(v) for v in b[:4]] for b in match.bullets]}
        for addr, p in self.peers.items():
            state["you"] = p["slot"]
            try:
                self.sock.sendto(json.dumps(state).encode(), addr)
            except OSError:
                pass

    def close(self):
        self.sock.close()

class Client:
    def __init__(self, ip, port=PORT):
        self.addr, self.sock = (ip, port), udp()
        self.seq, self.seen, self.full, self.target = 0, 0, False, None
        self.said = [0, '']
        self.uses = 0
        self.vote, self.ready = [0, 0, 0], (0, 0)

    def say(self, text):
        self.said = [self.said[0]+1, text[:60]]

    def send(self, dx, dy, fire, angle, reload, weapon=0, look=(0,0), name='', team=1):
        try:
            self.sock.sendto(json.dumps({"i": [dx, dy, fire, angle, reload], "w": weapon, "k": look, "name": name, "t": team, "c": self.said, "u": self.uses, "v": self.vote}).encode(), self.addr)
        except OSError:
            pass

    def receive(self, match, dt):
        for msg, addr in packets(self.sock):
            if addr != self.addr:
                continue
            self.full = "full" in msg
            if self.full or msg["n"] <= self.seq:
                continue
            first = not self.seq
            if msg['map'] != world.current: world.load(msg['map'])
            self.seq, self.seen, self.target = msg["n"], time.monotonic(), msg["s"]
            match.player = match.soldiers[msg["you"]]
            match.wait, self.ready = msg['wait'], msg['ready']
            world.off.clear()
            world.off.update(msg['off'])
            match.cars = msg['cars']
            match.chat = [str(c)[:80] for c in msg['chat']][-5:]
            for s, name in zip(match.soldiers, msg['names']): s.name = str(name)[:12]
            match.mode, match.marks = msg['mode'], msg['marks']
            match.score, match.left, match.bullets = msg["score"], msg["left"], msg["b"]
            for s, row in zip(match.soldiers, msg["s"]):
                for f, v in zip(FIELDS[2:], row[2:]):
                    setattr(s, f, v)
                if first or math.dist((s.x, s.y), row[:2]) > 120:
                    s.x, s.y = row[:2]
        if self.target:  # interpolate positions between snapshots
            k = min(1, dt*20)
            for s, row in zip(match.soldiers, self.target):
                s.x += (row[0]-s.x)*k
                s.y += (row[1]-s.y)*k

    @property
    def online(self):
        return time.monotonic()-self.seen < TIMEOUT

    def close(self):
        self.sock.close()

class Finder:
    """Broadcasts a question on the local network and collects host replies."""
    def __init__(self, port=PORT, targets=None):
        self.sock, self.port, self.rooms = udp(), port, {}
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        ip = local_ip()
        self.targets = targets or ["255.255.255.255"] + ([ip.rsplit(".", 1)[0]+".255"] if "." in ip else [])

    def poll(self):
        for target in self.targets:
            try:
                self.sock.sendto(b'{"find":1}', (target, self.port))
            except OSError:
                pass
        for msg, addr in packets(self.sock):
            if isinstance(msg, dict) and "room" in msg:
                self.rooms[addr[0]] = (str(msg["room"])[:12], int(msg.get("n", 1)))
        return self.rooms

    def close(self):
        self.sock.close()
