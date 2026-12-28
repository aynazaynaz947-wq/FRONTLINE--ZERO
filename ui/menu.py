import math, random
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle, Line, Ellipse, RoundedRectangle, PushMatrix, PopMatrix, Rotate
from kivy.metrics import dp
from kivy.uix.button import Button
from kivy.uix.widget import Widget

class MenuButton(Button):
    def __init__(self, **kw):
        super().__init__(background_normal="", background_down="", background_color=(0,0,0,0), **kw)
        self.bind(pos=self.paint, size=self.paint, state=self.paint)

    def paint(self, *a):
        down = self.state == "down"
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*((.85,.6,.15,.95) if down else (.09,.14,.11,.88)))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            Color(.95,.72,.2,1)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)), width=1.2)
            Rectangle(pos=(self.x+dp(8), self.y+dp(8)), size=(dp(4), self.height-dp(16)))

class Background(Widget):
    """Animated night battlefield: radar sweep, embers, patrolling soldiers."""
    def __init__(self, **kw):
        super().__init__(**kw)
        self.frames = [CoreImage(f"assets/soldier{i}.png").texture for i in range(4)]
        self.embers = [[random.random(), random.random(), random.uniform(.02,.09)] for _ in range(60)]
        self.time = 0
        Clock.schedule_interval(self.tick, 1/30)

    def tick(self, dt):
        if not self.get_root_window() or self.parent.manager.current != "menu":
            return
        self.time += dt
        t, w, h = self.time, self.width, self.height
        self.canvas.clear()
        with self.canvas:
            for i in range(16):  # sky gradient
                k = i/16
                Color(.09-.06*k, .11-.07*k, .09-.04*k)
                Rectangle(pos=(0, h*k), size=(w, h/16+1))
            cx, cy = w*.3, h*.42
            Color(.3,.8,.4,.18)
            for r in (.12,.22,.32):
                Line(circle=(cx, cy, h*r), width=1.2)
            for i in range(14):
                a = t*1.2 - i*.05
                Color(.3,.9,.45,.35*(1-i/14))
                Line(points=[cx, cy, cx+math.cos(a)*h*.32, cy+math.sin(a)*h*.32], width=2)
            for e in self.embers:
                e[1] = (e[1]+e[2]*dt) % 1
                Color(1,.55,.15,.7*(1-e[1]))
                Ellipse(pos=(e[0]*w+math.sin(t+e[0]*9)*dp(8), e[1]*h), size=(dp(3),dp(3)))
            for i in range(3):
                x = (t*(40+i*12)+i*w/3) % (w+200) - 100
                PushMatrix()
                Color(.45,.55,.45,.8)
                Rectangle(texture=self.frames[int(t*7+i)%4], pos=(x, h*.02+i*dp(12)), size=(dp(70),dp(70)))
                PopMatrix()
