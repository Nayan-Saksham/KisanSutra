import time
import base64
import threading
import requests
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.image import Image
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import escape_markup
from helpers import (FONT, GREEN, MODEL, read_key, list_photos,
                     make_texture, launch_camera_app, speak, stop_speech)
from widget import PhotoRow
from settings import fs

#Window.softinput_mode = "below_target"

BLUE = "#42a5f5"
ACTIVE = None

CHAT_PROMPT = (
    "आप एक अनुभवी भारतीय कृषि विशेषज्ञ हैं। नीचे किसान की समस्या है। "
    "अगर फोटो भी है तो उसे देखकर जवाब दें। सरल हिंदी में, छोटे वाक्यों में "
    "बताइए: क्या समस्या है, उपाय (पहले देसी, फिर दवा का नाम), और एक सावधानी। "
    "150 शब्दों से कम में लिखिए। अगर जानकारी कम है तो एक छोटा सवाल पूछिए।"
)


def on_app_resume():
    if ACTIVE is not None:
        ACTIVE.after_camera()


def chat_ask(text, img):
    key = read_key()
    if not key:
        return "key.txt नहीं मिली।"
    parts = []
    if img:
        low = img.lower()
        mime = "image/png" if low.endswith(".png") else "image/jpeg"
        with open(img, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        parts.append({"inline_data": {"mime_type": mime, "data": data}})
    q = text or "इस फोटो में क्या समस्या है?"
    parts.append({"text": CHAT_PROMPT + "\n\nकिसान का सवाल: " + q})
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           + MODEL + ":generateContent")
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    body = {"contents": [{"parts": parts}]}
    r = None
    for _t in range(2):
        try:
            r = requests.post(url, headers=headers, json=body, timeout=40)
        except Exception:
            r = None
            break
        if r.status_code not in (429, 500, 503):
            break
        time.sleep(2)
    if r is None or r.status_code in (429, 500, 503):
        from helpers import openai_backup, claude_backup
        b = claude_backup(q, img) or openai_backup(q, img)
        if b:
            return b
        return "अभी सर्वर पर बहुत भीड़ है।\nथोड़ी देर बाद दोबारा कोशिश करें।"
    if r.status_code != 200:
        return "गड़बड़ी हुई (कोड %s)\n%s" % (r.status_code, r.text[:200])
    try:
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return "जवाब नहीं मिला। दोबारा कोशिश करें।"


class ChatBox:
    def __init__(self, on_close=None):
        global ACTIVE
        ACTIVE = self
        self.on_close = on_close
        self.photo = None
        self.busy = False
        self.cam_time = 0

        root = BoxLayout(orientation="vertical", spacing=dp(6))

        top = BoxLayout(size_hint_y=None, height=dp(44))
        top.add_widget(Label(text="किसान साथी", font_name=FONT,
                             font_size=dp(18)))
        close = Button(text="बंद करें", font_name=FONT,
                       size_hint_x=None, width=dp(100))
        close.bind(on_release=lambda *a: self.close())
        top.add_widget(close)
        root.add_widget(top)

        self.sv = ScrollView()
        self.grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(8),
                               padding=dp(6))
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.sv.add_widget(self.grid)
        root.add_widget(self.sv)

        self.preview = BoxLayout(size_hint_y=None, height=0, opacity=0,
                                 spacing=dp(8))
        self.thumb = Image(size_hint_x=None, width=dp(56))
        self.preview.add_widget(self.thumb)
        self.preview.add_widget(Label(text="फोटो जुड़ गई", font_name=FONT,
                                      font_size=dp(14)))
        rm = Button(text="हटाएँ", font_name=FONT,
                    size_hint_x=None, width=dp(80))
        rm.bind(on_release=lambda *a: self.clear_photo())
        self.preview.add_widget(rm)
        root.add_widget(self.preview)

        self.ti = TextInput(hint_text="अपनी समस्या यहाँ लिखें...",
                            font_name=FONT, font_size=dp(16),
                            multiline=True, size_hint_y=None,
                            height=dp(80))
        root.add_widget(self.ti)

        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        b1 = Button(text="कैमरा", font_name=FONT)
        b2 = Button(text="गैलरी", font_name=FONT)
        self.send_btn = Button(text="भेजें", font_name=FONT,
                               background_normal="",
                               background_color=GREEN)
        b1.bind(on_release=lambda *a: self.open_camera())
        b2.bind(on_release=lambda *a: self.pick_gallery())
        self.send_btn.bind(on_release=lambda *a: self.send())
        row.add_widget(b1)
        row.add_widget(b2)
        row.add_widget(self.send_btn)
        root.add_widget(row)

        self.pop = Popup(title="", separator_height=0, content=root,
                         size_hint=(.97, .95), auto_dismiss=False)
        self.add_msg("अपनी समस्या लिखिए, और चाहें तो फोटो भी जोड़िए।",
                     "#aaaaaa")
        self.pop.open()

    # ---------- messages ----------
    def add_msg(self, text, color=None):
        t = escape_markup(text)
        if color:
            t = "[color=%s]%s[/color]" % (color, t)
        lbl = Label(text=t, markup=True, font_name=FONT,
                    font_size=dp(fs(16)), size_hint_y=None, halign="left",
                    valign="top",
                    text_size=(Window.width * 0.84, None))
        lbl.bind(texture_size=lambda i, v: setattr(i, "height",
                                                   v[1] + dp(8)))
        self.grid.add_widget(lbl)
        Clock.schedule_once(lambda dt: setattr(self.sv, "scroll_y", 0), 0.2)
        return lbl

    # ---------- photo ----------
    def set_photo(self, path):
        self.photo = path
        tex = make_texture(path)
        if tex:
            self.thumb.texture = tex
        self.preview.height = dp(60)
        self.preview.opacity = 1

    def clear_photo(self):
        self.photo = None
        self.preview.height = 0
        self.preview.opacity = 0

    def open_camera(self):
        try:
            self.cam_time = time.time()
            launch_camera_app()
        except Exception:
            self.cam_time = 0
            self.add_msg("कैमरा नहीं खुल पाया। 'गैलरी' से फोटो चुनें।",
                         "#ff8a80")

    def after_camera(self):
        if self.cam_time:
            Clock.schedule_once(self.pick_latest, 1.5)

    def pick_latest(self, dt):
        for mt, p in list_photos(5):
            if mt >= self.cam_time - 5:
                self.cam_time = 0
                self.set_photo(p)
                return
        self.cam_time = 0
        self.add_msg("नई फोटो नहीं मिली। 'गैलरी' से चुनें।", "#ff8a80")

    def pick_gallery(self):
        photos = list_photos()
        if not photos:
            self.add_msg("कोई फोटो नहीं मिली।", "#ff8a80")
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
        cl = Button(text="बंद करें", font_name=FONT,
                    size_hint_y=None, height=dp(46))
        box.add_widget(cl)
        gp = Popup(title="", separator_height=0, content=box,
                   size_hint=(.95, .92))
        cl.bind(on_release=lambda *a: gp.dismiss())

        def chosen(row):
            gp.dismiss()
            self.set_photo(row.path)

        for i, (mt, p) in enumerate(photos):
            row = PhotoRow(p, mt)
            row.bind(on_release=chosen)
            grid.add_widget(row)
            Clock.schedule_once(lambda dt, r=row: r.load(), 0.06 * i)
        gp.open()

    # ---------- send ----------
    def send(self):
        if self.busy:
            return
        text = self.ti.text.strip()
        if not text and not self.photo:
            self.add_msg("पहले कुछ लिखें या फोटो जोड़ें।", "#ff8a80")
            return
        shown = "आप: " + (text if text else "(सिर्फ फोटो)")
        if self.photo:
            shown += "\n[फोटो जुड़ी है]"
        self.add_msg(shown, "#ffffff")
        wait = self.add_msg("जानकारी ढूँढ रहा हूँ... रुकिए", "#aaaaaa")
        img = self.photo
        self.ti.text = ""
        self.clear_photo()
        self.busy = True
        self.send_btn.disabled = True
        threading.Thread(target=self.worker, args=(text, img, wait),
                         daemon=True).start()

    def worker(self, text, img, wait):
        try:
            ans = chat_ask(text, img)
        except Exception as e:
            ans = "इंटरनेट या कोई गड़बड़ी हुई:\n" + str(e)[:200]
        Clock.schedule_once(lambda dt: self.done(wait, ans))

    def done(self, wait, ans):
        wait.text = ("[color=%s]%s[/color]" % (BLUE, escape_markup(ans)))
        self.busy = False
        self.send_btn.disabled = False
        Clock.schedule_once(lambda dt: setattr(self.sv, "scroll_y", 0), 0.2)
        speak(ans)

    def close(self):
        global ACTIVE
        ACTIVE = None
        stop_speech()
        try:
            self.pop.dismiss()
        except Exception:
            pass
        if self.on_close:
            self.on_close()