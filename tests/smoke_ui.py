"""Runs the UI code against a fake Kivy to catch Python errors (draws nothing)."""
import os, sys, tempfile, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class Meta(type):
    def __getattr__(c, n): return Any()

class Any(metaclass=Meta):
    x = y = 0; width = right = 1280; height = top = 720
    center_x, center_y = 640, 360
    pos = size = mouse_pos = (0, 0); parent = None
    user_data_dir = tempfile.mkdtemp()
    def __init__(self, *a, **k): self.__dict__.update(k)
    def __getattr__(self, n):
        v = Any(); setattr(self, n, v); return v
    def __call__(self, *a, **k): return Any()
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def __iter__(self): return iter(())
    def __truediv__(self, o): return 1
    def __rsub__(self, o): return o

def fake(name, **values):
    m = types.ModuleType(name)
    m.__dict__.update(values)
    m.__getattr__ = lambda n: type(n, (Any,), {})
    sys.modules[name] = m

for name in ("kivy", "kivy.app", "kivy.resources", "kivy.uix.boxlayout", "kivy.uix.button",
             "kivy.uix.floatlayout", "kivy.uix.label", "kivy.uix.image", "kivy.uix.textinput",
             "kivy.uix.screenmanager", "kivy.uix.widget", "kivy.core.image", "kivy.core.text",
             "kivy.core.audio", "kivy.graphics"):
    fake(name)
fake("kivy.config", Config=Any()); fake("kivy.clock", Clock=Any(get_boottime=lambda: 1.0, get_fps=lambda: 60))
fake("kivy.core.window", Window=Any()); fake("kivy.metrics", dp=lambda v: v)
fake("kivy.utils", platform="win")
try:
    import arabic_reshaper, bidi.algorithm
except ImportError:
    fake("arabic_reshaper", reshape=str); fake("bidi"); fake("bidi.algorithm", get_display=str)

import main
from core import world
app = main.FrontlineApp(); app.build(); app.on_start()
for field, n in (("weapon",4),("mode",4),("level",3),("night",2),("weather",3),("skin",4),("helmet",4)):
    for _ in range(n+1): app.cycle(field, n)
for _ in range(9): app.next_map()
app.toggle(); app.toggle(); app.mute(); app.toggle_music()
g = app.game
for mode in main.MODES:
    g.mode, g.night, g.weather, g.name = mode, True, 1, "Ali"
    app.play()
    g.fire_uid = 1
    for _ in range(600): g.update(1/30)
    g.match.left = 0; g.update(1/30)
    app.back()
app.host(); g.update(1/30); app.back()
app.ip.text = "127.0.0.1"; app.join(); g.update(1/30); app.back()
for team in (0, 1):
    g.team = team; app.host(); g.chat_input.focus = False; g.say("hi"); g.update(1/30)
    assert g.match.player.team == team and g.match.chat
    app.back()
app.play(); c = g.match.cars[0]; g.match.player.x, g.match.player.y = c[:2]
g.use(); g.update(1/30); assert c[4] == g.match.soldiers.index(g.match.player); g.use(); assert c[4] == -1; app.back()
from ui.game import OPTIONS
for key, (n, _) in OPTIONS.items():
    for _ in range(n): app.option(key)
g.opts["fps"] = 1; app.play(); g.update(1/30); assert "FPS 60" in g.hud.text; app.back()
app.find(); assert app.finder
app.back() if app.sm.current == "game" else None
for i in range(5):
    app.mission(i); assert app.current == i
    g.match.score = [g.match.limit, 0]
    if g.match.mode == "surv": g.match.left, g.match.score = 0, [0, 0]
    g.update(1/30); assert app.unlocked == i+1; app.back(); assert g.limit is None
world.load(0); app.host()
for i in range(3): g.press(i)
g.update(1/30); touch = types.SimpleNamespace(is_mouse_scrolling=False, x=900, uid=5, button="left", pos=(900,10))
g.on_touch_down(touch); assert g.match.wait == 3 and world.current == 1 and g.match.mode == g.mode
g.update(1/30); app.back()
for field in ("mask", "gun"):
    for _ in range(5): app.cycle(field, 4)
g.mask = g.gun = 2; app.play(); g.update(1/30); assert g.match.player.mask == 2; app.back()
print("UI smoke test passed")
