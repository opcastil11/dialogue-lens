"""Configuración y utilidades compartidas: OCR del cuadro de diálogo,
traducción y palabras conocidas.

Toda la configuración se toma de variables de entorno (ver README)."""

import json
import os
import subprocess
import tempfile
import urllib.parse
import urllib.request

from PIL import Image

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


def ocr_dialog(image_path):
    """Recorta el cuadro de diálogo de una captura y le pasa tesseract."""
    img = Image.open(image_path)
    w, h = img.size
    x0, y0, x1, y1 = DIALOG_BOX
    box = img.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
    with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
        box.save(tmp.name)
        result = subprocess.run(
            ['tesseract', tmp.name, 'stdout', '-l', OCR_LANG, '--psm', '6'],
            capture_output=True, text=True,
        )
    lines = [l for l in result.stdout.strip().split('\n')
             if l.strip() and any(c.isalpha() for c in l)]
    return '\n'.join(lines)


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
