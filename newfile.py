import os
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.uix.popup import Popup
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle, Line
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "NotoSansDevanagari-Regular.ttf")
FONT = FONT_PATH if os.path.exists(FONT_PATH) else "Roboto"

GREEN = (0.07, 0.42, 0.20, 1)


class MicWidget(Widget):
    """Beech ka mic + ghumti hui circular waves."""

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
                r = b + p * b * 1.8
                alpha = (1 - p) * (0.55 if self.listening else 0.25)
                Color(1, 1, 1, alpha)
                Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
            Color(1, 1, 1, 1)
            Ellipse(pos=(cx - b, cy - b), size=(2 * b, 2 * b))
            Color(*GREEN)
            RoundedRectangle(pos=(cx - 0.2 * b, cy - 0.15 * b),
                             size=(0.4 * b, 0.7 * b), radius=[0.2 * b])
            Line(circle=(cx, cy + 0.1 * b, 0.42 * b, 90, 270), width=2.5)
            Line(points=[cx, cy - 0.32 * b, cx, cy - 0.55 * b], width=2.5)
            Line(points=[cx - 0.2 * b, cy - 0.55 * b,
                         cx + 0.2 * b, cy - 0.55 * b], width=2.5)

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
            Color(1, 1, 1, 1)
            RoundedRectangle(pos=(x + w * 0.35, y + h * 0.68),
                             size=(w * 0.3, h * 0.15), radius=[dp(3)])
            RoundedRectangle(pos=(x, y + h * 0.1),
                             size=(w, h * 0.65), radius=[dp(10)])
            Color(*GREEN)
            r = h * 0.2
            Ellipse(pos=(x + w / 2 - r, y + h * 0.43 - r), size=(2 * r, 2 * r))
            Color(1, 1, 1, 1)
            r2 = r * 0.55
            Ellipse(pos=(x + w / 2 - r2, y + h * 0.43 - r2),
                    size=(2 * r2, 2 * r2))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self.on_press:
                self.on_press()
            return True
        return super().on_touch_down(touch)


class SplashScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = FloatLayout()
        with root.canvas.before:
            Color(*GREEN)
            self.bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *a: setattr(self.bg, "pos", root.pos),
                  size=lambda *a: setattr(self.bg, "size", root.size))
        self.lbl = Label(text="हमारा मक़सद देश को\nआगे बढ़ाना है",
                         font_name=FONT, font_size=dp(28), halign="center",
                         color=(1, 1, 1, 1), opacity=0,
                         pos_hint={"center_x": .5, "center_y": .5})
        root.add_widget(self.lbl)
        self.add_widget(root)

    def on_enter(self):
        Animation(opacity=1, duration=1.0).start(self.lbl)
        Clock.schedule_once(self.go_home, 3)

    def go_home(self, dt):
        self.manager.current = "home"


class HomeScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = FloatLayout()
        with root.canvas.before:
            Color(*GREEN)
            self.bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *a: setattr(self.bg, "pos", root.pos),
                  size=lambda *a: setattr(self.bg, "size", root.size))

        root.add_widget(Label(text="किसान साथी", font_name=FONT,
                              font_size=dp(26), color=(1, 1, 1, 1),
                              pos_hint={"center_x": .5, "top": .97},
                              size_hint=(1, .08)))

        self.mic = MicWidget(on_toggle=self.mic_toggled,
                             size_hint=(None, None),
                             size=(dp(330), dp(330)),
                             pos_hint={"center_x": .5, "center_y": .58})
        root.add_widget(self.mic)

        self.status = Label(text="बोलने के लिए माइक दबाएँ", font_name=FONT,
                            font_size=dp(18), color=(1, 1, 1, 1),
                            pos_hint={"center_x": .5, "center_y": .36},
                            size_hint=(1, .06))
        root.add_widget(self.status)

        root.add_widget(CameraIcon(on_press=self.open_camera,
                                   size_hint=(None, None),
                                   size=(dp(56), dp(46)),
                                   pos_hint={"center_x": .5, "center_y": .26}))
        root.add_widget(Label(text="फोटो खींचें", font_name=FONT,
                              font_size=dp(14), color=(1, 1, 1, .9),
                              pos_hint={"center_x": .5, "center_y": .19},
                              size_hint=(1, .05)))
        self.add_widget(root)

    def mic_toggled(self, listening):
        self.status.text = ("सुन रहा हूँ... बोलिए" if listening
                            else "बोलने के लिए माइक दबाएँ")
        # TODO (Step 2): yahan voice recognition judega

    def open_camera(self):
        path = os.path.join(BASE, "crop_photo.jpg")
        try:
            from plyer import camera
            camera.take_picture(filename=path, on_complete=self.photo_done)
        except Exception:
            self.popup("कैमरा अभी इस फोन/मोड में उपलब्ध नहीं है")

    def photo_done(self, path):
        # TODO (Step 3): yahan photo ki jaankari wala AI judega
        self.popup("फोटो मिल गई!\nजानकारी जल्द मिलेगी")

    def popup(self, msg):
        Popup(title="", separator_height=0,
              content=Label(text=msg, font_name=FONT, halign="center"),
              size_hint=(.8, .3)).open()


class KisanApp(App):
    def build(self):
        sm = ScreenManager(transition=FadeTransition(duration=0.6))
        sm.add_widget(SplashScreen(name="splash"))
        sm.add_widget(HomeScreen(name="home"))
        return sm


KisanApp().run()