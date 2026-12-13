<p align="right"><a href="README.md">English</a> · <b>Español</b></p>

<h1 align="center">Pokemon Deutsch Lernen</h1>

<p align="center">
  <b>Aprende idiomas jugando en la Nintendo Switch.</b><br>
  Saca una captura con un diálogo en pantalla y en ~3 segundos tienes el texto, su traducción y las palabras nuevas.
</p>

<p align="center">
  <img alt="Python 3.8+" src="https://img.shields.io/badge/python-3.8%2B-blue">
  <img alt="Tesseract OCR" src="https://img.shields.io/badge/OCR-tesseract-green">
  <img alt="Cualquier idioma" src="https://img.shields.io/badge/idiomas-cualquiera-orange">
  <img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-lightgrey">
</p>

<p align="center">
  <img src="docs/demo.gif" alt="Demo: llegan cuatro capturas del juego una tras otra; en cada una aparece el texto en alemán, su traducción y las palabras nuevas" width="900"><br>
  <sub>Modo demo con capturas reales (<a href="docs/demo.mp4">versión MP4</a>)</sub>
</p>

> **Sirve para cualquier idioma.** Solo hace falta que Tesseract tenga el idioma del juego y que el traductor soporte el par de idiomas. Nosotros lo probamos con **alemán → español** y **alemán → inglés**; otras combinaciones deberían funcionar cambiando [tres variables](#otros-idiomas). Si pruebas otra, cuéntanos en un *issue*.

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
- 🔤 **Lee el diálogo con OCR**: encuentra el cuadro de diálogo en la imagen y lee solo lo de adentro, con Tesseract.
- 🌍 **Traduce todo**: la frase completa y cada palabra por separado, entre los idiomas que elijas.
- 🧠 **Recuerda lo que sabes**: solo muestra palabras que no has visto antes. Haz clic en una para marcarla como aprendida.
- 🖥️ **Ventana grande**: una segunda ventana en pantalla completa muestra el vocabulario de la última captura en letra grande, para leerlo desde el sofá.
- 🖼️ **Galería**: todas las capturas de la sesión; haz clic en una para volver a verla.
- 🗣️ **Interfaz en español o inglés**.

<p align="center">
  <img src="docs/app.png" alt="Ventana principal: captura del juego, texto en alemán con su traducción, galería y lista de palabras nuevas" width="900">
</p>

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
        E --> F["Busca el<br/>cuadro de diálogo"]
        F --> G["OCR<br/>tesseract"]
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

> ¿No tienes la Switch a mano? Pruébalo con tus propias capturas en [modo demo](#modo-demo-sin-switch).

### En el PC

| Dependencia | Debian / Ubuntu | macOS (Homebrew) |
|---|---|---|
| Python 3.8+ con Tkinter | `sudo apt install python3 python3-tk` | `brew install python python-tk` |
| Tesseract + idioma del juego | `sudo apt install tesseract-ocr tesseract-ocr-deu` | `brew install tesseract tesseract-lang` |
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

Procesa las imágenes una por una, como si llegaran de la Switch. La demo de arriba está grabada así.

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
| `OCR_LANG` | `deu` | Código de idioma de Tesseract ([lista](https://tesseract-ocr.github.io/tessdoc/Data-Files-in-different-versions.html)). |
| `SOURCE_LANG` | `de` | Idioma del juego (código ISO 639-1). |
| `TARGET_LANG` | `es` | Idioma al que se traduce. |
| `UI_LANG` | `es` si `TARGET_LANG=es`, si no `en` | Idioma de la interfaz (`es` o `en`). |
| `CAPTURES_DIR` | `./capturas` | Dónde se guardan las capturas descargadas y `.known_words`. |

### Otros idiomas

El par de idiomas se elige con tres variables. Por ejemplo, para jugar en **japonés** con traducción al español:

```bash
sudo apt install tesseract-ocr-jpn
OCR_LANG=jpn SOURCE_LANG=ja TARGET_LANG=es SWITCH_HOST=192.168.1.50 python3 main.py
```

O **francés → inglés**: `OCR_LANG=fra SOURCE_LANG=fr TARGET_LANG=en`.

> La separación en palabras supone que el texto separa las palabras con espacios. En idiomas sin espacios (japonés, chino) la traducción de la frase completa funciona, pero la lista de palabras todavía no será útil.

### Otros juegos

La zona donde se busca el cuadro de diálogo (`DIALOG_BOX` en `common.py`) está ajustada a los juegos de Pokémon: 8–92 % del ancho y 72–97 % del alto. Dentro de esa zona la app busca un recuadro claro y lee solo lo de adentro. Si tu juego pone el texto en otro sitio, cambia esos valores.

## Herramientas incluidas

| Archivo | Qué hace |
|---|---|
| `main.py` | App principal: captura, texto, traducción, palabras nuevas, galería y ventana grande. |
| `common.py` | Configuración, OCR, traducción, palabras conocidas y textos de la interfaz (lo usan los demás). |
| `big_words.py` | Solo la ventana de palabras grandes; vigila la carpeta `capturas/`. Útil en una segunda pantalla. |
| `ocr_cli.py` | Versión de terminal: solo OCR, sin GUI ni traducción. Mira solo la carpeta del día de hoy. |
| `sync_album.sh` | Copia en bucle todo el álbum de la Switch a una carpeta local (`wget`). |

## Detalles técnicos

- **Detección sin bloqueos**: el listado se hace con el comando `STAT` sobre la conexión de control, sin abrir un canal de datos, porque los servidores FTP de la Switch se cuelgan con listados frecuentes. Se recorre `Album/AAAA/MM/DD/` entero y se comparan los archivos con los vistos al arrancar.
- **Cualquier fecha**: se buscan capturas nuevas en todas las carpetas, no solo en la de hoy, porque el reloj de la Switch puede estar mal.
- **Modo pasivo**: las descargas usan otra conexión FTP en modo pasivo; el modo activo se cuelga si el PC no acepta conexiones entrantes.
- **OCR limpio**: se localiza el cuadro de diálogo buscando una zona clara, así el fondo del juego queda fuera. Se descartan las palabras con poca confianza de Tesseract o sin letras (bordes del cuadro, la flecha de «continuar»).
- **Traducción gratuita y sin API key**: se prueba el endpoint `gtx` de Google Translate, luego `clients5` y luego [MyMemory](https://mymemory.translated.net/). Se recuerda el último que funcionó y se guardan en caché las traducciones de la sesión.

## Problemas conocidos

- **«Traducción no disponible»**: ninguno de los servicios gratuitos respondió (suelen limitar con HTTP 429). Espera un rato y vuelve a intentarlo.
- **La traducción palabra por palabra no tiene contexto**: `Sie` puede salir como «ella» cuando en esa frase es «usted». La traducción de la frase completa es la fiable.
- **Álbumes grandes**: recorrer el álbum tarda ~2 s con ≈270 capturas. Si crece mucho, borra capturas viejas de la Switch.

## Contribuir

Los *issues* y *pull requests* son bienvenidos. Ideas pendientes:

- Probar y documentar más pares de idiomas.
- Exportar las palabras aprendidas a Anki.
- Perfiles de recorte para otros juegos.
- Separación en palabras para idiomas sin espacios.

Para desarrollar sin la consola, usa el [modo demo](#modo-demo-sin-switch).

## Licencia

[MIT](LICENSE).

> Proyecto de fans sin relación con Nintendo, Game Freak ni The Pokémon Company. «Pokémon» y «Nintendo Switch» son marcas de sus respectivos dueños. Las imágenes del juego que aparecen en las capturas y la demo de este README son propiedad de sus titulares y se muestran solo para ilustrar el funcionamiento de la herramienta.
