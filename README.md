<p align="right"><b>English</b> · <a href="README.es.md">Español</a></p>

<h1 align="center">Pokemon Deutsch Lernen</h1>

<p align="center">
  <b>Learn a language while playing on your Nintendo Switch.</b><br>
  Take a screenshot when a dialogue is on screen; about 3 seconds later you get the text, its translation and the new words.
</p>

<p align="center">
  <img alt="Python 3.8+" src="https://img.shields.io/badge/python-3.8%2B-blue">
  <img alt="Tesseract OCR" src="https://img.shields.io/badge/OCR-tesseract-green">
  <img alt="Any language" src="https://img.shields.io/badge/languages-any-orange">
  <img alt="MIT License" src="https://img.shields.io/badge/license-MIT-lightgrey">
</p>

<p align="center">
  <img src="docs/demo.gif" alt="Demo: four in-game screenshots arrive one after another; each one shows the German text, its translation and the new words" width="900"><br>
  <sub>Demo mode with real screenshots (<a href="docs/demo.mp4">MP4 version</a>)</sub>
</p>

> **Works with any language.** It only needs Tesseract to support the game's language and the translator to support the language pair. We have tested it with **German → Spanish** and **German → English**; other combinations should work by changing [three variables](#other-languages). If you try one, tell us in an issue.

---

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Included tools](#included-tools)
- [Technical details](#technical-details)
- [Known issues](#known-issues)
- [Contributing](#contributing)
- [License](#license)

## Features

- 📸 **Picks up screenshots instantly**: watches the Switch album over FTP, with no cables or swapping the microSD card.
- 🔤 **Reads the dialogue with OCR**: finds the dialogue box in the image and reads only what is inside, with Tesseract.
- 🌍 **Translates everything**: the full sentence and each word on its own, between whichever languages you choose.
- 🧠 **Remembers what you know**: only shows words you haven't seen before. Click one to mark it as learned.
- 🖥️ **Big-text window**: a second fullscreen window shows the latest vocabulary in large type, readable from the couch.
- 🖼️ **Gallery**: every screenshot from the session; click one to see it again.
- 🗣️ **Interface in English or Spanish**.

<p align="center">
  <img src="docs/app_en.png" alt="Main window in English: in-game screenshot, German text with its English translation, gallery and list of new words" width="900">
</p>

<p align="center">
  <img src="docs/palabras.png" alt="Big-text window: original sentence, translation and a large word-by-word list" width="800">
</p>

## How it works

```mermaid
flowchart LR
    subgraph Switch["🎮 Nintendo Switch"]
        A["Capture button"] --> B["Album on microSD<br/>Nintendo/Album/YYYY/MM/DD"]
        B --> C["FTP server<br/>(sys-ftpd / ftpd)"]
    end

    subgraph PC["💻 PC — main.py"]
        D["Poll every 1 s<br/>(STAT command)"] -->|"new screenshot"| E["Download<br/>(passive FTP)"]
        E --> F["Find the<br/>dialogue box"]
        F --> G["OCR<br/>tesseract"]
        G --> H["Translation<br/>sentence + words"]
        H --> I{"Known<br/>word?"}
        I -->|no| J["New words list<br/>+ big-text window"]
        I -->|yes| K["Skipped"]
        J -->|"click = learned"| L[(".known_words")]
        L -.-> I
    end

    C <-->|"Local Wi-Fi"| D
    H <-->|"HTTPS"| T["🌐 Google Translate<br/>(with fallbacks)"]
```

## Requirements

### On the Switch

- An FTP server running on the console, such as [sys-ftpd](https://github.com/cathery/sys-ftpd) or [ftpd](https://github.com/mtheall/ftpd), with anonymous access. This requires custom firmware.
- Screenshots saved to the microSD card: *System Settings → Data Management → Manage Screenshots*.
- The console and the PC on the same network.

> No Switch at hand? Try it with your own screenshots in [demo mode](#demo-mode-no-switch).

### On the PC

| Dependency | Debian / Ubuntu | macOS (Homebrew) |
|---|---|---|
| Python 3.8+ with Tkinter | `sudo apt install python3 python3-tk` | `brew install python python-tk` |
| Tesseract + the game's language | `sudo apt install tesseract-ocr tesseract-ocr-deu` | `brew install tesseract tesseract-lang` |
| Pillow | `pip install -r requirements.txt` | `pip install -r requirements.txt` |

Translation needs an internet connection.

## Installation

```bash
git clone https://github.com/opcastil11/pokemon_learning.git
cd pokemon_learning
pip install -r requirements.txt
```

## Usage

1. Start the FTP server on the Switch and note its IP address.
2. On the PC:

   ```bash
   SWITCH_HOST=192.168.1.50 TARGET_LANG=en python3 main.py
   ```

3. Play. When a dialogue appears, press the capture button.

Old screenshots are ignored at startup; only the ones you take from then on are shown.

### Demo mode (no Switch)

To try the app or work on it without the console, point it to a folder of `.jpg` screenshots:

```bash
python3 main.py --demo ~/my_screenshots --interval 4
```

It processes the images one by one, as if they were arriving from the Switch. The demo above was recorded this way.

### Controls

| Action | How |
|---|---|
| Mark a word as learned | Click the word (right-hand list) |
| See all learned words | **Learned words** button |
| Forget them all | **Clear** button |
| Go back to an earlier screenshot | Click its thumbnail (gallery) |
| Hide the big-text window | `Esc` |

## Configuration

Everything is set with environment variables:

| Variable | Default | Description |
|---|---|---|
| `SWITCH_HOST` | *(required except with `--demo`)* | The Switch's IP address on your network. |
| `SWITCH_PORT` | `5000` | FTP server port. |
| `SWITCH_ALBUM_DIRS` | `/emuMMC/SD00/Nintendo/Album:/Nintendo/Album` | Album folders to watch, separated by `:`. |
| `OCR_LANG` | `deu` | Tesseract language code ([list](https://tesseract-ocr.github.io/tessdoc/Data-Files-in-different-versions.html)). |
| `SOURCE_LANG` | `de` | Game language (ISO 639-1 code). |
| `TARGET_LANG` | `es` | Language to translate into. |
| `UI_LANG` | `es` if `TARGET_LANG=es`, otherwise `en` | Interface language (`es` or `en`). |
| `CAPTURES_DIR` | `./capturas` | Where downloaded screenshots and `.known_words` are stored. |

### Other languages

Three variables set the language pair. For example, playing in **Japanese** with English translation:

```bash
sudo apt install tesseract-ocr-jpn
OCR_LANG=jpn SOURCE_LANG=ja TARGET_LANG=en SWITCH_HOST=192.168.1.50 python3 main.py
```

Or **French → Spanish**: `OCR_LANG=fra SOURCE_LANG=fr TARGET_LANG=es`.

> Splitting into words assumes the text separates words with spaces. In languages without spaces (Japanese, Chinese) the full-sentence translation works, but the word list won't be useful yet.

### Other games

The search area for the dialogue box (`DIALOG_BOX` in `common.py`) is tuned for Pokémon games: 8–92 % of the width and 72–97 % of the height. Within that area the app looks for a light box and reads only what is inside. If your game puts its text elsewhere, change those values.

## Included tools

| File | What it does |
|---|---|
| `main.py` | Main app: screenshot, text, translation, new words, gallery and big-text window. |
| `common.py` | Configuration, OCR, translation, known words and interface strings (shared by the others). |
| `big_words.py` | Only the big-text window; watches the `capturas/` folder. Handy on a second screen. |
| `ocr_cli.py` | Terminal version: OCR only, no GUI or translation. Only looks at today's folder. |
| `sync_album.sh` | Copies the whole Switch album to a local folder in a loop (`wget`). |

## Technical details

- **Non-blocking detection**: listing uses the `STAT` command over the control connection, without opening a data channel, because the Switch FTP servers hang with frequent listings. The whole `Album/YYYY/MM/DD/` tree is walked and compared with the files seen at startup.
- **Any date**: new screenshots are looked for in every folder, not just today's, because the Switch clock can be wrong.
- **Passive mode**: downloads use a separate FTP connection in passive mode; active mode hangs if the PC does not accept incoming connections.
- **Clean OCR**: the dialogue box is located by looking for a light area, so the game background stays out. Words with low Tesseract confidence or no letters (box borders, the "continue" arrow) are dropped.
- **Free translation, no API key**: it tries Google Translate's `gtx` endpoint, then `clients5`, then [MyMemory](https://mymemory.translated.net/). It remembers the last one that worked and caches translations for the session.

## Known issues

- **"Translation unavailable"**: none of the free services responded (they tend to rate-limit with HTTP 429). Wait a while and try again.
- **Word-by-word translation has no context**: `Sie` may come out as "she" when in that sentence it means "you". The full-sentence translation is the reliable one.
- **Large albums**: walking the album takes about 2 s with ≈270 screenshots. If it grows a lot, delete old screenshots from the Switch.

## Contributing

Issues and pull requests are welcome. Open ideas:

- Test and document more language pairs.
- Export learned words to Anki.
- Crop profiles for other games.
- Word segmentation for languages without spaces.

To develop without the console, use [demo mode](#demo-mode-no-switch).

## License

[MIT](LICENSE).

> Fan project not affiliated with Nintendo, Game Freak or The Pokémon Company. "Pokémon" and "Nintendo Switch" are trademarks of their respective owners. The game images in this README's screenshots and demo belong to their owners and are shown only to illustrate how the tool works.
