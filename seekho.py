from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line
from kivy.metrics import dp
from kivy.utils import escape_markup
from helpers import FONT, GREEN 
from settings import fs

NOTE = ("\n\nध्यान दें: यह सामान्य जानकारी है। अपने इलाके के लिए "
        "कृषि विज्ञान केंद्र (KVK) या कृषि अधिकारी से सलाह लें।")

# Naya topic jodna ho to sirf is list mein jodein
TOPICS = [
    {
        "naam": "ड्रिप सिंचाई (बूंद-बूंद)",
        "chhota": "कम पानी में ज़्यादा खेती",
        "vivaran": (
            "इसमें पाइप से पानी सीधे पौधे की जड़ के पास बूंद-बूंद "
            "पहुँचता है।\n\nफायदे:\n"
            "1. पानी की काफी बचत।\n"
            "2. खरपतवार कम उगते हैं।\n"
            "3. पानी के साथ खाद भी दी जा सकती है।\n\n"
            "सावधानी: फ़िल्टर साफ़ रखें और पाइप में छेद या रुकावट "
            "देखते रहें। सब्सिडी के बारे में ज़िले के कृषि विभाग से "
            "पूछें।" + NOTE),
    },
    {
        "naam": "मल्चिंग (मिट्टी को ढकना)",
        "chhota": "नमी बचाएँ, खरपतवार घटाएँ",
        "vivaran": (
            "खेत की मिट्टी को पुआल, सूखे पत्तों या प्लास्टिक फ़िल्म से "
            "ढकने को मल्चिंग कहते हैं।\n\nफायदे:\n"
            "1. मिट्टी की नमी बनी रहती है, सिंचाई कम लगती है।\n"
            "2. खरपतवार कम उगते हैं।\n"
            "3. तेज़ धूप में मिट्टी का तापमान संतुलित रहता है।" + NOTE),
    },
    {
        "naam": "जैविक खाद और वर्मी कम्पोस्ट",
        "chhota": "मिट्टी की सेहत सुधारें",
        "vivaran": (
            "गोबर, खेत के कचरे और केंचुओं से घर पर ही खाद बन "
            "सकती है।\n\nफायदे:\n"
            "1. मिट्टी भुरभुरी और उपजाऊ बनती है।\n"
            "2. रासायनिक खाद का खर्च घटता है।\n"
            "3. मिट्टी में पानी रोकने की ताकत बढ़ती है।\n\n"
            "सलाह: कच्चा गोबर सीधे न डालें, पहले सड़ने दें।" + NOTE),
    },
    {
        "naam": "मिट्टी की जाँच",
        "chhota": "पता करें खेत को क्या चाहिए",
        "vivaran": (
            "मिट्टी की जाँच से पता चलता है कि खेत में किस पोषक "
            "तत्व की कमी है।\n\nकैसे करें:\n"
            "1. खेत के कई जगह से थोड़ी-थोड़ी मिट्टी लें और मिला लें।\n"
            "2. नज़दीकी कृषि विभाग या मिट्टी जाँच केंद्र में दें।\n"
            "3. सॉइल हेल्थ कार्ड के हिसाब से ही खाद डालें।\n\n"
            "फायदा: बेकार खाद का खर्च बचता है।" + NOTE),
    },
    {
        "naam": "फसल चक्र और मिश्रित खेती",
        "chhota": "हर साल फसल बदलें",
        "vivaran": (
            "एक ही खेत में हर साल एक ही फसल लेने से मिट्टी "
            "कमज़ोर होती है और बीमारी बढ़ती है।\n\nसुझाव:\n"
            "1. अनाज के बाद दलहन (चना, मूंग, अरहर) लगाएँ। "
            "दलहन मिट्टी में नाइट्रोजन बढ़ाती है।\n"
            "2. मुख्य फसल के साथ कोई दूसरी फसल भी बोएँ।\n"
            "3. इससे जोखिम बँटता है और कमाई के रास्ते बढ़ते हैं।"
            + NOTE),
    },
    {
        "naam": "बीज उपचार",
        "chhota": "बुवाई से पहले बीज बचाएँ",
        "vivaran": (
            "बुवाई से पहले बीज को उपचारित करने से शुरुआती बीमारी "
            "और कीट से बचाव होता है।\n\nतरीके:\n"
            "1. जैविक: ट्राइकोडर्मा जैसे जैविक उत्पाद से।\n"
            "2. रासायनिक: कृषि दुकान से सही फफूंदनाशी, लेबल की मात्रा "
            "के हिसाब से।\n\n"
            "सावधानी: दवा लगाते समय दस्ताने पहनें और बीज खाने या "
            "पशुओं को न दें।" + NOTE),
    },
    {
        "naam": "धान की SRI विधि",
        "chhota": "कम बीज, कम पानी",
        "vivaran": (
            "SRI (श्री) विधि में धान की खेती कम बीज और कम पानी से "
            "की जाती है।\n\nमुख्य बातें:\n"
            "1. छोटी उम्र की पौध एक-एक करके लगाई जाती है।\n"
            "2. पौधों के बीच ज़्यादा दूरी रखी जाती है।\n"
            "3. खेत में हर समय पानी भरा नहीं रखा जाता।\n\n"
            "पहली बार थोड़े खेत में आज़माएँ, फिर बढ़ाएँ।" + NOTE),
    },
    {
        "naam": "एकीकृत कीट प्रबंधन (IPM)",
        "chhota": "कम दवा, ज़्यादा बचाव",
        "vivaran": (
            "इसका मतलब है पहले निगरानी और देसी उपाय, ज़रूरत पड़ने "
            "पर ही दवा।\n\nतरीके:\n"
            "1. खेत में नियमित चक्कर लगाकर कीट देखें।\n"
            "2. फेरोमोन ट्रैप और चिपचिपे पीले कार्ड लगाएँ।\n"
            "3. नीम का तेल या नीम की खली इस्तेमाल करें।\n"
            "4. बहुत ज़्यादा हो तभी कृषि अधिकारी की सलाह से दवा।\n\n"
            "फायदा: खर्च घटता है और मित्र कीट बचते हैं।" + NOTE),
    },
]


class SeekhoButton(ButtonBehavior, Label):
    """Gol hara button, andar khuli kitab. Koi lehar nahi."""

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
            Line(points=[cx - 7 * u, cy + 5 * u, cx, cy + 3 * u,
                         cx, cy - 5 * u, cx - 7 * u, cy - 3 * u],
                 width=1.6, close=True)
            Line(points=[cx + 7 * u, cy + 5 * u, cx, cy + 3 * u,
                         cx, cy - 5 * u, cx + 7 * u, cy - 3 * u],
                 width=1.6, close=True)
            for k in (1.5, 0, -1.5):
                Line(points=[cx - 5.5 * u, cy + k * u + 1.2 * u,
                             cx - 1.5 * u, cy + k * u + 0.5 * u],
                     width=1.2)
                Line(points=[cx + 1.5 * u, cy + k * u + 0.5 * u,
                             cx + 5.5 * u, cy + k * u + 1.2 * u],
                     width=1.2)


class TopicRow(ButtonBehavior, BoxLayout):
    def __init__(self, item, **kw):
        super().__init__(orientation="vertical", size_hint_y=None,
                         height=dp(70), padding=dp(8), **kw)
        self.item = item
        t = "[b]" + escape_markup(item["naam"]) + "[/b]\n"
        t += escape_markup(item["chhota"])
        lbl = Label(text=t, markup=True, font_name=FONT,
                    font_size=dp(16), halign="left", valign="middle")
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.add_widget(lbl)


def show_topic(item):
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
    back = Button(text="वापस", font_name=FONT,
                  size_hint_y=None, height=dp(46))
    box.add_widget(back)
    pop = Popup(title="", separator_height=0, content=box,
                size_hint=(.94, .85))
    back.bind(on_release=lambda *a: pop.dismiss())
    pop.open()


def open_seekho():
    grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(8))
    grid.bind(minimum_height=grid.setter("height"))
    sv = ScrollView()
    sv.add_widget(grid)
    box = BoxLayout(orientation="vertical", spacing=dp(8))
    box.add_widget(Label(text="आधुनिक खेती सीखें", font_name=FONT,
                         font_size=dp(20), size_hint_y=None,
                         height=dp(44)))
    box.add_widget(sv)
    close = Button(text="बंद करें", font_name=FONT,
                   size_hint_y=None, height=dp(46))
    box.add_widget(close)
    pop = Popup(title="", separator_height=0, content=box,
                size_hint=(.94, .9))
    close.bind(on_release=lambda *a: pop.dismiss())
    for item in TOPICS:
        row = TopicRow(item)
        row.bind(on_release=lambda r: show_topic(r.item))
        grid.add_widget(row)
    pop.open()