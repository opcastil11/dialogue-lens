"""Configuración y utilidades compartidas: OCR del cuadro de diálogo,
traducción y palabras conocidas.

Toda la configuración se toma de variables de entorno (ver README)."""

import json
import os
import subprocess
import tempfile
import urllib.parse
import urllib.request

from PIL import Image, ImageOps

# === CONFIG (variables de entorno) ===
SWITCH_HOST = os.environ.get("SWITCH_HOST", "")
SWITCH_PORT = int(os.environ.get("SWITCH_PORT", "5000"))
# Rutas del álbum en el FTP de la Switch (emuMMC primero, luego sysMMC)
ALBUM_BASES = os.environ.get(
    "SWITCH_ALBUM_DIRS", "/emuMMC/SD00/Nintendo/Album:/Nintendo/Album"
).split(":")
OCR_LANG = os.environ.get("OCR_LANG", "deu")          # idioma de tesseract
SOURCE_LANG = os.environ.get("SOURCE_LANG", "de")     # idioma del juego
TARGET_LANG = os.environ.get("TARGET_LANG", "es")     # idioma de traducción
CAPTURES_DIR = os.environ.get(
    "CAPTURES_DIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "capturas"),
)
KNOWN_WORDS_FILE = os.path.join(CAPTURES_DIR, ".known_words")

# Recorte del cuadro de diálogo (fracciones de ancho/alto)
DIALOG_BOX = (0.08, 0.72, 0.92, 0.97)


def require_host():
    """Termina con un mensaje claro si no se configuró SWITCH_HOST."""
    if not SWITCH_HOST:
        raise SystemExit(
            "Falta la IP de la Switch. Ejemplo:\n"
            "  SWITCH_HOST=192.168.1.50 python3 main.py"
        )


def ensure_captures_dir():
    os.makedirs(CAPTURES_DIR, exist_ok=True)


def _get_json(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.load(r)


class GoogleTranslator:
    """Traductor gratuito y sin API key, con varios endpoints de respaldo.

    Ninguno es una API oficial: pueden cambiar o limitar peticiones (HTTP 429)
    sin aviso. Se prueban en orden y se recuerda el último que funcionó."""

    def __init__(self, source=SOURCE_LANG, target=TARGET_LANG):
        self.source, self.target = source, target
        self.backends = [self._gtx, self._clients5, self._mymemory]
        self.cache = {}

    def _gtx(self, q):
        data = _get_json(
            "https://translate.googleapis.com/translate_a/single?client=gtx"
            f"&sl={self.source}&tl={self.target}&dt=t&q={q}")
        return ''.join(seg[0] for seg in data[0] if seg[0])

    def _clients5(self, q):
        data = _get_json(
            "https://clients5.google.com/translate_a/t?client=dict-chrome-ex"
            f"&sl={self.source}&tl={self.target}&q={q}")
        return data[0] if isinstance(data[0], str) else data[0][0]

    def _mymemory(self, q):
        data = _get_json("https://api.mymemory.translated.net/get"
                         f"?q={q}&langpair={self.source}|{self.target}")
        if data.get("responseStatus") != 200:
            raise RuntimeError(data.get("responseDetails"))
        return data["responseData"]["translatedText"]

    def translate(self, text):
        if text in self.cache:
            return self.cache[text]
        q = urllib.parse.quote(text)
        error = None
        for i, backend in enumerate(self.backends):
            try:
                result = backend(q)
            except Exception as e:
                error = e
                continue
            if i:  # subir el que funcionó al primer lugar
                self.backends.insert(0, self.backends.pop(i))
            self.cache[text] = result
            return result
        raise RuntimeError(f"traducción no disponible: {error}")


def find_text_box(gray, threshold=225, fill=0.6):
    """Busca el recuadro claro del diálogo dentro de la zona recortada.

    Devuelve (x0, y0, x1, y1) o None si no hay un recuadro claro evidente."""
    w, h = gray.size
    px = gray.load()
    rows = [y for y in range(h)
            if sum(px[x, y] > threshold for x in range(0, w, 4)) > fill * w / 4]
    if len(rows) < h * 0.2:
        return None
    y0, y1 = rows[0], rows[-1]
    cols = [x for x in range(w)
            if sum(px[x, y] > threshold for y in range(y0, y1, 2)) > fill * (y1 - y0) / 2]
    return (cols[0], y0, cols[-1], y1) if cols else None


def _clean_word(word):
    """Quita palabras de basura del OCR (bordes, flecha de «continuar»)."""
    letters = sum(c.isalpha() for c in word)
    if letters < 2 or letters < len(word.strip('.,!?…"\'')) / 2:
        return None
    # «II» al inicio suele ser «Il» mal leído (IIlumina → Illumina)
    if word.startswith("II") and len(word) > 2 and word[2].islower():
        word = "Il" + word[2:]
    return word


def ocr_dialog(image_path, min_conf=50):
    """Recorta el cuadro de diálogo de una captura y le pasa tesseract."""
    img = Image.open(image_path)
    w, h = img.size
    x0, y0, x1, y1 = DIALOG_BOX
    gray = ImageOps.grayscale(
        img.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1))))
    box = find_text_box(gray)
    if box:
        pad = 6
        gray = gray.crop((box[0] + pad, box[1] + pad, box[2] - pad, box[3] - pad))
    with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
        gray.save(tmp.name)
        tsv = subprocess.run(
            ['tesseract', tmp.name, 'stdout', '-l', OCR_LANG, '--psm', '6', 'tsv'],
            capture_output=True, text=True,
        ).stdout
    lines = {}
    for row in tsv.splitlines()[1:]:
        cols = row.split('\t')
        if len(cols) < 12 or not cols[11].strip():
            continue
        if float(cols[10]) < min_conf:
            continue
        word = _clean_word(cols[11])
        if word:
            lines.setdefault((int(cols[2]), int(cols[3]), int(cols[4])), []).append(word)
    return '\n'.join(' '.join(words) for words in lines.values())


def split_words(text):
    """Palabras de más de 2 letras, sin puntuación, en orden y sin repetir."""
    clean = text.replace('\n', ' ')
    for ch in '.,!?:;-—>()[]{}"\'/':
        clean = clean.replace(ch, ' ')
    seen, out = set(), []
    for w in clean.split():
        if len(w) > 2 and w[0].isalpha() and w.lower() not in seen:
            seen.add(w.lower())
            out.append(w)
    return out


def load_known_words():
    if os.path.exists(KNOWN_WORDS_FILE):
        with open(KNOWN_WORDS_FILE, encoding="utf-8") as f:
            return {w for w in f.read().split('\n') if w.strip()}
    return set()


def save_known_words(words):
    ensure_captures_dir()
    with open(KNOWN_WORDS_FILE, 'w', encoding="utf-8") as f:
        f.write('\n'.join(sorted(words)))


# === Textos de la interfaz (UI_LANG: "es" o "en") ===
UI_LANG = os.environ.get("UI_LANG", "es" if TARGET_LANG == "es" else "en")

STRINGS = {
    "es": {
        "connecting": "Conectando...",
        "connected": "Conectado",
        "reconnecting": "Reconectando...",
        "downloading": "Descargando {name}...",
        "capture": "Captura: {name}",
        "waiting_album": "Esperando capturas... ({n} en el álbum)",
        "demo": "Modo demo: {n} capturas en {path}",
        "gallery": "Galería",
        "new_words": "Palabras nuevas",
        "show_known": "Ver aprendidas",
        "clear": "Limpiar",
        "waiting": "Esperando captura...",
        "big_title": "Palabras - Última captura",
        "no_new_words": "Sin palabras nuevas",
        "no_text": "Sin texto detectado",
        "known_title": "Palabras aprendidas",
        "known_count": "Palabras aprendidas: {n}",
        "no_translation": "(traducción no disponible)",
    },
    "en": {
        "connecting": "Connecting...",
        "connected": "Connected",
        "reconnecting": "Reconnecting...",
        "downloading": "Downloading {name}...",
        "capture": "Capture: {name}",
        "waiting_album": "Waiting for captures... ({n} in album)",
        "demo": "Demo mode: {n} captures in {path}",
        "gallery": "Gallery",
        "new_words": "New words",
        "show_known": "Learned words",
        "clear": "Clear",
        "waiting": "Waiting for a capture...",
        "big_title": "Words - Latest capture",
        "no_new_words": "No new words",
        "no_text": "No text detected",
        "known_title": "Learned words",
        "known_count": "Learned words: {n}",
        "no_translation": "(translation unavailable)",
    },
}


def tr(key, **kwargs):
    """Texto de la interfaz en el idioma UI_LANG (inglés si no existe)."""
    table = STRINGS.get(UI_LANG, STRINGS["en"])
    return table[key].format(**kwargs)
