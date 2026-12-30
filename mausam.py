import os
import threading
import requests
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import escape_markup
from helpers import FONT, GREEN, BASE 

CITY_FILE = os.path.join(BASE, "mausam_city.txt")

CODES = {
    0: "साफ़ आसमान", 1: "ज़्यादातर साफ़", 2: "कुछ बादल",
    3: "बादल छाए", 45: "कोहरा", 48: "कोहरा",
    51: "हल्की बूंदाबांदी", 53: "बूंदाबांदी", 55: "तेज़ बूंदाबांदी",
    61: "हल्की बारिश", 63: "बारिश", 65: "तेज़ बारिश",
    71: "हल्की बर्फ़", 73: "बर्फ़", 75: "तेज़ बर्फ़",
    80: "हल्की बौछार", 81: "बौछार", 82: "तेज़ बौछार",
    95: "आंधी-तूफ़ान", 96: "ओले के साथ तूफ़ान",
    99: "ओले के साथ तूफ़ान",
}


def load_city():
    try:
        with open(CITY_FILE, "r") as f:
            return f.read().strip() or "Indore"
    except Exception:
        return "Indore"


def save_city(c):
    try:
        with open(CITY_FILE, "w") as f:
            f.write(c)
    except Exception:
        pass


def fetch_weather(city):
    try:
        g = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en"},
            timeout=20)
        res = g.json().get("results")
    except Exception:
        return "इंटरनेट नहीं मिला।\nथोड़ी देर बाद कोशिश करें।"
    if not res:
        return "यह जगह नहीं मिली।\nशहर का अंग्रेज़ी नाम लिखें (जैसे Indore)।"
    p = res[0]
    try:
        w = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": p["latitude"], "longitude": p["longitude"],
                "current": "temperature_2m,relative_humidity_2m,"
                           "wind_speed_10m,weather_code",
                "daily": "temperature_2m_max,temperature_2m_min,"
                         "precipitation_probability_max",
                "timezone": "auto", "forecast_days": 3},
            timeout=20).json()
        cur = w["current"]
        d = w["daily"]
    except Exception:
        return "मौसम नहीं मिल पाया।\nदोबारा कोशिश करें।"
    name = p.get("name", city)
    area = p.get("admin1", "")
    t = "[b]%s, %s[/b]\n\n" % (escape_markup(name), escape_markup(area))
    t += "अभी: [color=#42a5f5]%s°C[/color], %s\n" % (
        cur["temperature_2m"], CODES.get(cur["weather_code"], ""))
    t += "नमी: %s%%   हवा: %s km/h\n\n" % (
        cur["relative_humidity_2m"], cur["wind_speed_10m"])
    days = ["आज", "कल", "परसों"]
    rain_max = 0
    for i in range(3):
        rp = d["precipitation_probability_max"][i] or 0
        rain_max = max(rain_max, rp)
        t += "%s: %s° से %s°C, बारिश की संभावना %s%%\n" % (
            days[i], d["temperature_2m_min"][i],
            d["temperature_2m_max"][i], rp)
    t += "\n[b]सलाह:[/b] "
    if rain_max >= 60:
        t += "बारिश की संभावना ज़्यादा है। कटाई, छिड़काव और खाद " \
             "आज-कल टालें।"
    elif rain_max >= 30:
        t += "बारिश हो सकती है। छिड़काव से पहले आसमान देख लें।"
    else:
        t += "मौसम साफ़ रहेगा। छिड़काव और कटाई के लिए ठीक समय है।"
    return t


class MausamButton(ButtonBehavior, Label):
    """Gol hara button, andar suraj. Koi lehar nahi."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.text = ""
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.canvas.before.clear()
        cx, cy = self.center
        b = min(self.size) / 2
        u = b / 10.0
        with self.canvas.before:
            Color(*GREEN)
            Ellipse(pos=(cx - b, cy - b), size=(2 * b, 2 * b))
            Color(1, 1, 1, 1)
            Ellipse(pos=(cx - 3 * u, cy - 3 * u), size=(6 * u, 6 * u))
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0),
                           (0.7, 0.7), (-0.7, 0.7),
                           (0.7, -0.7), (-0.7, -0.7)]:
                Line(points=[cx + dx * 5 * u, cy + dy * 5 * u,
                             cx + dx * 7 * u, cy + dy * 7 * u], width=1.6)


def open_mausam():
    city_in = TextInput(text=load_city(), multiline=False,
                        font_size=dp(16), size_hint_y=None,
                        height=dp(42), hint_text="Shehar (English)")
    result = Label(text="शहर का नाम लिखकर 'मौसम देखें' दबाएँ।",
                   markup=True, font_name=FONT, font_size=dp(16),
                   size_hint_y=None, halign="left", valign="top",
                   text_size=(Window.width * 0.8, None))
    result.bind(texture_size=lambda i, v: setattr(i, "height", v[1]))
    sv = ScrollView()
    sv.add_widget(result)

    def show(m):
        result.text = m
        sv.scroll_y = 1

    def go(*a):
        c = city_in.text.strip()
        if not c:
            show("पहले शहर का नाम लिखें।")
            return
        save_city(c)
        show("मौसम ढूँढ रहा हूँ... रुकिए")

        def work():
            try:
                m = fetch_weather(c)
            except Exception as e:
                m = "गड़बड़ी हुई:\n" + str(e)[:150]
            Clock.schedule_once(lambda dt: show(m))
        threading.Thread(target=work, daemon=True).start()

    btn = Button(text="मौसम देखें", font_name=FONT, size_hint_y=None,
                 height=dp(46), background_normal="",
                 background_color=GREEN, color=(1, 1, 1, 1))
    btn.bind(on_release=go)
    close = Button(text="बंद करें", font_name=FONT,
                   size_hint_y=None, height=dp(46))
    box = BoxLayout(orientation="vertical", spacing=dp(8))
    box.add_widget(Label(text="मौसम", font_name=FONT, font_size=dp(20),
                         size_hint_y=None, height=dp(40)))
    box.add_widget(city_in)
    box.add_widget(btn)
    box.add_widget(sv)
    box.add_widget(close)
    pop = Popup(title="", separator_height=0, content=box,
                size_hint=(.95, .92))
    close.bind(on_release=lambda *a: pop.dismiss())
    pop.open()
    go()