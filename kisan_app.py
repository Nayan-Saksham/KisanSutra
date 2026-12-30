import os
import io
import math
import time
import base64
import threading
import requests
from kivy.app import App
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle, Line
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp

BASE = os.path.dirname(os.path.abspath(__file__))
KEY_PATH = os.path.join(BASE, "key.txt")

FONT = "Roboto"
for _p in [
    os.path.join(BASE, "NotoSansDevanagari-Regular.ttf"),
    "/storage/emulated/0/Download/NotoSansDevanagari-Regular.ttf",
    "/storage/emulated/0/Downloads/NotoSansDevanagari-Regular.ttf",
    "/system/fonts/NotoSansDevanagari-Regular.ttf",
    "/system/fonts/NotoSansDevanagariUI-Regular.ttf",
]:
    if os.path.exists(_p):
        FONT = _p
        break

GREEN = (0.07, 0.42, 0.20, 1)
MODEL = "gemini-2.5-flash"
SPLASH_SECONDS = 6
MAX_RECORD_SECONDS = 30

PROMPT = (
    "आप एक अनुभवी भारतीय कृषि विशेषज्ञ हैं। किसान ने यह फोटो भेजी है। "
    "सरल हिंदी में, छोटे वाक्यों में बताइए:\n"
    "1. फोटो में क्या है (फसल / मिट्टी / कीट)\n"
    "2. क्या समस्या दिख रही है\n"
    "3. उपाय (पहले देसी, फिर दवा का नाम)\n"
    "4. सावधानी\n"
    "150 शब्दों से कम में लिखिए। अगर फोटो साफ़ नहीं है तो "
    "किसान को दोबारा साफ़ फोटो खींचने को कहिए।"
)

AUDIO_PROMPT = (
    "आप एक अनुभवी भारतीय कृषि विशेषज्ञ हैं। इस ऑडियो में एक किसान ने "
    "खेती से जुड़ा सवाल पूछा है। पहली पंक्ति में लिखिए 'आपका सवाल: ' और "
    "उसके बाद सवाल एक छोटे वाक्य में। फिर सरल हिंदी में, छोटे वाक्यों में "
    "जवाब दीजिए: पहले देसी उपाय, फिर ज़रूरत हो तो दवा का नाम, और एक सावधानी। "
    "120 शब्दों से कम में लिखिए। अगर आवाज़ साफ़ नहीं है या सवाल खेती "
    "का नहीं है, तो किसान से दोबारा पूछने को कहिए।"
)

PHOTO_FOLDERS = [
    "/storage/emulated/0/DCIM/Camera",
    "/storage/emulated/0/Pictures",
    "/storage/emulated/0/Pictures/Screenshots",
    "/storage/emulated/0/Download",
    "/storage/emulated/0/DCIM",
]


def find_background():
    wanted = ("background.png", "1000048090.png")
    roots = [BASE,
             "/storage/emulated/0/Download",
             "/storage/emulated/0/Pictures",
             "/storage/emulated/0/DCIM"]
    for root in roots:
        try:
            if not os.path.isdir(root):
                continue
            start = root.rstrip("/").count("/")
            for d, dirs, files in os.walk(root):
                if d.count("/") - start >= 3:
                    dirs[:] = []
                for w in wanted:
                    if w in files:
                        return os.path.join(d, w)
        except Exception:
            pass
    return None


def list_photos(limit=30):
    found = {}
    for folder in PHOTO_FOLDERS:
        try:
            if not os.path.isdir(folder):
                continue
            for name in os.listdir(folder):
                if name.lower().endswith((".jpg", ".jpeg", ".png")):
                    p = os.path.join(folder, name)
                    if os.path.isfile(p):
                        found[p] = os.path.getmtime(p)
        except Exception:
            pass
    items = sorted([(m, p) for p, m in found.items()], reverse=True)
    return items[:limit]


def make_texture(path):
    try:
        from PIL import Image as PILImage
        im = PILImage.open(path)
        try:
            im.draft("RGB", (320, 320))
        except Exception:
            pass
        try:
            from PIL import ImageOps
            im = ImageOps.exif_transpose(im)
        except Exception:
            pass
        im = im.convert("RGB")
        im.thumbnail((160, 160))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80)
        buf.seek(0)
        return CoreImage(io.BytesIO(buf.read()), ext="jpg").texture
    except Exception:
        return None


def launch_camera_app():
    from jnius import autoclass
    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    Intent = autoclass("android.content.Intent")
    intent = Intent("android.media.action.STILL_IMAGE_CAMERA")
    PythonActivity.mActivity.startActivity(intent)


def read_key():
    if not os.path.exists(KEY_PATH):
        return None
    with open(KEY_PATH, "r") as f:
        k = f.read().strip()
    return k or None


def ask_gemini(path):
    key = read_key()
    if not key:
        return "key.txt नहीं मिली। उसे कोड वाले फोल्डर में रखें।"
    low = path.lower()
    if low.endswith(".aac"):
        mime = "audio/aac"
        prompt = AUDIO_PROMPT
    else:
        mime = "image/png" if low.endswith(".png") else "image/jpeg"
        prompt = PROMPT
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           + MODEL + ":generateContent")
    body = {"contents": [{"parts": [
        {"inline_data": {"mime_type": mime, "data": data}},
        {"text": prompt}]}]}
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    r = requests.post(url, headers=headers, json=body, timeout=60)
    if r.status_code != 200:
        return "गड़बड़ी हुई (कोड %s)\n%s" % (r.status_code, r.text[:300])
    try:
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return "जवाब नहीं मिला। दोबारा कोशिश करें।"


class Recorder:
    """Phone ke mic se awaaz record karta hai."""
    PERM = "android.permission.RECORD_AUDIO"

    def __init__(self):
        self.rec = None
        self.path = None

    def _activity(self):
        from jnius import autoclass
        return autoclass("org.kivy.android.PythonActivity").mActivity

    def has_permission(self):
        try:
            return self._activity().checkSelfPermission(self.PERM) == 0
        except Exception:
            return False

    def ask_permission(self):
        try:
            self._activity().requestPermissions([self.PERM], 1)
        except Exception:
            pass

    def start(self):
        from jnius import autoclass
        MR = autoclass("android.media.MediaRecorder")
        Src = autoclass("android.media.MediaRecorder$AudioSource")
        Fmt = autoclass("android.media.MediaRecorder$OutputFormat")
        Enc = autoclass("android.media.MediaRecorder$AudioEncoder")
        cache = self._activity().getCacheDir().getAbsolutePath()
        self.path = os.path.join(cache, "question.aac")
        if os.path.exists(self.path):
            os.remove(self.path)
        r = MR()
        r.setAudioSource(Src.MIC)
        r.setOutputFormat(Fmt.AAC_ADTS)
        r.setAudioEncoder(Enc.AAC)
        r.setAudioSamplingRate(16000)
        r.setAudioEncodingBitRate(48000)
        r.setOutputFile(self.path)
        r.prepare()
        r.start()
        self.rec = r
        try:
            r.getMaxAmplitude()
        except Exception:
            pass

    def level(self):
        """0 se 1 ke beech awaaz ki taakat."""
        if not self.rec:
            return 0.0
        try:
            amp = self.rec.getMaxAmplitude()
        except Exception:
            return 0.0
        return min(1.0, amp / 9000.0) ** 0.7

    def stop(self):
        r = self.rec
        self.rec = None
        if r is None:
            return None
        ok = True
        try:
            r.stop()
        except Exception:
            ok = False
        try:
            r.release()
        except Exception:
            pass
        return self.path if ok else None


class DotsWidget(Widget):
    """Beech ke 8 dots jo awaaz ke hisaab se bade-chhote hote hain."""
    N = 8

    def __init__(self, **kw):
        super().__init__(**kw)
        self.mode = "off"          # off / listen / think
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
            Ellipse(pos=(x + w / 2 - r, y + h * 0.43 - r), size=(2 * r, 2 * r))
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
        root.bind(pos=lambda *a: setattr(self.bg, "pos", root.pos),
                  size=lambda *a: setattr(self.bg, "size", root.size))

        root.add_widget(Label(text="किसान साथी", font_name=FONT,
                              font_size=dp(26), color=GREEN,
                              pos_hint={"center_x": .5, "top": .97},
                              size_hint=(1, .08)))

        # 8 dots: screen ke beech mein
        self.dots = DotsWidget(size_hint=(None, None),
                               size=(dp(220), dp(40)),
                               pos_hint={"center_x": .5, "center_y": .66})
        root.add_widget(self.dots)

        self.mic = MicWidget(on_toggle=self.mic_toggled,
                             size_hint=(None, None),
                             size=(dp(150), dp(150)),
                             pos_hint={"center_x": .78, "center_y": .50})
        root.add_widget(self.mic)

        root.add_widget(CameraIcon(on_press=self.open_camera,
                                   size_hint=(None, None),
                                   size=(dp(50), dp(41)),
                                   pos_hint={"center_x": .78,
                                             "center_y": .385}))
        root.add_widget(Label(text="फोटो खींचें", font_name=FONT,
                              font_size=dp(13), color=GREEN,
                              size_hint=(None, None), size=(dp(110), dp(24)),
                              pos_hint={"center_x": .78, "center_y": .345}))

        root.add_widget(Button(text="गैलरी", font_name=FONT,
                               font_size=dp(15), background_normal="",
                               background_color=GREEN, color=(1, 1, 1, 1),
                               size_hint=(None, None),
                               size=(dp(110), dp(42)),
                               pos_hint={"center_x": .78, "center_y": .29},
                               on_release=lambda *a: self.open_gallery()))

        self.status = Label(text="बोलने के लिए माइक दबाएँ", font_name=FONT,
                            font_size=dp(17), color=GREEN,
                            pos_hint={"center_x": .5, "center_y": .08},
                            size_hint=(1, .06))
        root.add_widget(self.status)
        self.add_widget(root)

    # ---------- Mic: bolkar sawal puchna ----------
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
        self.status.text = "सुन रहा हूँ... बोलिए। पूरा होने पर माइक दबाएँ"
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
        if (not path or not os.path.exists(path)
                or os.path.getsize(path) < 2000):
            self.status.text = "बोलने के लिए माइक दबाएँ"
            self.show_text("आवाज़ साफ़ नहीं आई।\n"
                           "माइक दबाकर दोबारा बोलिए।")
            return
        self.process_photo(path)

    # ---------- Camera (phone ka asli camera app) ----------
    def open_camera(self):
        try:
            self.cam_time = time.time()
            launch_camera_app()
            self.status.text = "फोटो खींचकर ऐप में वापस आएँ"
        except Exception:
            self.cam_time = 0
            self.show_text("कैमरा नहीं खुल पाया।\n"
                           "फोन का कैमरा खोलकर फोटो खींचें, फिर "
                           "'गैलरी' दबाकर सबसे ऊपर की फोटो चुनें।")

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
        self.show_text("नई फोटो नहीं मिली।\n"
                       "'गैलरी' दबाकर फोटो चुनें।")

    # ---------- Gallery ----------
    def open_gallery(self):
        photos = list_photos()
        if not photos:
            self.show_text("कोई फोटो नहीं मिली।\n"
                           "Pydroid को Storage/Photos की अनुमति दें।")
            return
        grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        grid.bind(minimum_height=grid.setter("height"))
        sv = ScrollView()
        sv.add_widget(grid)

        box = BoxLayout(orientation="vertical", spacing=dp(6))
        box.add_widget(Label(text="फोटो चुनें", font_name=FONT,
                             font_size=dp(18), size_hint_y=None,
                             height=dp(40)))
        box.add_widget(sv)
        close = Button(text="बंद करें", font_name=FONT,
                       size_hint_y=None, height=dp(46))
        box.add_widget(close)
        pop = Popup(title="", separator_height=0, content=box,
                    size_hint=(.95, .92))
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

    # ---------- Gemini (photo ya awaaz) ----------
    def process_photo(self, path):
        self.status.text = "जानकारी ढूँढ रहा हूँ... रुकिए"
        self.dots.mode = "think"
        threading.Thread(target=self.worker, args=(path,),
                         daemon=True).start()

    def worker(self, path):
        try:
            result = ask_gemini(path)
        except Exception as e:
            result = "इंटरनेट या कोई गड़बड़ी हुई:\n" + str(e)[:200]
        Clock.schedule_once(lambda dt: self.finished(result))

    def finished(self, result):
        self.dots.mode = "off"
        self.status.text = "बोलने के लिए माइक दबाएँ"
        self.show_text(result)

    def show_text(self, msg):
        sv = ScrollView()
        lbl = Label(text=msg, font_name=FONT, font_size=dp(16),
                    size_hint_y=None, halign="left", valign="top",
                    text_size=(Window.width * 0.78, None))
        lbl.bind(texture_size=lambda i, v: setattr(i, "height", v[1]))
        sv.add_widget(lbl)
        Popup(title="", separator_height=0, content=sv,
              size_hint=(.92, .75)).open()


class KisanApp(App):
    def build(self):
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


KisanApp().run()