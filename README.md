# Pokemon Deutsch Lernen

Aprende alemán jugando Pokémon (o cualquier juego con cuadros de diálogo) en la Nintendo Switch. Cada captura de pantalla que sacas se baja por FTP, se le hace OCR al cuadro de diálogo y se traduce al español, con una lista de palabras nuevas que vas marcando como aprendidas.

> Proyecto de fans sin relación con Nintendo, Game Freak ni The Pokémon Company. «Pokémon» y «Nintendo Switch» son marcas de sus respectivos dueños.

## Cómo funciona

1. Sacas una captura en la Switch con un diálogo en pantalla.
2. `main.py` la detecta por FTP (~1 s) y la descarga.
3. Recorta el cuadro de diálogo y le pasa `tesseract` en alemán.
4. Muestra el texto, su traducción y las palabras que aún no conoces. Haz clic en una palabra para marcarla como aprendida.

Una segunda ventana en pantalla completa muestra en grande las palabras de la última captura (`Esc` para ocultarla).

## Requisitos

**Switch**
- Un servidor FTP corriendo en la consola (por ejemplo [sys-ftpd](https://github.com/cathery/sys-ftpd) o [ftpd](https://github.com/mtheall/ftpd)), con acceso anónimo.
- Capturas guardadas en la microSD (Configuración → Gestión de datos → Gestionar capturas).

**PC**
- Python 3.8+ con `tkinter` (en Debian/Ubuntu: `sudo apt install python3-tk`).
- [Tesseract](https://github.com/tesseract-ocr/tesseract) con el idioma alemán (`sudo apt install tesseract-ocr tesseract-ocr-deu`).
- Conexión a internet para la traducción.

## Instalación

```bash
git clone <url-del-repo>
cd pokemon_learning
pip install -r requirements.txt
```

## Uso

```bash
SWITCH_HOST=192.168.1.50 python3 main.py
```

Al arrancar no muestra las capturas viejas, solo las que saques a partir de ese momento.

Otras herramientas:

| Archivo | Qué hace |
|---|---|
| `main.py` | App principal: captura, texto, traducción, palabras nuevas y galería. |
| `big_words.py` | Ventana aparte con las palabras de la última captura en grande; vigila la carpeta `capturas/` (úsala junto a `main.py`). |
| `ocr_cli.py` | Versión de terminal: solo OCR, sin GUI ni traducción. |
| `sync_album.sh` | Copia en bucle el álbum de la Switch a una carpeta local. |
| `common.py` | Configuración, OCR, traducción y palabras conocidas (compartido). |

## Configuración

Todo se configura con variables de entorno:

| Variable | Por defecto | Descripción |
|---|---|---|
| `SWITCH_HOST` | *(obligatoria)* | IP de la Switch en tu red. |
| `SWITCH_PORT` | `5000` | Puerto del servidor FTP. |
| `SWITCH_ALBUM_DIRS` | `/emuMMC/SD00/Nintendo/Album:/Nintendo/Album` | Carpetas del álbum a vigilar, separadas por `:`. |
| `OCR_LANG` | `deu` | Idioma de tesseract. |
| `SOURCE_LANG` | `de` | Idioma del juego (para traducir). |
| `TARGET_LANG` | `es` | Idioma al que se traduce. |
| `CAPTURES_DIR` | `./capturas` | Dónde se guardan las capturas y `.known_words`. |

Por ejemplo, para aprender francés y traducir al inglés: `OCR_LANG=fra SOURCE_LANG=fr TARGET_LANG=en`.

El recorte del cuadro de diálogo (`DIALOG_BOX` en `common.py`) está ajustado a los juegos de Pokémon (8–92 % del ancho, 72–97 % del alto); para otros juegos quizá haya que cambiarlo.

## Detalles técnicos

- Polling al FTP con `STAT` (sin canal de datos, así no se bloquea) recorriendo `Album/AAAA/MM/DD/`. Detecta `.jpg` nuevos en **cualquier carpeta**, porque el reloj de la Switch puede estar mal.
- Las descargas usan otra conexión en **modo pasivo** (el modo activo se cuelga si el PC no acepta conexiones entrantes).
- La traducción usa el endpoint público `translate.googleapis.com` (`client=gtx`). No es una API oficial.

## Problemas conocidos

- **Traducción no disponible / HTTP 429**: Google limita las peticiones al endpoint `gtx`. Espera un rato o reduce la cantidad de palabras traducidas.
- Recorrer el álbum entero tarda ~2 s con ≈270 capturas; si crece mucho, conviene borrar capturas viejas de la Switch.
- El OCR mete algo de ruido de los bordes del cuadro de diálogo.

## Licencia

[MIT](LICENSE)
