import os
import io
import base64
import requests
from kivy.core.image import Image as CoreImage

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
MODEL = "gemini-3.8-flash"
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
    import time
    r = None
    for _try in range(3):
        r = requests.post(url, headers=headers, json=body, timeout=60)
        if r.status_code not in (429, 500, 503):
            break
        time.sleep(3)
    if r.status_code == 503:
        return "अभी सर्वर पर बहुत भीड़ है।\nथोड़ी देर बाद दोबारा कोशिश करें।"
    if r.status_code != 200:
        return "गड़बड़ी हुई (कोड %s)\n%s" % (r.status_code, r.text[:300])
    try:
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return "जवाब नहीं मिला। दोबारा कोशिश करें।"


class Recorder:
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
            from android.permissions import request_permissions
            from android.permissions import Permission
            request_permissions([Permission.RECORD_AUDIO])
            return
        except Exception:
            pass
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
        
        
        _player = None


def clean_for_speech(text):
    for ch in "*#_`":
        text = text.replace(ch, "")
    return text.strip()


def stop_speech():
    global _player
    try:
        if _player is not None:
            _player.stop()
            _player.release()
    except Exception:
        pass
    _player = None


def _play_file(path):
    global _player
    stop_speech()
    try:
        from jnius import autoclass
        MediaPlayer = autoclass("android.media.MediaPlayer")
        mp = MediaPlayer()
        mp.setDataSource(path)
        mp.prepare()
        mp.start()
        _player = mp
        return True
    except Exception:
        pass
    try:
        from kivy.core.audio import SoundLoader
        s = SoundLoader.load(path)
        if s:
            s.play()
            _player = s
            return True
    except Exception:
        pass
    return False


def speak(text, lang="hi"):
    import threading
    import tempfile

    def work():
        try:
            from gtts import gTTS
            t = clean_for_speech(text)[:1500]
            if not t:
                return
            path = os.path.join(tempfile.gettempdir(), "answer.mp3")
            gTTS(text=t, lang=lang).save(path)
            _play_file(path)
        except Exception:
            pass

    threading.Thread(target=work, daemon=True).start()
    
    
    # Model ka naam badalna ho to sirf yahan badlein
OPENAI_MODEL = "gpt-4o-mini"
OPENAI_KEY_PATH = os.path.join(BASE, "openai_key.txt")


def openai_backup(text, img=None):
    try:
        with open(OPENAI_KEY_PATH, "r") as f:
            key = f.read().strip()
    except Exception:
        return None
    if not key:
        return None
    ask = ("आप एक अनुभवी भारतीय कृषि विशेषज्ञ हैं। सरल हिंदी में, "
           "छोटे वाक्यों में बताइए: क्या समस्या है, उपाय (पहले देसी, "
           "फिर दवा का नाम), और एक सावधानी। 150 शब्दों से कम में "
           "लिखिए।\n\nकिसान का सवाल: " + text)
    content = [{"type": "text", "text": ask}]
    if img:
        try:
            low = img.lower()
            mime = "image/png" if low.endswith(".png") else "image/jpeg"
            with open(img, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            content.append({"type": "image_url", "image_url": {
                "url": "data:" + mime + ";base64," + data}})
        except Exception:
            pass
    body = {"model": OPENAI_MODEL,
            "messages": [{"role": "user", "content": content}]}
    headers = {"Authorization": "Bearer " + key}
    try:
        r = requests.post("https://api.openai.com/v1/chat/completions",
                          headers=headers, json=body, timeout=40)
        if r.status_code != 200:
            return None
        return r.json()["choices"][0]["message"]["content"]
    except Exception:
        return None
        ''
        
def skin(pop, name):
    from kivy.uix.floatlayout import FloatLayout
    from kivy.uix.image import Image as BgImage
    path = None
    for folder in (BASE, "/storage/emulated/0",
                   "/storage/emulated/0/Download"):
        for ext in (".jpg", ".jpeg", ".png"):
            p = os.path.join(folder, "bg_" + name + ext)
            if os.path.exists(p):
                path = p
                break
        if path:
            break
    if not path:
        return
    try:
        old = pop.content
        pop.remove_widget(old)
        fl = FloatLayout()
        img = BgImage(source=path, allow_stretch=True, keep_ratio=False)
        img.color = (0.45, 0.45, 0.45, 1)
        fl.add_widget(img)
        fl.add_widget(old)
        pop.content = fl
    except Exception:
        pass
        
        
        # Model ka naam badalna ho to sirf yahan badlein
CLAUDE_MODEL = "claude-sonnet-5-5"
CLAUDE_KEY_PATH = os.path.join(BASE, "claude_key.txt")


def claude_backup(text, img=None):
    try:
        with open(CLAUDE_KEY_PATH, "r") as f:
            key = f.read().strip()
    except Exception:
        return None
    if not key:
        return None
    ask = ("आप एक अनुभवी भारतीय कृषि विशेषज्ञ हैं। "
           "सरल हिंदी में, छोटे वाक्यों में बताइए: "
           "क्या समस्या है, उपाय (पहले देसी, फिर दवा का नाम), "
           "और एक सावधानी। 150 शब्दों से कम में लिखिए।"
           "\n\nकिसान का सवाल: " + text)
    content = []
    if img:
        try:
            low = img.lower()
            mime = "image/png" if low.endswith(".png") else "image/jpeg"
            with open(img, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            content.append({"type": "image", "source": {
                "type": "base64", "media_type": mime, "data": data}})
        except Exception:
            pass
    content.append({"type": "text", "text": ask})
    body = {"model": CLAUDE_MODEL, "max_tokens": 600,
            "messages": [{"role": "user", "content": content}]}
    headers = {"x-api-key": key,
               "anthropic-version": "2023-06-01",
               "content-type": "application/json"}
    try:
        r = requests.post("https://api.anthropic.com/v1/messages",
                          headers=headers, json=body, timeout=40)
        if r.status_code != 200:
            return None
        return r.json()["content"][0]["text"]
    except Exception:
        return None