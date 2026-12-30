import os
import threading
import requests
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import escape_markup
from helpers import FONT, GREEN, BASE 

KEY_FILE = os.path.join(BASE, "mandi_key.txt")
# Agar bhaav aana band ho to sirf ye ID badalni pad sakti hai
RESOURCE = "9ef84268-d588-465a-a308-a864a43d0070"
URL = "https://api.data.gov.in/resource/" + RESOURCE

CROPS = [
    ("गेहूं", "Wheat"),
    ("सोयाबीन", "Soyabean"),
    ("चना", "Bengal Gram(Gram)(Whole)"),
    ("मक्का", "Maize"),
    ("धान", "Paddy(Dhan)(Common)"),
    ("सरसों", "Mustard"),
    ("प्याज", "Onion"),
    ("आलू", "Potato"),
    ("टमाटर", "Tomato"),
    ("लहसुन", "Garlic"),
    ("कपास", "Cotton"),
    ("अरहर", "Arhar (Tur/Red Gram)(Whole)"),
]


def read_mandi_key():
    try:
        with open(KEY_FILE, "r") as f:
            return f.read().strip() or None
    except Exception:
        return None


def fetch_prices(state, district, crop):
    key = read_mandi_key()
    if not key:
        return "mandi_key.txt नहीं मिली।\nउसे कोड वाले फोल्डर में रखें।"
    params = {"api-key": key, "format": "json", "limit": "60",
              "filters[state.keyword]": state,
              "filters[commodity]": crop}
    if district:
        params["filters[district]"] = district
    r = None
    for _t in range(2):
        try:
            r = requests.get(URL, params=params, timeout=30)
            break
        except Exception:
            r = None
    if r is None:
        return "इंटरनेट या सरकारी सर्वर नहीं मिला।\nथोड़ी देर बाद कोशिश करें।"
    if r.status_code in (401, 403):
        return "API key सही नहीं है (कोड %s)।" % r.status_code
    if r.status_code != 200:
        return "भाव नहीं मिल पाया (कोड %s)।" % r.status_code
    try:
        recs = r.json().get("records", [])
    except Exception:
        return "जवाब समझ नहीं आया। दोबारा कोशिश करें।"
    if not recs:
        return ("इस फसल का भाव नहीं मिला।\n"
                "राज्य या जिले का अंग्रेज़ी नाम जाँचें, "
                "या कोई दूसरी फसल चुनें।")

    def dkey(x):
        d = x.get("arrival_date", "")
        try:
            dd, mm, yy = d.split("/")
            return yy + mm + dd
        except Exception:
            return ""
    recs.sort(key=dkey, reverse=True)
    out = []
    for x in recs[:20]:
        line = "[b]%s[/b] (%s)\n" % (
            escape_markup(str(x.get("market", ""))),
            escape_markup(str(x.get("district", ""))))
        line += "औसत भाव: [color=#42a5f5]₹%s[/color] प्रति क्विंटल\n" % (
            escape_markup(str(x.get("modal_price", "-"))))
        line += "कम: ₹%s  ज़्यादा: ₹%s\nतारीख: %s" % (
            escape_markup(str(x.get("min_price", "-"))),
            escape_markup(str(x.get("max_price", "-"))),
            escape_markup(str(x.get("arrival_date", "-"))))
        out.append(line)
    return "\n\n".join(out)


class TarajuButton(ButtonBehavior, Label):
    """Gol hara button, andar taraju. Koi lehar nahi."""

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
            Line(points=[cx, cy - 6 * u, cx, cy + 5 * u], width=1.6)
            Line(points=[cx - 3 * u, cy - 6 * u, cx + 3 * u, cy - 6 * u],
                 width=1.8)
            Line(points=[cx - 6.5 * u, cy + 5 * u,
                         cx + 6.5 * u, cy + 5 * u], width=1.8)
            Line(points=[cx - 6.5 * u, cy + 5 * u, cx - 8 * u, cy - 0.5 * u,
                         cx - 5 * u, cy - 0.5 * u, cx - 6.5 * u, cy + 5 * u],
                 width=1.3)
            Line(points=[cx + 6.5 * u, cy + 5 * u, cx + 5 * u, cy - 0.5 * u,
                         cx + 8 * u, cy - 0.5 * u, cx + 6.5 * u, cy + 5 * u],
                 width=1.3)
            Line(points=[cx - 8.5 * u, cy - 0.5 * u,
                         cx - 4.5 * u, cy - 0.5 * u], width=1.8)
            Line(points=[cx + 4.5 * u, cy - 0.5 * u,
                         cx + 8.5 * u, cy - 0.5 * u], width=1.8)

def open_mandi():
    state_in = TextInput(text="Madhya Pradesh", multiline=False,
                         font_size=dp(15), size_hint_y=None,
                         height=dp(40), hint_text="State (English)")
    dist_in = TextInput(text="", multiline=False, font_size=dp(15),
                        size_hint_y=None, height=dp(40),
                        hint_text="District (English, खाली छोड़ सकते हैं)")
    result = Label(text="ऊपर से फसल चुनिए।", markup=True,
                   font_name=FONT, font_size=dp(15), size_hint_y=None,
                   halign="left", valign="top",
                   text_size=(Window.width * 0.8, None))
    result.bind(texture_size=lambda i, v: setattr(i, "height", v[1]))
    sv = ScrollView()
    sv.add_widget(result)

    def show(msg):
        result.text = msg
        sv.scroll_y = 1

    def pick(crop):
        show("भाव ढूँढ रहा हूँ... रुकिए")
        st = state_in.text.strip() or "Madhya Pradesh"
        di = dist_in.text.strip()

        def work():
            try:
                m = fetch_prices(st, di, crop)
            except Exception as e:
                m = "कुछ गड़बड़ी हुई:\n" + str(e)[:150]
            Clock.schedule_once(lambda dt: show(m))
        threading.Thread(target=work, daemon=True).start()

    grid = GridLayout(cols=3, size_hint_y=None, spacing=dp(6),
                      height=dp(4 * 44 + 3 * 6))
    for hi, en in CROPS:
        b = Button(text=hi, font_name=FONT, background_normal="",
                   background_color=GREEN, color=(1, 1, 1, 1))
        b.bind(on_release=lambda w, c=en: pick(c))
        grid.add_widget(b)

    box = BoxLayout(orientation="vertical", spacing=dp(6))
    box.add_widget(Label(text="मंडी भाव", font_name=FONT,
                         font_size=dp(20), size_hint_y=None,
                         height=dp(40)))
    box.add_widget(state_in)
    box.add_widget(dist_in)
    box.add_widget(grid)
    box.add_widget(sv)
    close = Button(text="बंद करें", font_name=FONT,
                   size_hint_y=None, height=dp(46))
    box.add_widget(close)
    pop = Popup(title="", separator_height=0, content=box,
                size_hint=(.95, .95))
    close.bind(on_release=lambda *a: pop.dismiss())
    pop.open()