import os
import time
import threading
from kivy.app import App
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, Rectangle
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp
from helpers import (
    FONT, GREEN, SPLASH_SECONDS, MAX_RECORD_SECONDS,
    find_background, list_photos, launch_camera_app,
    ask_gemini, Recorder, speak, stop_speech
)
from widget import (
    DotsWidget, MicWidget, CameraIcon, PhotoRow, ChatPopup
)
from chat import ChatBox, on_app_resume
from yojana import open_yojana, RupeeButton
from mandi import open_mandi, TarajuButton
from mausam import open_mausam, MausamButton
from seekho import open_seekho, SeekhoButton
from settings import open_settings, SettingsButton, theme
try:
    from db_cache import init_cache_db, get_cache, set_cache
except Exception:
    init_cache_db = None
    get_cache = None
    set_cache = None


def split_answer(text):
    t = text.strip()
    if t.startswith("आपका सवाल"):
        first, _, rest = t.partition("\n")
        q = first.split(":", 1)[-1].strip()
        return q, rest.strip()
    return "", t


class SplashScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = FloatLayout()
        with root.canvas.before:
            Color(*GREEN)
            self.bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(
            pos=lambda *a: setattr(self.bg, "pos", root.pos),
            size=lambda *a: setattr(self.bg, "size", root.size),
        )
        self.lbl = Label(
            text="हमारा मक़सद देश को\nआगे बढ़ाना है",
            font_name=FONT,
            font_size=dp(28),
            halign="center",
            color=(1, 1, 1, 1),
            opacity=0,
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        root.add_widget(self.lbl)
        self.add_widget(root)

    def on_enter(self):
        Animation(opacity=1, duration=1.0).start(self.lbl)
        Clock.schedule_once(self.go_home, SPLASH_SECONDS)

    def go_home(self, dt):
        self.manager.current = "home"


class HomeScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.cam_time = 0
        self.recorder = Recorder()
        self.rec_start = 0
        self.sample_ev = None
        self.chat = None
        root = FloatLayout()

        tex = None
        bg_path = find_background()
        if bg_path:
            try:
                tex = CoreImage(bg_path).texture
            except Exception:
                tex = None

        with root.canvas.before:
            Color(1, 1, 1, 1)
            self.bg = Rectangle(pos=root.pos, size=root.size, texture=tex)
        root.bind(
            pos=lambda *a: setattr(self.bg, "pos", root.pos),
            size=lambda *a: setattr(self.bg, "size", root.size),
        )
        with root.canvas.before:
            self.ov_color = Color(0, 0, 0, 0)
            self.ov = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *a: setattr(self.ov, "pos", root.pos),
                  size=lambda *a: setattr(self.ov, "size", root.size))
        self.rootbox = root

        root.add_widget(Label(
            text="किसान साथी",
            font_name=FONT,
            font_size=dp(26),
            color=GREEN,
            pos_hint={"center_x": 0.5, "top": 0.97},
            size_hint=(1, 0.08),
        ))

        self.dots = DotsWidget(
            size_hint=(None, None),
            size=(dp(220), dp(40)),
            pos_hint={"center_x": 0.5, "center_y": 0.66},
        )
        root.add_widget(self.dots)

        self.mic = MicWidget(
            on_toggle=self.mic_toggled,
            size_hint=(None, None),
            size=(dp(150), dp(150)),
            pos_hint={"center_x": 0.78, "center_y": 0.50},
        )
        root.add_widget(self.mic)

        root.add_widget(CameraIcon(
            on_press=self.open_camera,
            size_hint=(None, None),
            size=(dp(50), dp(41)),
            pos_hint={"center_x": 0.78, "center_y": 0.385},
        ))
        root.add_widget(Label(
            text="फोटो खींचें",
            font_name=FONT,
            font_size=dp(13),
            color=GREEN,
            size_hint=(None, None),
            size=(dp(110), dp(24)),
            pos_hint={"center_x": 0.78, "center_y": 0.345},
        ))

        root.add_widget(Button(
            text="गैलरी",
            font_name=FONT,
            font_size=dp(15),
            background_normal="",
            background_color=GREEN,
            color=(1, 1, 1, 1),
            size_hint=(None, None),
            size=(dp(110), dp(42)),
            pos_hint={"center_x": 0.78, "center_y": 0.29},
            on_release=lambda *a: self.open_gallery(),
        ))

        self.status = Label(
            text="बोलने के लिए माइक दबाएँ",
            font_name=FONT,
            font_size=dp(17),
            color=GREEN,
            pos_hint={"center_x": 0.5, "center_y": 0.08},
            size_hint=(1, 0.06),
        )
        root.add_widget(self.status)

        ybtn = RupeeButton()
        ybtn.size_hint = (None, None)
        ybtn.size = (dp(64), dp(64))
        ybtn.pos_hint = {"center_x": 0.14, "center_y": 0.50}
        ybtn.bind(on_release=lambda *a: open_yojana())
        root.add_widget(ybtn)

        mbtn = TarajuButton()
        mbtn.size_hint = (None, None)
        mbtn.size = (dp(64), dp(64))
        mbtn.pos_hint = {"center_x": 0.14, "center_y": 0.63}
        mbtn.bind(on_release=lambda *a: open_mandi())
        root.add_widget(mbtn)

        wbtn2 = MausamButton()
        wbtn2.size_hint = (None, None)
        wbtn2.size = (dp(64), dp(64))
        wbtn2.pos_hint = {"center_x": 0.14, "center_y": 0.37}
        wbtn2.bind(on_release=lambda *a: open_mausam())
        root.add_widget(wbtn2)

        sbtn = SeekhoButton()
        sbtn.size_hint = (None, None)
        sbtn.size = (dp(64), dp(64))
        sbtn.pos_hint = {"center_x": 0.78, "center_y": 0.66}
        sbtn.bind(on_release=lambda *a: open_seekho())
        root.add_widget(sbtn)
        
        stbtn = SettingsButton()
        stbtn.size_hint = (None, None)
        stbtn.size = (dp(40), dp(40))
        stbtn.pos_hint = {"center_x": .09, "center_y": .93}
        stbtn.bind(on_release=lambda *a: open_settings(self.apply_theme))
        root.add_widget(stbtn)
        self.apply_theme()

        wbtn = Button(text="लिखकर पूछें", font_name=FONT)
        wbtn.font_size = dp(16)
        wbtn.background_normal = ""
        wbtn.background_color = GREEN
        wbtn.size_hint = (None, None)
        wbtn.size = (dp(220), dp(46))
        wbtn.pos_hint = {"center_x": 0.5, "center_y": 0.16}
        wbtn.bind(on_release=lambda *a: ChatBox())
        root.add_widget(wbtn)

        self.add_widget(root)

    def apply_theme(self):
        ov, txt = theme()
        self.ov_color.rgba = ov
        for w in self.rootbox.children:
            if type(w) is Label:
                w.color = txt

    # ---------- Chat popup ----------
    def open_chat(self):
        if self.chat is not None:
            self.chat.close()
        self.chat = ChatPopup(on_close=self.chat_closed)

    def chat_closed(self):
        stop_speech()
        self.chat = None


    # ---------- Mic ----------
    def mic_toggled(self, listening):
        if listening:
            self.start_recording()
        else:
            self.finish_recording()

    def start_recording(self):
        if not self.recorder.has_permission():
            self.recorder.ask_permission()
            self.mic.listening = False
            self.status.text = "माइक की अनुमति दें, फिर माइक दोबारा दबाएँ"
            return
        try:
            self.recorder.start()
        except Exception as e:
            self.mic.listening = False
            self.show_text("माइक चालू नहीं हो पाया।\n" + str(e)[:200])
            return
        self.rec_start = time.time()
        self.dots.levels = [0.0] * DotsWidget.N
        self.dots.mode = "listen"
        self.status.text = "सुन रहा हूँ... पूरा होने पर माइक दबाएँ"
        self.open_chat()
        self.chat.set_note(
            "सुन रहा हूँ... बोलिए।\n"
            "पूरा होने पर माइक दोबारा दबाएँ।"
        )
        self.sample_ev = Clock.schedule_interval(self.sample, 0.08)

    def sample(self, dt):
        self.dots.push(self.recorder.level())
        if time.time() - self.rec_start > MAX_RECORD_SECONDS:
            self.mic.listening = False
            self.finish_recording()

    def finish_recording(self):
        if self.sample_ev:
            self.sample_ev.cancel()
            self.sample_ev = None
        if self.recorder.rec is None:
            return
        path = self.recorder.stop()
        self.dots.mode = "off"
        if not path or not os.path.exists(path) or os.path.getsize(path) < 2000:
            self.status.text = "बोलने के लिए माइक दबाएँ"
            if self.chat is not None:
                self.chat.set_note(
                    "आवाज़ साफ़ नहीं आई।\n"
                    "माइक दबाकर दोबारा बोलिए।"
                )
            return
        self.process_photo(path)

    # ---------- Camera ----------
    def open_camera(self):
        try:
            self.cam_time = time.time()
            launch_camera_app()
            self.status.text = "फोटो खींचकर ऐप में वापस आएँ"
        except Exception:
            self.cam_time = 0
            self.show_text(
                "कैमरा नहीं खुल पाया।\n"
                "'गैलरी' दबाकर फोटो चुनें।"
            )

    def after_camera(self):
        if self.cam_time:
            Clock.schedule_once(self.pick_latest, 1.5)

    def pick_latest(self, dt):
        for mt, p in list_photos(5):
            if mt >= self.cam_time - 5:
                self.cam_time = 0
                self.process_photo(p)
                return
        self.cam_time = 0
        self.status.text = "बोलने के लिए माइक दबाएँ"
        self.show_text(
            "नई फोटो नहीं मिली।\n"
            "'गैलरी' दबाकर फोटो चुनें।"
        )

    # ---------- Gallery ----------
    def open_gallery(self):
        photos = list_photos()
        if not photos:
            self.show_text(
                "कोई फोटो नहीं मिली।\n"
                "फोटो की अनुमति दें।"
            )
            return
        grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        grid.bind(minimum_height=grid.setter("height"))
        sv = ScrollView()
        sv.add_widget(grid)
        box = BoxLayout(orientation="vertical", spacing=dp(6))
        box.add_widget(Label(
            text="फोटो चुनें",
            font_name=FONT,
            font_size=dp(18),
            size_hint_y=None,
            height=dp(40),
        ))
        box.add_widget(sv)
        close = Button(
            text="बंद करें",
            font_name=FONT,
            size_hint_y=None,
            height=dp(46),
        )
        box.add_widget(close)
        pop = Popup(
            title="",
            separator_height=0,
            content=box,
            size_hint=(0.95, 0.92),
        )
        close.bind(on_release=lambda *a: pop.dismiss())

        def chosen(row):
            pop.dismiss()
            self.process_photo(row.path)

        for i, (mt, p) in enumerate(photos):
            row = PhotoRow(p, mt)
            row.bind(on_release=chosen)
            grid.add_widget(row)
            Clock.schedule_once(lambda dt, r=row: r.load(), 0.06 * i)
        pop.open()

    # ---------- Gemini ----------
    def process_photo(self, path):
        voice = path.lower().endswith(".aac")
        self.status.text = "जानकारी ढूँढ रहा हूँ... रुकिए"
        self.dots.mode = "think"
        if self.chat is None or not voice:
            self.open_chat()
        if not voice:
            self.chat.set_question("(फोटो भेजी गई)")
        self.chat.set_note("जानकारी ढूँढ रहा हूँ... रुकिए")
        threading.Thread(
            target=self.worker, args=(path,), daemon=True
        ).start()

    def worker(self, path):
        try:
            result = ask_gemini(path)
        except Exception as e:
            result = "इंटरनेट या कोई गड़बड़ी हुई:\n" + str(e)[:200]
        Clock.schedule_once(lambda dt, r=result: self.finished(r))

    def finished(self, result):
        self.dots.mode = "off"
        self.status.text = "बोलने के लिए माइक दबाएँ"
        q, a = split_answer(result)
        if self.chat is None:
            self.open_chat()
        self.chat.set_note("")
        if q:
            self.chat.set_question(q)
        self.chat.set_answer(a)
        speak(a)

    def show_text(self, msg):
        box = BoxLayout(orientation="vertical", spacing=dp(8))
        sv = ScrollView()
        lbl = Label(
            text=msg,
            font_name=FONT,
            font_size=dp(16),
            size_hint_y=None,
            halign="left",
            valign="top",
            text_size=(Window.width * 0.78, None),
        )
        lbl.bind(texture_size=lambda i, v: setattr(i, "height", v[1]))
        sv.add_widget(lbl)
        box.add_widget(sv)
        close_btn = Button(
            text="बंद करें",
            font_name=FONT,
            size_hint_y=None,
            height=dp(44),
        )
        box.add_widget(close_btn)
        pop = Popup(
            title="",
            separator_height=0,
            content=box,
            size_hint=(0.92, 0.75),
        )
        close_btn.bind(on_release=lambda *a: pop.dismiss())
        pop.open()


class KisanApp(App):
    def build(self):
        Window.softinput_mode = "below_target"
        sm = ScreenManager(transition=FadeTransition(duration=0.6))
        sm.add_widget(SplashScreen(name="splash"))
        sm.add_widget(HomeScreen(name="home"))
        return sm

    def on_pause(self):
        return True

    def on_resume(self):
        try:
            self.root.get_screen("home").after_camera()
        except Exception:
            pass
        try:
            on_app_resume()
        except Exception:
            pass


KisanApp().run()