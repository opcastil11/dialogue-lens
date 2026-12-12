<h1 align="center">Pokemon Deutsch Lernen</h1>

<p align="center">
  <b>Aprende alemán jugando en la Nintendo Switch.</b><br>
  Saca una captura con un diálogo en pantalla y en ~3 segundos tienes el texto, su traducción y las palabras nuevas.
</p>

<p align="center">
  <img alt="Python 3.8+" src="https://img.shields.io/badge/python-3.8%2B-blue">
  <img alt="Tesseract OCR" src="https://img.shields.io/badge/OCR-tesseract-green">
  <img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-lightgrey">
</p>

<p align="center">
  <img src="docs/app.jpg" alt="Ventana principal: captura del juego, texto en alemán con su traducción, galería y lista de palabras nuevas" width="900">
</p>

---

## Índice

- [Qué hace](#qué-hace)
- [Cómo funciona](#cómo-funciona)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Uso](#uso)
- [Configuración](#configuración)
- [Herramientas incluidas](#herramientas-incluidas)
- [Detalles técnicos](#detalles-técnicos)
- [Problemas conocidos](#problemas-conocidos)
- [Contribuir](#contribuir)
- [Licencia](#licencia)

## Qué hace

- 📸 **Detecta las capturas al instante**: vigila el álbum de la Switch por FTP, sin cables ni pasar la microSD.
- 🔤 **Lee el diálogo con OCR**: recorta el cuadro de texto y lo lee con Tesseract.
- 🌍 **Traduce todo**: la frase completa y cada palabra por separado, del alemán al español (o entre otros idiomas que elijas).
- 🧠 **Recuerda lo que sabes**: solo muestra palabras que no has visto antes. Haz clic en una para marcarla como aprendida.
- 🖥️ **Ventana grande**: una segunda ventana en pantalla completa muestra el vocabulario de la última captura en letra grande, para leerlo desde el sofá.
- 🖼️ **Galería**: todas las capturas de la sesión; haz clic en una para volver a verla.

<p align="center">
  <img src="docs/palabras.png" alt="Ventana grande: frase original, traducción y lista de palabras alemán → español en letra grande" width="800">
</p>

## Cómo funciona

```mermaid
flowchart LR
    subgraph Switch["🎮 Nintendo Switch"]
        A["Botón de captura"] --> B["Álbum en la microSD<br/>Nintendo/Album/AAAA/MM/DD"]
        B --> C["Servidor FTP<br/>(sys-ftpd / ftpd)"]
    end

    subgraph PC["💻 PC — main.py"]
        D["Polling cada 1 s<br/>(comando STAT)"] -->|"captura nueva"| E["Descarga<br/>(FTP pasivo)"]
        E --> F["Recorte del<br/>cuadro de diálogo"]
        F --> G["OCR<br/>tesseract -l deu"]
        G --> H["Traducción<br/>frase + palabras"]
        H --> I{"¿Palabra<br/>conocida?"}
        I -->|no| J["Lista de palabras nuevas<br/>+ ventana grande"]
        I -->|sí| K["Se omite"]
        J -->|"clic = aprendida"| L[(".known_words")]
        L -.-> I
    end

    C <-->|"Wi-Fi local"| D
    H <-->|"HTTPS"| T["🌐 Google Translate<br/>(con respaldos)"]
```

## Requisitos

### En la Switch

- Un servidor FTP corriendo en la consola, por ejemplo [sys-ftpd](https://github.com/cathery/sys-ftpd) o [ftpd](https://github.com/mtheall/ftpd), con acceso anónimo. Requiere firmware personalizado.
- Las capturas guardadas en la microSD: *Configuración → Gestión de datos → Gestionar capturas*.
- La consola y el PC conectados a la misma red.

### En el PC

| Dependencia | Debian / Ubuntu | macOS (Homebrew) |
|---|---|---|
| Python 3.8+ con Tkinter | `sudo apt install python3 python3-tk` | `brew install python python-tk` |
| Tesseract + alemán | `sudo apt install tesseract-ocr tesseract-ocr-deu` | `brew install tesseract tesseract-lang` |
| Pillow | `pip install -r requirements.txt` | `pip install -r requirements.txt` |

La traducción necesita conexión a internet.

## Instalación

```bash
git clone https://github.com/opcastil11/pokemon_learning.git
cd pokemon_learning
pip install -r requirements.txt
```

## Uso

1. Arranca el servidor FTP en la Switch y anota su IP.
2. En el PC:

   ```bash
   SWITCH_HOST=192.168.1.50 python3 main.py
   ```

3. Juega. Cuando aparezca un diálogo, pulsa el botón de captura.

Al arrancar no muestra las capturas viejas, solo las que saques a partir de ese momento.

### Modo demo (sin Switch)

Para probar la app o trabajar en ella sin la consola, pásale una carpeta con capturas `.jpg`:

```bash
python3 main.py --demo ~/mis_capturas --interval 4
```

Procesa las imágenes una por una, como si llegaran de la Switch.

### Atajos

| Acción | Cómo |
|---|---|
| Marcar palabra como aprendida | Clic en la palabra (lista derecha) |
| Ver todas las aprendidas | Botón **Ver aprendidas** |
| Olvidar todas | Botón **Limpiar** |
| Volver a una captura anterior | Clic en su miniatura (galería) |
| Ocultar la ventana grande | `Esc` |

## Configuración

Todo se configura con variables de entorno:

| Variable | Por defecto | Descripción |
|---|---|---|
| `SWITCH_HOST` | *(obligatoria salvo en `--demo`)* | IP de la Switch en tu red. |
| `SWITCH_PORT` | `5000` | Puerto del servidor FTP. |
| `SWITCH_ALBUM_DIRS` | `/emuMMC/SD00/Nintendo/Album:/Nintendo/Album` | Carpetas del álbum a vigilar, separadas por `:`. |
| `OCR_LANG` | `deu` | Idioma de Tesseract. |
| `SOURCE_LANG` | `de` | Idioma del juego. |
| `TARGET_LANG` | `es` | Idioma al que se traduce. |
| `CAPTURES_DIR` | `./capturas` | Dónde se guardan las capturas descargadas y `.known_words`. |

**Otros idiomas.** Por ejemplo, para aprender francés con traducción al inglés:

```bash
OCR_LANG=fra SOURCE_LANG=fr TARGET_LANG=en SWITCH_HOST=192.168.1.50 python3 main.py
```

(instala antes el idioma de Tesseract: `sudo apt install tesseract-ocr-fra`).

**Otros juegos.** El recorte del cuadro de diálogo (`DIALOG_BOX` en `common.py`) está ajustado a los juegos de Pokémon: 8–92 % del ancho y 72–97 % del alto. Si tu juego pone el texto en otro sitio, cambia esos valores.

## Herramientas incluidas

| Archivo | Qué hace |
|---|---|
| `main.py` | App principal: captura, texto, traducción, palabras nuevas, galería y ventana grande. |
| `common.py` | Configuración, OCR, traducción y palabras conocidas (lo usan los demás). |
| `big_words.py` | Solo la ventana de palabras grandes; vigila la carpeta `capturas/`. Útil en una segunda pantalla. |
| `ocr_cli.py` | Versión de terminal: solo OCR, sin GUI ni traducción. Mira solo la carpeta del día de hoy. |
| `sync_album.sh` | Copia en bucle todo el álbum de la Switch a una carpeta local (`wget`). |

## Detalles técnicos

- **Detección sin bloqueos**: el listado se hace con el comando `STAT` sobre la conexión de control, sin abrir un canal de datos, porque los servidores FTP de la Switch se cuelgan con listados frecuentes. Se recorre `Album/AAAA/MM/DD/` entero y se comparan los archivos con los vistos al arrancar.
- **Cualquier fecha**: se buscan capturas nuevas en todas las carpetas, no solo en la de hoy, porque el reloj de la Switch puede estar mal.
- **Modo pasivo**: las descargas usan otra conexión FTP en modo pasivo; el modo activo se cuelga si el PC no acepta conexiones entrantes.
- **Traducción gratuita y sin API key**: se prueba el endpoint `gtx` de Google Translate, luego `clients5` y luego [MyMemory](https://mymemory.translated.net/). Se recuerda el último que funcionó y se guardan en caché las traducciones de la sesión.

## Problemas conocidos

- **«Traducción no disponible»**: ninguno de los servicios gratuitos respondió (suelen limitar con HTTP 429). Espera un rato y vuelve a intentarlo.
- **Ruido en el OCR**: a veces aparecen caracteres sueltos de los bordes del cuadro de diálogo o del nombre del personaje.
- **Álbumes grandes**: recorrer el álbum tarda ~2 s con ≈270 capturas. Si crece mucho, borra capturas viejas de la Switch.

## Contribuir

Los *issues* y *pull requests* son bienvenidos. Ideas pendientes:

- Limpiar mejor el ruido del OCR.
- Exportar las palabras aprendidas a Anki.
- Perfiles de recorte para otros juegos.

Para desarrollar sin la consola, usa el [modo demo](#modo-demo-sin-switch).

## Licencia

[MIT](LICENSE).

> Proyecto de fans sin relación con Nintendo, Game Freak ni The Pokémon Company. «Pokémon» y «Nintendo Switch» son marcas de sus respectivos dueños. Las imágenes del juego que aparecen en las capturas de este README son propiedad de sus titulares y se muestran solo para ilustrar el funcionamiento de la herramienta.
