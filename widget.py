import os
import math
import time
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Ellipse, RoundedRectangle, Line
from kivy.clock import Clock
from kivy.metrics import dp
from helpers import GREEN, FONT, make_texture


class DotsWidget(Widget):
    N = 8

    def __init__(self, **kw):
        super().__init__(**kw)
        self.mode = "off"
        self.levels = [0.0] * self.N
        self.t = 0.0
        self.bind(pos=self.redraw, size=self.redraw)
        Clock.schedule_interval(self.tick, 1 / 20)

    def push(self, lvl):
        lvl = max(lvl, self.levels[-1] * 0.6)
        self.levels = self.levels[1:] + [lvl]

    def tick(self, dt):
        self.t += dt
        if self.mode == "think":
            self.levels = [0.15 + 0.35 * (0.5 + 0.5 * math.sin(
                self.t * 5 - i * 0.7)) for i in range(self.N)]
        self.redraw()

    def redraw(self, *a):
        self.canvas.clear()
        if self.mode == "off":
            return
        x, y = self.pos
        w, h = self.size
        gap = w / self.N
        with self.canvas:
            Color(*GREEN)
            for i, lv in enumerate(self.levels):
                d = dp(7) + lv * dp(26)
                cx = x + gap * (i + 0.5)
                cy = y + h / 2
                Ellipse(pos=(cx - d / 2, cy - d / 2), size=(d, d))


class MicWidget(Widget):
    def __init__(self, on_toggle=None, **kw):
        super().__init__(**kw)
        self.on_toggle = on_toggle
        self.listening = False
        self.phase = 0.0
        self.bind(pos=self.redraw, size=self.redraw)
        Clock.schedule_interval(self.tick, 1 / 30)

    def tick(self, dt):
        speed = 0.9 if self.listening else 0.25
        self.phase = (self.phase + dt * speed) % 1
        self.redraw()

    def redraw(self, *a):
        self.canvas.clear()
        cx, cy = self.center
        b = min(self.size) * 0.2
        with self.canvas:
            for i in range(3):
                p = (self.phase + i / 3) % 1
                r = b + p * b * 1.6
                alpha = (1 - p) * (0.45 if self.listening else 0.25)
                Color(GREEN[0], GREEN[1], GREEN[2], alpha)
                Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
            Color(*GREEN)
            Ellipse(pos=(cx - b, cy - b), size=(2 * b, 2 * b))
            Color(1, 1, 1, 1)
            RoundedRectangle(pos=(cx - 0.2 * b, cy - 0.15 * b),
                             size=(0.4 * b, 0.7 * b), radius=[0.2 * b])
            Line(circle=(cx, cy + 0.1 * b, 0.42 * b, 90, 270), width=2)
            Line(points=[cx, cy - 0.32 * b, cx, cy - 0.55 * b], width=2)
            Line(points=[cx - 0.2 * b, cy - 0.55 * b,
                         cx + 0.2 * b, cy - 0.55 * b], width=2)

    def on_touch_down(self, touch):
        cx, cy = self.center
        b = min(self.size) * 0.2
        if (touch.x - cx) ** 2 + (touch.y - cy) ** 2 <= (b * 1.3) ** 2:
            self.listening = not self.listening
            if self.on_toggle:
                self.on_toggle(self.listening)
            return True
        return super().on_touch_down(touch)


class CameraIcon(Widget):
    def __init__(self, on_press=None, **kw):
        super().__init__(**kw)
        self.on_press = on_press
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.canvas.clear()
        x, y = self.pos
        w, h = self.size
        with self.canvas:
            Color(*GREEN)
            RoundedRectangle(pos=(x + w * 0.35, y + h * 0.68),
                             size=(w * 0.3, h * 0.15), radius=[dp(3)])
            RoundedRectangle(pos=(x, y + h * 0.1),
                             size=(w, h * 0.65), radius=[dp(10)])
            Color(1, 1, 1, 1)
            r = h * 0.2
            Ellipse(pos=(x + w / 2 - r, y + h * 0.43 - r),
                    size=(2 * r, 2 * r))
            Color(*GREEN)
            r2 = r * 0.55
            Ellipse(pos=(x + w / 2 - r2, y + h * 0.43 - r2),
                    size=(2 * r2, 2 * r2))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self.on_press:
                self.on_press()
            return True
        return super().on_touch_down(touch)


class PhotoRow(ButtonBehavior, BoxLayout):
    def __init__(self, path, mtime, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None,
                         height=dp(84), spacing=dp(12), padding=dp(4), **kw)
        self.path = path
        self.img = Image(size_hint=(None, 1), width=dp(76))
        self.add_widget(self.img)
        name = os.path.basename(path)
        when = time.strftime("%d-%m-%Y  %I:%M %p", time.localtime(mtime))
        lbl = Label(text=name + "\n" + when, font_name=FONT,
                    font_size=dp(14), halign="left", valign="middle")
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.add_widget(lbl)

    def load(self):
        tex = make_texture(self.path)
        if tex:
            self.img.texture = tex
            
            
            from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window
from kivy.utils import escape_markup


class ChatPopup:
    def __init__(self, on_close=None):
        self.on_close = on_close
        self.q = ""
        self.a = ""
        self.note = ""
        sv = ScrollView()
        self.lbl = Label(markup=True, font_name=FONT, font_size=dp(17),
                         size_hint_y=None, halign="left", valign="top",
                         text_size=(Window.width * 0.78, None))
        self.lbl.bind(texture_size=lambda i, v: setattr(i, "height", v[1]))
        sv.add_widget(self.lbl)
        box = BoxLayout(orientation="vertical", spacing=dp(8))
        box.add_widget(sv)
        btn = Button(text="बंद करें", font_name=FONT,
                     size_hint_y=None, height=dp(46))
        box.add_widget(btn)
        btn.bind(on_release=lambda *a: self.close())
        self.pop = Popup(title="", separator_height=0, content=box,
                         size_hint=(.92, .75), auto_dismiss=False)
        self.refresh()
        self.pop.open()

    def refresh(self):
        t = ""
        if self.q:
            t += "[b]आपने पूछा:[/b]\n" + escape_markup(self.q)
        if self.note:
            t += "\n\n" + escape_markup(self.note)
        if self.a:
            t += "\n\n[color=#42a5f5]" + escape_markup(self.a) + "[/color]"
        if not t:
            t = " "
        self.lbl.text = t

    def set_note(self, s):
        self.note = s
        self.refresh()

    def set_question(self, s):
        self.q = s
        self.refresh()

    def set_answer(self, s):
        self.a = s
        self.refresh()

    def close(self):
        try:
            self.pop.dismiss()
        except Exception:
            pass
        if self.on_close:
            self.on_close()
            
            
class KeyboardIcon(Widget):
    def __init__(self, on_press=None, **kw):
        super().__init__(**kw)
        self.on_press = on_press
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.canvas.clear()
        x, y = self.pos
        w, h = self.size
        with self.canvas:
            Color(*GREEN)
            RoundedRectangle(pos=(x, y + h * 0.1), size=(w, h * 0.8),
                             radius=[dp(8)])
            Color(1, 1, 1, 1)
            kw_ = w * 0.11
            kh = h * 0.14
            for row in range(3):
                cnt = 6 if row < 2 else 0
                for i in range(cnt):
                    kx = x + w * 0.1 + i * (kw_ + w * 0.027)
                    ky = y + h * (0.62 - row * 0.2)
                    RoundedRectangle(pos=(kx, ky), size=(kw_, kh),
                                     radius=[dp(2)])
            RoundedRectangle(pos=(x + w * 0.22, y + h * 0.2),
                             size=(w * 0.56, kh), radius=[dp(2)])

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self.on_press:
                self.on_press()
            return True
        return super().on_touch_down(touch)