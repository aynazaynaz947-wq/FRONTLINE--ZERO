import json, os
from kivy.config import Config
from kivy.clock import Clock
Config.set("input", "mouse", "mouse,disable_multitouch")
from kivy.app import App
from kivy.core.window import Window
from kivy.utils import platform
from kivy.metrics import dp
from kivy.resources import resource_add_path
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.core.audio import SoundLoader
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from localization.strings import t, shape, S
from ui.game import Game, OPTIONS
from core.match import MODES
from ui.menu import MenuButton, Background
from core import net, world, profile
from core.campaign import MISSIONS, TEXT
from kivy.uix.textinput import TextInput

ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, "assets/fonts/DejaVuSans.ttf")

class FrontlineApp(App):
    title = "FRONTLINE: ZERO"
    icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets/icon.png")

    music_on = True
    unlocked, current, before = 0, None, None

    def build(self):
        os.chdir(ROOT); resource_add_path(ROOT)
        self.path = os.path.join(self.user_data_dir, "settings.json")
        try:
            with open(self.path, encoding="utf-8") as f:
                self.lang = json.load(f)["lang"]
            assert self.lang in ("fa", "en")
        except Exception:
            self.lang = "fa"
        self.sm = ScreenManager(transition=FadeTransition(duration=.25))
        menu, play = Screen(name="menu"), Screen(name="game")
        col = BoxLayout(orientation="vertical", spacing=dp(5), size_hint=(.4,.92))
        self.col = col
        menu.add_widget(Background())
        self.heading = Label(text="[color=f2b83a]FRONTLINE[/color]\n[size=80sp]ZERO[/size]", markup=True,
                             font_size="46sp", bold=True, halign="center", size_hint=(.5,.3))
        menu.add_widget(self.heading)
        self.texts = {}
        def button(key, action, **kw):
            b = MenuButton(font_name=FONT, font_size="19sp", **kw)
            b.bind(on_release=lambda *_: (self.game.play_sound("click"), action()))
            self.texts[key] = b
            return b
        self.texts["stage"] = Label(font_name=FONT)
        col.add_widget(self.texts["stage"])
        col.add_widget(button("map", self.next_map))
        for key, field, count in (("weapon","weapon",4), ("mode","mode",5), ("level","level",3), ("night","night",2), ("weather","weather",3), ("team","team",2)):
            col.add_widget(button(key, lambda f=field, n=count: self.cycle(f, n)))
        col.add_widget(button("character", lambda: setattr(self.sm, "current", "character")))
        col.add_widget(button("campaign", lambda: setattr(self.sm, "current", "campaign")))
        col.add_widget(button("custom", lambda: setattr(self.sm, "current", "custom")))
        col.add_widget(button("play", self.play))
        col.add_widget(button("host", self.host))
        self.ip = TextInput(hint_text="Host IP: 192.168.x.x", multiline=False, halign="center")
        col.add_widget(self.ip)
        col.add_widget(button("find", self.find))
        col.add_widget(button("join", self.join))
        col.add_widget(button("settings", lambda: setattr(self.sm, "current", "settings")))
        col.add_widget(button("quit", self.stop))
        menu.add_widget(col)
        layer = FloatLayout()
        self.game = Game()
        layer.add_widget(self.game)
        layer.add_widget(button("menu", self.back, size_hint=(None,None),
                         size=(dp(110),dp(46)), pos_hint={"x":.01,"top":.98}))
        for i, (sign, f) in enumerate((("+",1.15), ("-",1/1.15))):
            b = Button(text=sign, size_hint=(None,None), size=(dp(56),dp(56)),
                       pos_hint={"right":.98,"y":.05+i*.13})
            b.bind(on_release=lambda _, f=f: self.game.set_zoom(f))
            layer.add_widget(b)
        self.game.hud = Label(font_name=FONT, halign="center", size_hint=(.6,None),
                              height=dp(60), pos_hint={"x":.14,"top":.99})
        layer.add_widget(self.game.hud)
        self.pads = []
        jeep = Button(text="E", size_hint=(None,None), size=(dp(56),dp(56)),
                      pos_hint={"right":.98,"y":.31})
        jeep.bind(on_release=lambda *_: self.game.use())
        self.pads += [w for w in layer.children if getattr(w, 'text', '') in ('+', '-')] + [jeep]
        layer.add_widget(jeep)
        lobby = BoxLayout(orientation="vertical", spacing=dp(8), size_hint=(.34,None),
                          height=dp(160), pos_hint={"x":.02,"center_y":.55})
        buttons = []
        for i in range(3):
            b = MenuButton(font_name=FONT)
            b.bind(on_release=lambda _, i=i: self.game.press(i))
            lobby.add_widget(b); buttons.append(b)
        layer.add_widget(lobby)
        self.game.lobby = (lobby, buttons)
        row = BoxLayout(size_hint=(.42,None), height=dp(46), pos_hint={"center_x":.68,"y":.01})
        entry = TextInput(multiline=False, font_name=FONT, hint_text="Chat")
        def send(*_):
            self.game.say(entry.text)
            entry.text = ""
        entry.bind(on_text_validate=send)
        row.add_widget(entry)
        ok = Button(text=">", size_hint_x=.2)
        ok.bind(on_release=send)
        row.add_widget(ok)
        log = Label(font_name=FONT, size_hint=(.45,None), height=dp(130), pos_hint={"x":.14,"y":.09})
        layer.add_widget(log); layer.add_widget(row)
        self.game.chat_box, self.game.chat_log, self.game.chat_input = row, log, entry
        play.add_widget(layer)
        self.sm.add_widget(menu); self.sm.add_widget(play)
        character = Screen(name="character")
        box = BoxLayout(orientation="vertical", spacing=dp(12), padding=dp(30))
        self.preview = Image()
        box.add_widget(self.preview)
        self.nick = TextInput(hint_text='Name', multiline=False, size_hint_y=None, height=dp(48),
                              font_name=FONT, halign='center')
        self.nick.bind(text=lambda _, v: setattr(self.game, 'name', v.strip()[:12]))
        box.add_widget(self.nick)
        for key in ("skin", "helmet", "mask", "gun"):
            box.add_widget(button(key, lambda k=key: self.cycle(k, 4), size_hint_y=None, height=dp(56)))
        box.add_widget(button("done", lambda: (self.save(), setattr(self.sm, "current", "menu")), size_hint_y=None, height=dp(56)))
        character.add_widget(box)
        self.sm.add_widget(character)
        campaign = Screen(name="campaign")
        box = BoxLayout(orientation="vertical", spacing=dp(8), padding=(dp(60), dp(16)))
        for i in range(len(MISSIONS)):
            box.add_widget(button(f"m{i}", lambda i=i: self.mission(i), halign="center"))
        box.add_widget(button("home", lambda: setattr(self.sm, "current", "menu")))
        campaign.add_widget(box)
        self.sm.add_widget(campaign)
        custom = Screen(name="custom")
        box = BoxLayout(orientation="vertical", spacing=dp(12), padding=dp(60))
        for key in ("bots", "mtime", "goal"):
            box.add_widget(button(key, lambda k=key: self.option(k)))
        box.add_widget(button("custom_back", lambda: setattr(self.sm, "current", "menu")))
        custom.add_widget(box)
        self.sm.add_widget(custom)
        settings = Screen(name="settings")
        box = BoxLayout(orientation="vertical", spacing=dp(5), padding=(dp(60), dp(12)))
        for key, action in (("lang", self.toggle), ("sound", self.mute), ("music", self.toggle_music),
                            *((k, lambda k=k: self.option(k)) for k in OPTIONS if k not in ("bots", "mtime", "goal")),
                            ("back", lambda: setattr(self.sm, "current", "menu"))):
            box.add_widget(button(key, action))
        settings.add_widget(box)
        self.sm.add_widget(settings)
        self.music, self.music_on = SoundLoader.load("assets/sfx/music.wav"), True
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
                self.game.sound = bool(d.get("sound", True))
                self.unlocked = int(d.get('campaign', 0))
                self.music_on = bool(d.get('music', True))
                self.nick.text = str(d.get('name', ''))[:12]
                self.game.team = int(d.get("team", 0)) % 2
                for k, (n, default) in OPTIONS.items():
                    self.game.opts[k] = int(d.get("opts", {}).get(k, default)) % n
                for k in ("skin", "helmet", "mask", "gun", "weapon"):
                    setattr(self.game, k, int(d.get(k, 0)) % 4)
        except Exception:
            pass
        self.stats = os.path.join(self.user_data_dir, "profile.json")
        self.game.on_end = self.finished
        Window.bind(on_keyboard=self.escape)
        self.refresh()
        return self.sm

    def refresh(self):
        fa = self.lang == "fa"
        self.col.pos_hint = {"x": .56 if fa else .04, "center_y": .5}
        self.heading.pos_hint = {"x": .03 if fa else .47, "top": .92}
        g = self.game
        self.preview.source = f"assets/soldier0_{g.skin}.png" if g.skin else "assets/soldier0.png"
        names = {"mask": f"mask{g.mask}", "gun": f"gun{g.gun}", "team": f"team{g.team}", "music": "music_on" if self.music_on else "music_off", "weather": f"weather{g.weather}", "skin": f"skin{g.skin}", "helmet": f"helmet{g.helmet}", "weapon": f"weapon{g.weapon}", "mode": g.mode, "level": f"level{g.level}", "night": "night" if g.night else "day"}
        for key, widget in self.texts.items():
            if key in [f"m{i}" for i in range(len(MISSIONS))]:
                i = int(key[1])
                title, goal = TEXT[self.lang][i]
                if i > self.unlocked:
                    goal = S[self.lang]["locked"]
                widget.disabled = i > self.unlocked
                widget.text = shape(title) + "\n" + shape(goal)
                continue
            if key in OPTIONS:
                v = g.opts[key]
                if key in ("bots", "mtime", "goal"):
                    value = str((v+1, (3,5,10)[v % 3], ("×0.5","×1","×2")[v % 3])[("bots","mtime","goal").index(key)])
                    if self.lang == "fa": value = value.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
                    widget.text = shape(f"{S[self.lang][key]}: {value}")
                    continue
                if key in ("mvol", "svol"): value = f"{v*25}%"
                elif key in ("fps", "full"): value = S[self.lang][("off", "on")[v]]
                else: value = S[self.lang][("low", "high")[v] if key == "quality" else ("low", "mid", "high")[v]]
                if self.lang == "fa": value = value.translate(str.maketrans("0123456789%", "۰۱۲۳۴۵۶۷۸۹٪"))
                widget.text = shape(f"{S[self.lang][key]}: {value}")
                continue
            if key == "stage":
                d = profile.load(os.path.join(self.user_data_dir, "profile.json"))
                line = " | ".join([S[self.lang][f"rank{profile.rank(d)}"]] +
                    [f"{S[self.lang][k]} {v}" for k, v in (("lvl", profile.level(d)),
                     ("wins", d["wins"]), ("losses", d["losses"]))])
                if self.lang == "fa": line = line.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
                more = f"{S[self.lang]['daily']} {profile.daily(d)}/{profile.GOAL} | {S[self.lang]['awards']} {profile.achievements(d)}/3"
                if self.lang == "fa": more = more.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
                widget.text = shape(line) + "\n" + shape(more)
                continue
            if key in names:
                widget.text = t(self.lang, names[key])
                continue
            if key == "sound":
                widget.text = t(self.lang, "sound_on" if self.game.sound else "sound_off")
                continue
            widget.text = t(self.lang, f'map{world.current}' if key == 'map' else key)

    def next_map(self):
        world.load(world.current+1); self.refresh()

    def toggle(self):
        self.lang = "en" if self.lang == "fa" else "fa"
        self.refresh()
        self.save()

    def cycle(self, field, n):
        g = self.game
        if field in ("mask", "gun"):  # one more option unlocks per level
            n = min(4, profile.level(profile.load(os.path.join(self.user_data_dir, "profile.json"))))
        if field == "mode": g.mode = MODES[(MODES.index(g.mode)+1) % n]
        else: setattr(g, field, (int(getattr(g, field))+1) % n)
        self.refresh()
        self.save()

    def play_music(self):
        if self.music:
            self.music.loop, self.music.volume = True, self.game.opts['mvol']/4
            self.music.play() if self.music_on else self.music.stop()

    def toggle_music(self):
        self.music_on = not self.music_on
        self.play_music(); self.refresh(); self.save()

    def on_start(self):
        self.apply()
        self.play_music()

    def option(self, key):
        o = self.game.opts
        o[key] = (o[key]+1) % OPTIONS[key][0]
        self.apply(); self.refresh(); self.save()

    def apply(self):
        o = self.game.opts
        if self.music:
            self.music.volume = o["mvol"]/4
        if platform != "android":
            Window.fullscreen = "auto" if o["full"] else False
        size = dp(56)*(.8, 1, 1.35)[o["bsize"]]
        for i, pad in enumerate(self.pads):
            pad.pos_hint = {"right": .98}
            pad.size = (size, size)
            pad.y = dp(12) + i*(size+dp(10))

    def mute(self):
        self.game.sound = not self.game.sound
        self.refresh()
        self.save()

    def save(self):
        with open(self.path+".tmp", "w", encoding="utf-8") as f:
            json.dump({"lang": self.lang, "sound": self.game.sound,
                       "skin": self.game.skin, "helmet": self.game.helmet, "mask": self.game.mask, "gun": self.game.gun,
                       "weapon": self.game.weapon,
                       "music": self.music_on, "team": self.game.team, "campaign": self.unlocked, "opts": self.game.opts, "name": self.game.name}, f)
        os.replace(self.path+".tmp", self.path)

    def play(self):
        self.sm.current = "game"; self.game.lang = self.lang; self.game.start()

    def host(self):
        try:
            server = net.Host()
        except OSError as e:
            self.texts["stage"].text = str(e); return
        self.play()
        self.game.net = server
        self.game.match.wait = -1
        self.ip.text = net.local_ip()
        self.game.host_ip = self.ip.text

    def find(self):
        if getattr(self, "finder", None):
            return
        self.finder, tries = net.Finder(), [0]
        self.texts["stage"].text = t(self.lang, "searching")
        def poll(dt):
            tries[0] += 1
            rooms = self.finder.poll()
            if not rooms and tries[0] < 8:
                return True
            self.finder.close()
            self.finder = None
            if rooms:
                ip, (name, n) = next(iter(rooms.items()))
                self.ip.text = ip
                self.texts["stage"].text = f"{shape(name)}  {n}/4  -  {t(self.lang, 'found')}"
            else:
                self.texts["stage"].text = t(self.lang, "noroom")
            return False
        Clock.schedule_interval(poll, .25)

    def mission(self, i):
        if i > self.unlocked:
            return
        g = self.game
        self.before = (world.current, g.mode, g.level, g.weather, g.night, g.team)
        world_map, g.mode, g.level, g.weather, g.night, g.limit = MISSIONS[i]
        g.team, self.current = 0, i
        world.load(world_map)
        self.play()

    def finished(self, kills, deaths, won):
        profile.record(self.stats, kills, deaths, won)
        if self.current is not None and won:
            self.unlocked = max(self.unlocked, self.current+1)
        self.refresh()

    def join(self):
        ip = self.ip.text.strip()
        try:
            net.socket.inet_aton(ip)
        except OSError:
            self.ip.text = ""; return
        self.play()
        self.game.net = net.Client(ip)

    def back(self):
        self.game.stop(); self.sm.current = "menu"
        self.refresh()
        if self.current is not None:
            g = self.game
            n, g.mode, g.level, g.weather, g.night, g.team = self.before
            world.load(n)
            self.current, g.limit = None, None
            self.save(); self.refresh()

    def escape(self, win, key, *a):
        if key == 27 and self.sm.current == "game":
            self.back(); return True
        return False

if __name__ == "__main__":
    FrontlineApp().run()
