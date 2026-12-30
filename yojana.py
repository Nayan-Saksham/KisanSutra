from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import escape_markup
from helpers import FONT, GREEN
from settings import fs

# Yojana badalni ho to sirf is list ko badlein
YOJANAS = [
    {
        "naam": "भारत-विस्तार योजना (2026)",
        "chhota": "अपनी भाषा में AI खेती सलाह",
        "vivaran": (
            "यह केंद्र सरकार की डिजिटल और AI आधारित कृषि योजना है। "
            "पूरा नाम: Virtually Integrated System to Access "
            "Agricultural Resources। यह एग्रीस्टैक और ICAR के डेटा को "
            "जोड़कर किसानों को उनकी भाषा में सलाह देती है।\n\n"
            "मुख्य लाभ:\n"
            "1. अपनी भाषा में सलाह: खेती, बीज, खाद और मौसम की "
            "सटीक जानकारी।\n"
            "2. पैदावार में वृद्धि: सही समय पर सलाह से उत्पादकता बढ़ती है।\n"
            "3. जोखिम कम: मौसम और कीटों की पहले से चेतावनी।\n"
            "4. बेहतर फैसले: कौन सी फसल कब बोनी और कब बेचनी है, "
            "इसके सुझाव।"
        ),
        "link": "https://vistaar.da.gov.in/",
    },
    {
        "naam": "मुख्यमंत्री कृषक अभिनव योजना (म.प्र.)",
        "chhota": "सिर्फ ₹5 में स्थायी कृषि पंप कनेक्शन",
        "vivaran": (
            "मध्य प्रदेश सरकार की 'किसान कल्याण वर्ष 2026' के तहत "
            "शुरू की गई योजना। बिजली लाइन के पास के खेतों वाले किसानों "
            "को बहुत कम शुल्क पर स्थायी कृषि पंप कनेक्शन मिलता है।\n\n"
            "मुख्य लाभ:\n"
            "1. मात्र ₹5 में स्थायी कनेक्शन।\n"
            "2. लाइन के पास खेत हो तो सीधा कनेक्शन, बिना झंझट।\n"
            "3. डीजल पंप की जगह बिजली से सिंचाई का खर्च कम।\n"
            "4. हर सीजन में अस्थायी कनेक्शन और भारी बिल से राहत।"
        ),
        "link": None,
    },
    {
        "naam": "ई-विकास पोर्टल और खाद ई-टोकन (म.प्र.)",
        "chhota": "घर बैठे खाद की बुकिंग",
        "vivaran": (
            "मध्य प्रदेश सरकार ने खाद वितरण को पारदर्शी बनाने के लिए "
            "ई-विकास पोर्टल और मोबाइल ऐप शुरू किया है। किसान घर बैठे "
            "खाद बुक करके अपनी पसंद के केंद्र से ले सकते हैं।\n\n"
            "मुख्य लाभ:\n"
            "1. घर बैठे ऐप या पोर्टल से खाद की बुकिंग।\n"
            "2. बुकिंग के बाद ई-टोकन, 3 दिन में खाद मिलने की व्यवस्था।\n"
            "3. खाद केंद्रों पर लंबी लाइन और धक्का-मुक्की से मुक्ति।\n"
            "4. डिजिटल टोकन से कालाबाज़ारी और ज्यादा दाम पर रोक।"
        ),
        "link": "https://evikas.mpkrishi.mp.gov.in/",
    },
]


def open_link(url):
    try:
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        act.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
        return
    except Exception:
        pass
    try:
        import webbrowser
        webbrowser.open(url)
    except Exception:
        pass


class RupeeButton(ButtonBehavior, Label):
    """Mic jaisa gol ₹ button, lehron ke saath."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.text = "₹"
        self.font_name = FONT
        self.font_size = dp(30)
        self.color = (1, 1, 1, 1)
        self.phase = 0.0
        self.bind(pos=self.redraw, size=self.redraw)
        Clock.schedule_interval(self.tick, 1 / 30)

    def tick(self, dt):
        self.phase = (self.phase + dt * 0.25) % 1
        self.redraw()

    def redraw(self, *a):
        self.canvas.before.clear()
        cx, cy = self.center
        b = min(self.size) / 2
        with self.canvas.before:
            for i in range(3):
                p = (self.phase + i / 3) % 1
                r = b + p * b * 0.8
                Color(GREEN[0], GREEN[1], GREEN[2], (1 - p) * 0.25)
                Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
            Color(*GREEN)
            Ellipse(pos=(cx - b, cy - b), size=(2 * b, 2 * b))


class YojanaRow(ButtonBehavior, BoxLayout):
    def __init__(self, item, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None,
                         height=dp(84), spacing=dp(12), padding=dp(6),
                         **kw)
        self.item = item
        icon = Label(text="₹", font_name=FONT, font_size=dp(26),
                     size_hint_x=None, width=dp(52),
                     color=(1, 1, 1, 1))
        with icon.canvas.before:
            Color(*GREEN)
            self.circle = Ellipse(pos=icon.pos, size=icon.size)
        icon.bind(pos=self.move_circle, size=self.move_circle)
        self.add_widget(icon)
        t = "[b]" + escape_markup(item["naam"]) + "[/b]\n"
        t += escape_markup(item["chhota"])
        lbl = Label(text=t, markup=True, font_name=FONT,
                    font_size=dp(15), halign="left", valign="middle")
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.add_widget(lbl)

    def move_circle(self, w, *a):
        s = min(w.width, w.height)
        self.circle.size = (s, s)
        self.circle.pos = (w.x, w.center_y - s / 2)


def show_detail(item):
    sv = ScrollView()
    lbl = Label(text=item["vivaran"], font_name=FONT, font_size=dp(fs(16)),
                size_hint_y=None, halign="left", valign="top",
                text_size=(Window.width * 0.78, None))
    lbl.bind(texture_size=lambda i, v: setattr(i, "height", v[1]))
    sv.add_widget(lbl)
    box = BoxLayout(orientation="vertical", spacing=dp(8))
    box.add_widget(Label(text=item["naam"], font_name=FONT,
                         font_size=dp(18), size_hint_y=None,
                         height=dp(44)))
    box.add_widget(sv)
    if item.get("link"):
        more = Button(text="ज्यादा जानकारी के लिए यहाँ दबाएँ",
                      font_name=FONT, size_hint_y=None, height=dp(46),
                      background_normal="", background_color=GREEN)
        more.bind(on_release=lambda *a: open_link(item["link"]))
        box.add_widget(more)
    back = Button(text="वापस", font_name=FONT,
                  size_hint_y=None, height=dp(46))
    box.add_widget(back)
    pop = Popup(title="", separator_height=0, content=box,
                size_hint=(.94, .85))
    back.bind(on_release=lambda *a: pop.dismiss())
    pop.open()


def open_yojana():
    grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(8))
    grid.bind(minimum_height=grid.setter("height"))
    sv = ScrollView()
    sv.add_widget(grid)
    box = BoxLayout(orientation="vertical", spacing=dp(8))
    box.add_widget(Label(text="सरकारी योजनाएँ", font_name=FONT,
                         font_size=dp(20), size_hint_y=None,
                         height=dp(44)))
    box.add_widget(sv)
    close = Button(text="बंद करें", font_name=FONT,
                   size_hint_y=None, height=dp(46))
    box.add_widget(close)
    pop = Popup(title="", separator_height=0, content=box,
                size_hint=(.94, .9))
    close.bind(on_release=lambda *a: pop.dismiss())
    for item in YOJANAS:
        row = YojanaRow(item)
        row.bind(on_release=lambda r: show_detail(r.item))
        grid.add_widget(row)
    pop.open()