import math, random
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.core.text import Label as CoreLabel
from kivy.graphics import (Color, Rectangle, Line, Ellipse, PushMatrix,
                           PopMatrix, Translate, Scale, Rotate)
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivy.utils import platform
from core import world
from core.match import Match, visible, WEAPONS, MODES
from core.net import Client
from localization.strings import shape, S

def t_(lang, key):
    return S[lang][key]

KEYS = {26:(0,1), 4:(-1,0), 22:(0,-1), 7:(1,0)}  # W A S D scancodes, any layout

HELMETS = [(.29,.35,.23), (.7,.58,.36), (.12,.13,.15), (.7,.15,.12)]

OPTIONS = {"mvol": (5,2), "svol": (5,4), "fps": (2,0), "full": (2,0),
           "quality": (2,1), "sens": (3,1), "zsens": (3,1), "bsize": (3,1),
           "bots": (4,3), "mtime": (3,1), "goal": (3,1)}

class Game(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.frames = [CoreImage(f"assets/soldier{i}.png").texture for i in range(4)]
        self.opts = {k: v[1] for k, v in OPTIONS.items()}
        self.sound, self.sfx, self.fx = True, {}, []
        def texture(name):
            tex = CoreImage(f"assets/{name}.png").texture
            tex.wrap = "repeat"
            return tex
        self.grounds = [texture(f"ground{i}") for i in range(5)]
        self.tex = {k: texture(k) for k in ("roof", "crate", "bags", "tree")}
        self.event, self.hud, self.lang = None, None, 'fa'
        self.mode, self.level, self.night = 'tdm', 1, False
        self.weapon, self.on_end = 0, None
        self.skin = self.helmet = self.mask = self.gun = 0
        self.name, self.weather, self.labels = '', 0, {}
        self.limit = None
        self.loops, self.last_pos, self.stepping = {}, (0, 0), 0
        self.lobby, self.vote = None, [1, 0, 0]
        self.team, self.chat_box, self.chat_log, self.chat_input = 0, None, None, None
        self.skins = [self.frames] + [[CoreImage(f"assets/soldier{i}_{k}.png").texture for i in range(4)] for k in (1,2,3)]
        self.net, self.want_reload = None, False

    def start(self):
        self.match = self.new_match()
        self.vote = [1, world.current, MODES.index(self.mode)]
        self.ready_flag = 0
        self.fx, self.seen_hp, self.shots, self.ended = [], None, 0, False
        self.seen_off = set()
        p = self.match.player
        self.cam = [p.x, p.y]
        self.zoom, self.fire_uid = 1.0, None
        self.keys, self.joy, self.joy_uid, self.stick = set(), (0,0), None, (0,0)
        Window.bind(on_key_down=self.key_down, on_key_up=self.key_up)
        self.event = Clock.schedule_interval(self.update, 1/60)

    def stop(self):
        for slot in list(self.loops):
            self.loop(slot, None, 0)
        if self.event:
            self.event.cancel()
        if self.net:
            self.net.close()
            self.net = None
        Window.unbind(on_key_down=self.key_down, on_key_up=self.key_up)

    def set_zoom(self, factor):
        factor **= (.5, 1, 2)[self.opts['zsens']]
        self.zoom = max(.6, min(2.0, self.zoom*factor))

    def new_match(self):
        m = Match(self.mode, self.level, self.weapon, self.team, self.limit)
        if self.limit is None:  # campaign missions keep their own rules
            o = self.opts
            m.configure(o["bots"]+1, (3,5,10)[o["mtime"]], (.5,1,2)[o["goal"]])
        return m

    def press(self, what):
        if what == 0:
            self.ready_flag ^= 1
        elif what == 1:
            self.vote[1] = (self.vote[1]+1) % len(world.MAPS)
        else:
            self.vote[2] = (self.vote[2]+1) % len(MODES)

    def use(self):
        if isinstance(self.net, Client):
            self.net.uses += 1
        else:
            self.match.toggle(self.match.player)

    def say(self, text):
        if isinstance(self.net, Client):
            self.net.say(text)
        elif self.net:
            self.net.say(self.name, text)

    def key_down(self, win, key, scancode, *a):
        if self.chat_input and self.chat_input.focus:
            return
        if scancode == 8:  # E key on any layout
            self.use()
        if scancode == 21 and self.match.player.ammo < WEAPONS[self.match.player.weapon][2] and self.match.player.reload <= 0:
            if isinstance(self.net, Client):
                self.want_reload = True
            else:
                self.match.player.reload = WEAPONS[self.match.player.weapon][3]
        if scancode in KEYS: self.keys.add(scancode)
        elif key in (61, 270): self.set_zoom(1.15)
        elif key in (45, 269): self.set_zoom(1/1.15)

    def key_up(self, win, key, scancode, *a):
        self.keys.discard(scancode)

    def on_touch_down(self, touch):
        if touch.is_mouse_scrolling:
            self.set_zoom(1.1 if touch.button == "scrolldown" else 1/1.1)
        elif platform == "android" and touch.x < self.width/2 and self.joy_uid is None:
            self.joy_uid, self.stick = touch.uid, touch.pos
        elif self.match.wait < 0 and not isinstance(self.net, Client):
            if self.net:
                k, n = self.net.ready()
                if k < n:
                    return True
                new_map, mode = self.net.tally(self.vote)
                self.mode = MODES[mode]
                world.load(new_map)
                self.match = self.new_match()
            self.match.wait = 3
        elif self.match.over and not isinstance(self.net, Client):
            self.match = self.new_match()
        elif platform == 'android' or touch.button == 'left':
            self.fire_uid = touch.uid
        return True

    def on_touch_move(self, touch):
        if touch.uid == self.joy_uid:
            dx, dy = touch.x-self.stick[0], touch.y-self.stick[1]
            n = max(dp(60)/(.7, 1, 1.5)[self.opts['sens']], math.hypot(dx, dy))
            self.joy = (dx/n, dy/n)

    def on_touch_up(self, touch):
        if touch.uid == self.fire_uid:
            self.fire_uid = None
        if touch.uid == self.joy_uid:
            self.joy_uid, self.joy = None, (0,0)

    def update(self, dt):
        dx = sum(KEYS[k][0] for k in self.keys) + self.joy[0]
        dy = sum(KEYS[k][1] for k in self.keys) + self.joy[1]
        m, p = self.match, self.match.player
        z = self.zoom * max(.5, self.height/720)
        ease = min(1, dt*8)
        self.cam[0] += (p.x-self.cam[0])*ease
        self.cam[1] += (p.y-self.cam[1])*ease
        cx, cy = world.clamp_camera(*self.cam, self.width/z, self.height/z)
        if platform == "android":
            seen = [o for o in m.soldiers if m.enemy(p, o) and not o.dead and visible(p, o)]
            if self.fire_uid is not None and seen:
                o = min(seen, key=lambda o: math.dist((p.x,p.y), (o.x,o.y)))
                p.angle = math.degrees(math.atan2(o.y-p.y, o.x-p.x))
            elif dx or dy:
                p.angle = math.degrees(math.atan2(dy, dx))
        else:
            mx, my = Window.mouse_pos
            p.angle = math.degrees(math.atan2(
                (my-self.center_y)/z+cy-p.y, (mx-self.center_x)/z+cx-p.x))
        fire = self.fire_uid is not None
        p.skin, p.helmet, p.name = self.skin, self.helmet, self.name
        p.mask, p.gun = self.mask, self.gun
        if isinstance(self.net, Client):
            self.net.vote = [self.ready_flag, self.vote[1], self.vote[2]]
            self.net.send(dx, dy, fire, p.angle, self.want_reload, self.weapon, [self.skin, self.helmet, self.mask, self.gun], self.name, self.team)
            if p.reload > 0 or p.ammo == WEAPONS[p.weapon][2]: self.want_reload = False
            self.net.receive(m, dt)
        else:
            if self.net: self.net.receive(m)
            m.update(dt, (dx, dy), fire)
            if self.net: self.net.send(m)
        self.info()
        if self.lobby:
            box, buttons = self.lobby
            shown = bool(self.net) and m.wait < 0
            box.opacity, box.disabled = int(shown), not shown
            if shown:
                L = self.lang
                buttons[0].disabled = not isinstance(self.net, Client)
                k, n = self.net.ready if isinstance(self.net, Client) else self.net.ready()
                first = t_(L, 'imready' if self.ready_flag else 'notready') if isinstance(self.net, Client) else f"{t_(L,'readyn')} {k}/{n}"
                for button, value in zip(buttons, (first, t_(L, f"map{self.vote[1]}"), t_(L, MODES[self.vote[2]]))):
                    button.text = shape(value)
        if self.chat_box:
            self.chat_box.opacity = 1 if self.net else 0
            self.chat_box.disabled = not self.net
            self.chat_log.text = "\n".join(shape(c) for c in m.chat) if self.net else ""
        self.effects(dt)
        self.ambience(dt)
        self.draw(cx, cy, z)

    def loop(self, slot, name, volume):
        """Keep one looping sound per slot; name None silences it."""
        current = self.loops.get(slot)
        if current and current[0] == name:
            if current[1]: current[1].volume = volume
            return
        if current and current[1]:
            current[1].stop()
        sound = None
        if name:
            from kivy.core.audio import SoundLoader
            sound = SoundLoader.load(f"assets/sfx/{name}.wav")
            if sound:
                sound.loop, sound.volume = True, volume
                sound.play()
        self.loops[slot] = (name, sound)

    def ambience(self, dt):
        m, p = self.match, self.match.player
        on = self.sound and not m.over
        volume = self.opts['svol']/4
        name = "rain" if self.weather == 1 else "crickets" if self.night else "wind"
        self.loop("air", name if on else None, volume*.5)
        driving = not p.dead and m.car_of(p) is not None
        self.loop("engine", "engine" if on and driving else None, volume*.6)
        moved = math.dist((p.x, p.y), self.last_pos)
        self.last_pos = (p.x, p.y)
        self.stepping = max(0, self.stepping-dt)
        if on and not driving and not p.dead and .5 < moved < 60 and not self.stepping:
            self.play_sound("step")
            self.stepping = .32

    def play_sound(self, name):
        if not self.sound:
            return
        if name not in self.sfx:
            from kivy.core.audio import SoundLoader
            self.sfx[name] = SoundLoader.load(f"assets/sfx/{name}.wav")
        if self.sfx[name]:
            self.sfx[name].stop()
            self.sfx[name].volume = self.opts['svol']/4
            self.sfx[name].play()

    def effects(self, dt):
        """Derived from state changes, so it also works for network clients."""
        m, p = self.match, self.match.player
        hp = [0 if s.dead else s.hp for s in m.soldiers]
        for s, old, new in zip(m.soldiers, self.seen_hp or hp, hp):
            if new < old:
                big = new <= 0
                for _ in range((30 if big else 6) if self.opts['quality'] else 4):
                    a, v = random.uniform(0, 6.3), random.uniform(40, 260 if big else 110)
                    self.fx.append([s.x, s.y, math.cos(a)*v, math.sin(a)*v, .6])
                if big: self.play_sound("boom")
        self.seen_hp = hp
        for i in world.off - self.seen_off:
            x, y, w, h, kind = world.WALLS[i]
            if kind == "crate":
                for _ in range(16 if self.opts['quality'] else 4):
                    a, v = random.uniform(0, 6.3), random.uniform(40, 180)
                    self.fx.append([x+w/2, y+h/2, math.cos(a)*v, math.sin(a)*v, .5])
                self.play_sound("boom")
        self.seen_off = set(world.off)
        if len(m.bullets) > self.shots:
            self.play_sound("shot")
        self.shots = len(m.bullets)
        if m.over and not self.ended:
            self.play_sound("win" if m.won(p) else "lose")
            if self.on_end:
                self.on_end(p.kills, p.deaths, m.won(p))
        self.ended = m.over
        for f in self.fx:
            f[0] += f[2]*dt; f[1] += f[3]*dt; f[4] -= dt
        self.fx = [f for f in self.fx if f[4] > 0]

    def label(self, name):
        if name not in self.labels:
            c = CoreLabel(text=shape(name), font_name="assets/fonts/DejaVuSans.ttf", font_size=18)
            c.refresh()
            self.labels[name] = c.texture
        return self.labels[name]

    def draw(self, cx, cy, z):
        p = self.match.player
        self.canvas.clear()
        with self.canvas:
            PushMatrix()
            Translate(self.center_x, self.center_y)
            Scale(z, z, 1)
            Translate(-cx, -cy)
            def tiled(tex, x, y, w, h, size):
                u, v = w/size, h/size
                Rectangle(texture=tex, pos=(x,y), size=(w,h), tex_coords=(0,0, u,0, u,v, 0,v))
            n = world.current
            Color(*((.6,.62,.7) if n == 5 else (1,1,1)))
            tiled(self.grounds[(0,1,2,3,4,4,0,4)[n]], 0, 0, world.W, world.H, 256)
            for i, (x, y, w, h, kind) in enumerate(world.WALLS):
                if kind == "door":
                    gap = h*.42 if i in world.off else 0  # leaves slide apart
                    for dy, size in ((0, h/2-gap), (h/2+gap, h/2-gap)):
                        Color(.85,.65,.12); Rectangle(pos=(x, y+dy), size=(w, size))
                        Color(.12,.12,.1); Line(rectangle=(x, y+dy, w, size), width=2)
                        Line(points=[x, y+dy, x+w, y+dy+size], width=3)
                    continue
                if i in world.off:  # rubble of a destroyed crate
                    Color(.35,.23,.11)
                    for ox, oy in ((8,12), (44,6), (30,40), (58,52), (10,60)):
                        Rectangle(pos=(x+ox, y+oy), size=(18,7))
                    continue
                Color(0,0,0,.18); Rectangle(pos=(x+8,y-22), size=(w+14,h+14))
                Color(0,0,0,.25); Rectangle(pos=(x+10,y-12), size=(w,h))
                Color(1,1,1)
                if kind == "tree":
                    Rectangle(texture=self.tex["tree"], pos=(x-22,y-22), size=(w+44,h+44))
                elif kind == "crate":
                    Rectangle(texture=self.tex["crate"], pos=(x,y), size=(w,h))
                elif kind == "bags":
                    tiled(self.tex["bags"], x, y, w, h, 80)
                else:
                    Color(.55,.55,.5); tiled(self.tex["roof"], x, y, w, h, 160)
                    Color((1.0,.85,.8,.9,1.0,.8,1.0,.85)[n], .95, (.9,.9,1.0,.85,.85,.95,1.0,.95)[n])
                    tiled(self.tex["roof"], x+14, y+14, w-28, h-28, 128)
                    Color(.16,.17,.15); Line(rectangle=(x+14,y+14,w-28,h-28), width=1.5)
                    Color(.38,.4,.38); Rectangle(pos=(x+28,y+h-58), size=(34,30))
                    Color(.12,.13,.12); Ellipse(pos=(x+34,y+h-53), size=(20,20))
                if kind != "tree":
                    Color(.1,.09,.07); Line(rectangle=(x,y,w,h), width=2)
            tint = {-1:(.8,.8,.8), 0:(.2,.5,1), 1:(1,.25,.2)}
            for x, y, owner in self.match.marks:
                if self.match.mode == "dom":
                    Color(*tint[owner], .3); Ellipse(pos=(x-60,y-60), size=(120,120))
                    Color(*tint[owner]); Line(circle=(x,y,60), width=3)
                else:
                    Color(.15,.12,.1); Line(points=[x,y,x,y+60], width=3)
                    Color(*tint[owner]); Rectangle(pos=(x,y+34), size=(38,26))
            for o in self.match.soldiers:
                if o.dead:
                    continue
                Color(*((1,.25,.2) if self.match.enemy(self.match.player, o) and (self.match.mode == 'ffa' or o.team) else (.2,.55,1)))
                Line(circle=(o.x,o.y,27), width=2)
                PushMatrix()
                Rotate(angle=o.angle, origin=(o.x, o.y))
                Color(1,1,1)
                Rectangle(texture=self.skins[o.skin][int(o.walk)%4], pos=(o.x-40,o.y-40), size=(80,80))
                Color(*HELMETS[o.helmet]); Ellipse(pos=(o.x-10,o.y-10), size=(20,20))
                PushMatrix()
                Rotate(angle=o.angle, origin=(o.x, o.y))
                if o.mask:
                    Color(*[(.08,.08,.09), (.25,.36,.18), (.75,.12,.1)][o.mask-1])
                    Rectangle(pos=(o.x+6, o.y-7), size=(6,14))
                if o.gun:
                    Color(*[(1,.78,.2), (.45,.5,.25), (.85,.15,.12)][o.gun-1])
                    Rectangle(pos=(o.x+17, o.y-6), size=(16,4))
                PopMatrix()
                PopMatrix()
                if o.name:
                    tex = self.label(o.name)
                    Color(1,1,1); Rectangle(texture=tex, pos=(o.x-tex.width/2, o.y+42), size=tex.size)
                Color(.2,.9,.3); Rectangle(pos=(o.x-25,o.y+34), size=(o.hp*.5,5))
            for x, y, vx, vy, life in self.fx:
                Color(1, .35+life, .1, min(1, life*2))
                Ellipse(pos=(x-3,y-3), size=(6,6))
            for x, y, angle, hp, driver, _ in self.match.cars:
                if hp <= 0:
                    continue
                PushMatrix()
                Rotate(angle=angle, origin=(x, y))
                Color(.08,.08,.08)
                for wx, wy in ((-34,-32), (16,-32), (-34,22), (16,22)):
                    Rectangle(pos=(x+wx, y+wy), size=(20,10))
                Color(.33,.4,.22); Rectangle(pos=(x-42, y-25), size=(84,50))
                Color(.55,.75,.85); Rectangle(pos=(x+10, y-20), size=(8,40))
                Color(.2,.24,.14); Rectangle(pos=(x-30, y-18), size=(32,36))
                PopMatrix()
                Color(1,.7,.2); Rectangle(pos=(x-35, y+38), size=(hp*.28, 5))
            Color(1,.9,.4)
            for bx, by, vx, vy, *_ in self.match.bullets:
                Line(points=[bx,by,bx-vx*.02,by-vy*.02], width=1.5)
            PopMatrix()
            if self.night:
                Color(0,.02,.12,.5); Rectangle(pos=self.pos, size=self.size)
            if self.weather:
                now = Clock.get_boottime()
                Color(.7,.8,1,.45) if self.weather == 1 else Color(1,1,1,.85)
                for i in range(140 if self.opts['quality'] else 50):
                    x = (i*137.5 + now*(90 if self.weather == 1 else 20)) % max(1, self.width)
                    y = self.height - (i*71.3 + now*(700 if self.weather == 1 else 70)) % max(1, self.height)
                    if self.weather == 1:
                        Line(points=[x, y, x-dp(3), y+dp(16)])
                    else:
                        Ellipse(pos=(x, y), size=(dp(4), dp(4)))
            # mini-map (top right)
            s = dp(160)/world.W
            px, py = self.right-dp(172), self.top-world.H*s-dp(12)
            Color(0,0,0,.6); Rectangle(pos=(px,py), size=(world.W*s, world.H*s))
            Color(.7,.7,.6)
            for x, y, w, h, _ in world.solid():
                Rectangle(pos=(px+x*s,py+y*s), size=(w*s,h*s))
            for x, y, owner in self.match.marks:
                Color(*tint[owner]); Rectangle(pos=(px+x*s-dp(4), py+y*s-dp(4)), size=(dp(8),dp(8)))
            Color(.2,.8,1)
            Ellipse(pos=(px+p.x*s-dp(4), py+p.y*s-dp(4)), size=(dp(8),dp(8)))
            if self.joy_uid is not None:
                Color(1,1,1,.35)
                Line(circle=(*self.stick, dp(60)), width=2)
                Ellipse(pos=(self.stick[0]+self.joy[0]*dp(60)-dp(22),
                             self.stick[1]+self.joy[1]*dp(60)-dp(22)), size=(dp(44),dp(44)))

    def info(self):
        m, p, L = self.match, self.match.player, self.lang
        if not self.hud:
            return
        a, b = m.score
        mine, theirs = (a, b) if p.team == 0 else (b, a)
        sec = max(0, int(m.left))
        text = f"{t_(L,'blue')} {a}  |  {t_(L,'red')} {b}  |  {sec//60}:{sec%60:02d}"
        state = t_(L,'dead') if p.dead else t_(L,'reload') if p.reload > 0 else f"{t_(L,'ammo')} {p.ammo}"
        text2 = f"{t_(L,'hp')} {max(0,p.hp) if not p.dead else 0}  |  {state}"
        if m.over:
            text2 = t_(L, 'draw' if m.won(p) is None else 'win' if m.won(p) else 'lose')
        if isinstance(self.net, Client) and not self.net.online:
            text2 = t_(L, 'full' if self.net.full else 'wait')
        if m.wait < 0:
            text2 = t_(L, 'waithost' if isinstance(self.net, Client) else 'start')
        elif m.wait > 0:
            text2 = str(int(m.wait)+1)
        if isinstance(self.net, Client) and not self.net.online:
            text2 = t_(L, 'full' if self.net.full else 'wait')
        if m.mode == "ffa":
            best = max(s.kills for s in m.soldiers if s is not p)
            text = f"{t_(L,'you')} {p.kills}  |  {t_(L,'rival')} {best}  |  {sec//60}:{sec%60:02d}"
        lines = [text, text2]
        if self.net and not isinstance(self.net, Client):
            lines.append(f'IP: {self.host_ip}  ({1+len(self.net.peers)}/4)')
        if L == "fa":
            digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
            lines = [shape(x.translate(digits)) for x in lines]
        if self.opts["fps"]:
            lines.append(f"FPS {int(Clock.get_fps())}")
        self.hud.text = "\n".join(lines)
