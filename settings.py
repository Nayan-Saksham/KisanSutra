import os
import json
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Ellipse, Line
from kivy.metrics import dp
from helpers import FONT, GREEN, BASE

FILE = os.path.join(BASE, "settings.json")
DEFAULT = {"mode": "light", "size": "normal"}
SCALE = {"small": 0.9, "normal": 1.0, "big": 1.25}

# Number badalna ho to sirf is list ko badlein
HELPLINES = [
    ("किसान कॉल सेंटर", "1800-180-1551"),
    ("पीएम-किसान हेल्पलाइन", "155261"),
    ("फसल बीमा (PMFBY)", "14447"),
    ("आपातकालीन सेवा", "112"),
    ("एम्बुलेंस", "108"),
]

_state = None


def load():
    global _state
    if _state is None:
        _state = dict(DEFAULT)
        try:
            with open(FILE, "r") as f:
                d = json.load(f)
            for k in DEFAULT:
                if k in d:
                    _state[k] = d[k]
        except Exception:
            pass
    return _state


def get(key):
    return load()[key]


def put(key, val):
    load()[key] = val
    try:
        with open(FILE, "w") as f:
            json.dump(_state, f)
    except Exception:
        pass


def fs(base):
    return base * SCALE.get(get("size"), 1.0)


def theme():
    if get("mode") == "dark":
        return (0.06, 0.10, 0.07, 0.92), (0.85, 1, 0.88, 1)
    return (0, 0, 0, 0), GREEN


def dial(number):
    num = "".join(ch for ch in number if ch.isdigit())
    try:
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        act.startActivity(Intent(Intent.ACTION_DIAL,
                                 Uri.parse("tel:" + num)))
        return True
    except Exception:
        return False


class SettingsButton(ButtonBehavior, Label):
    """Chhota gol hara button, andar gear. Koi lehar nahi."""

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
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0),
                           (0.7, 0.7), (-0.7, 0.7),
                           (0.7, -0.7), (-0.7, -0.7)]:
                Line(points=[cx + dx * 5.5 * u, cy + dy * 5.5 * u,
                             cx + dx * 7.5 * u, cy + dy * 7.5 * u],
                     width=2.2)
            Ellipse(pos=(cx - 5.5 * u, cy - 5.5 * u),
                    size=(11 * u, 11 * u))
            Color(*GREEN)
            Ellipse(pos=(cx - 2.5 * u, cy - 2.5 * u),
                    size=(5 * u, 5 * u))


def add_choice(grid, title, options, key, on_change):
    grid.add_widget(Label(text=title, font_name=FONT, font_size=dp(17),
                          size_hint_y=None, height=dp(36)))
    row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
    btns = {}

    def paint():
        for val, b in btns.items():
            if get(key) == val:
                b.background_color = GREEN
            else:
                b.background_color = (0.35, 0.35, 0.35, 1)

    def pick(val):
        put(key, val)
        paint()
        if on_change:
            on_change()

    for val, text in options:
        b = Button(text=text, font_name=FONT, background_normal="",
                   color=(1, 1, 1, 1))
        b.bind(on_release=lambda w, v=val: pick(v))
        btns[val] = b
        row.add_widget(b)
    paint()
    grid.add_widget(row)


def open_settings(on_change=None):
    grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(8),
                      padding=dp(6))
    grid.bind(minimum_height=grid.setter("height"))
    add_choice(grid, "रंग",
               [("light", "लाइट"), ("dark", "डार्क")],
               "mode", on_change)
    add_choice(grid, "अक्षर का आकार",
               [("small", "छोटा"), ("normal", "सामान्य"),
                ("big", "बड़ा")],
               "size", on_change)
    grid.add_widget(Label(text="हेल्पलाइन (सरकारी)", font_name=FONT,
                          font_size=dp(17), size_hint_y=None,
                          height=dp(44)))
    for name, number in HELPLINES:
        row = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(6))
        lbl = Label(text=name + "\n" + number, font_name=FONT,
                    font_size=dp(15), halign="left", valign="middle")
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        call = Button(text="कॉल करें", font_name=FONT,
                      size_hint_x=None, width=dp(110),
                      background_normal="", background_color=GREEN,
                      color=(1, 1, 1, 1))

        def go(w, n=number):
            if not dial(n):
                w.text = "डायल नहीं हुआ"
        call.bind(on_release=go)
        row.add_widget(lbl)
        row.add_widget(call)
        grid.add_widget(row)
    sv = ScrollView()
    sv.add_widget(grid)
    box = BoxLayout(orientation="vertical", spacing=dp(8))
    box.add_widget(Label(text="सेटिंग", font_name=FONT, font_size=dp(20),
                         size_hint_y=None, height=dp(44)))
    box.add_widget(sv)
    close = Button(text="बंद करें", font_name=FONT,
                   size_hint_y=None, height=dp(46))
    box.add_widget(close)
    pop = Popup(title="", separator_height=0, content=box,
                size_hint=(.94, .9))
    close.bind(on_release=lambda *a: pop.dismiss())
    pop.open()