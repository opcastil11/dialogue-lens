#!/usr/bin/env python3
"""Dialogue Lens: aprende idiomas jugando en la Nintendo Switch.
GUI que muestra las capturas con OCR del diálogo, traducción y vocabulario."""

import argparse
import ftplib
import os
import threading
import time
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageTk

from common import (ALBUM_BASES, CAPTURES_DIR, SOURCE_LANG, SWITCH_HOST,
                    SWITCH_PORT, TARGET_LANG, tr,
                    GoogleTranslator, ensure_captures_dir, load_known_words,
                    ocr_dialog, require_host, save_known_words, split_words)


class DialogueLens:
    def __init__(self, demo_dir=None, demo_interval=4.0):
        self.demo_dir = demo_dir
        self.demo_interval = demo_interval
        self.root = tk.Tk()
        self.root.title("Dialogue Lens")
        self.root.geometry("1280x720")
        self.root.configure(bg="#1a1a2e")

        self.translator = GoogleTranslator()
        self.known_words = load_known_words()
        self.gallery_items = []  # (thumbnail, german_text, spanish_text)
        self.gallery_images = []  # keep references
        self.running = True
        self.status_var = tk.StringVar(value=tr("connecting"))

        self.setup_ui()
        self.setup_big_window()
        self.start_ftp_thread()

    def setup_ui(self):
        # Fonts
        title_font = tkfont.Font(family="Helvetica", size=14, weight="bold")
        text_font = tkfont.Font(family="Helvetica", size=12)
        word_font = tkfont.Font(family="Courier", size=11)
        small_font = tkfont.Font(family="Helvetica", size=9)

        # Status bar
        status_bar = tk.Frame(self.root, bg="#16213e", height=30)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Label(status_bar, textvariable=self.status_var, bg="#16213e",
                 fg="#a0a0a0", font=small_font, anchor="w").pack(fill=tk.X, padx=10)

        # Main container
        main = tk.Frame(self.root, bg="#1a1a2e")
        main.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left: Gallery
        left = tk.Frame(main, bg="#16213e", width=180)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        left.pack_propagate(False)
        tk.Label(left, text=tr("gallery"), bg="#16213e", fg="#e0e0e0",
                 font=title_font).pack(pady=5)
        self.gallery_frame = tk.Frame(left, bg="#16213e")
        self.gallery_frame.pack(fill=tk.BOTH, expand=True)
        # Canvas + scrollbar for gallery
        self.gallery_canvas = tk.Canvas(self.gallery_frame, bg="#16213e",
                                         highlightthickness=0, width=170)
        self.gallery_scrollbar = tk.Scrollbar(self.gallery_frame, orient="vertical",
                                               command=self.gallery_canvas.yview)
        self.gallery_inner = tk.Frame(self.gallery_canvas, bg="#16213e")
        self.gallery_inner.bind("<Configure>",
            lambda e: self.gallery_canvas.configure(scrollregion=self.gallery_canvas.bbox("all")))
        self.gallery_canvas_window = self.gallery_canvas.create_window((0, 0), window=self.gallery_inner, anchor="nw")
        self.gallery_canvas.configure(yscrollcommand=self.gallery_scrollbar.set)
        self.gallery_canvas.bind("<Configure>",
            lambda e: self.gallery_canvas.itemconfig(self.gallery_canvas_window, width=e.width))
        self.gallery_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.gallery_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        # Mousewheel scroll galeria
        self.gallery_canvas.bind("<Enter>", lambda e: self._bind_mousewheel(self.gallery_canvas))
        self.gallery_canvas.bind("<Leave>", lambda e: self._unbind_mousewheel())

        # Right: Word list
        right = tk.Frame(main, bg="#16213e", width=280)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        right.pack_propagate(False)
        tk.Label(right, text=tr("new_words"), bg="#16213e", fg="#e0e0e0",
                 font=title_font).pack(pady=5)
        btn_frame = tk.Frame(right, bg="#16213e")
        btn_frame.pack(fill=tk.X, padx=5, pady=(0, 5))
        tk.Button(btn_frame, text=tr("show_known"), bg="#0f3460", fg="white",
                  font=small_font, command=self.show_known_words, relief="flat",
                  cursor="hand2").pack(side=tk.LEFT)
        tk.Button(btn_frame, text=tr("clear"), bg="#e94560", fg="white",
                  font=small_font, command=self.clear_known_words, relief="flat",
                  cursor="hand2").pack(side=tk.RIGHT)
        self.words_frame = tk.Frame(right, bg="#16213e")
        self.words_frame.pack(fill=tk.BOTH, expand=True, padx=5)
        # Canvas + scrollbar for words
        self.words_canvas = tk.Canvas(self.words_frame, bg="#16213e",
                                       highlightthickness=0)
        self.words_scrollbar = tk.Scrollbar(self.words_frame, orient="vertical",
                                             command=self.words_canvas.yview)
        self.words_inner = tk.Frame(self.words_canvas, bg="#16213e")
        self.words_inner.bind("<Configure>",
            lambda e: self.words_canvas.configure(scrollregion=self.words_canvas.bbox("all")))
        self.words_canvas_window = self.words_canvas.create_window((0, 0), window=self.words_inner, anchor="nw")
        self.words_canvas.configure(yscrollcommand=self.words_scrollbar.set)
        self.words_canvas.bind("<Configure>",
            lambda e: self.words_canvas.itemconfig(self.words_canvas_window, width=e.width))
        self.words_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.words_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        # Mousewheel scroll palabras
        self.words_canvas.bind("<Enter>", lambda e: self._bind_mousewheel(self.words_canvas))
        self.words_canvas.bind("<Leave>", lambda e: self._unbind_mousewheel())

        # Center: Screenshot + text
        center = tk.Frame(main, bg="#1a1a2e")
        center.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Screenshot
        self.img_label = tk.Label(center, bg="#0f0f23", text=tr("waiting"),
                                   fg="#555555", font=title_font)
        self.img_label.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

        # Text area - expandible, sin altura fija
        text_frame = tk.Frame(center, bg="#16213e")
        text_frame.pack(fill=tk.X, pady=(0, 2))

        # DE row
        de_row = tk.Frame(text_frame, bg="#16213e")
        de_row.pack(fill=tk.X, padx=5, pady=(8, 2))
        tk.Label(de_row, text=f" {SOURCE_LANG.upper()} ", bg="#e94560", fg="white",
                 font=small_font).pack(side=tk.LEFT, padx=(0, 8))
        self.german_label = tk.Label(de_row, text="", bg="#16213e", fg="#ffffff",
                                      font=text_font, wraplength=600, justify="left", anchor="w")
        self.german_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # ES row
        es_row = tk.Frame(text_frame, bg="#16213e")
        es_row.pack(fill=tk.X, padx=5, pady=(2, 8))
        tk.Label(es_row, text=f" {TARGET_LANG.upper()} ", bg="#0f3460", fg="white",
                 font=small_font).pack(side=tk.LEFT, padx=(0, 8))
        self.spanish_label = tk.Label(es_row, text="", bg="#16213e", fg="#a0d0ff",
                                       font=text_font, wraplength=600, justify="left", anchor="w")
        self.spanish_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def setup_big_window(self):
        """Segunda ventana: palabras de la ultima captura en grande, pantalla completa."""
        self.big_win = tk.Toplevel(self.root)
        self.big_win.title(tr("big_title"))
        self.big_win.configure(bg="#0f0f23")
        self.big_win.attributes("-fullscreen", True)
        self.big_win.bind("<Escape>", lambda e: self.big_win.withdraw())
        self.big_win.protocol("WM_DELETE_WINDOW", self.big_win.withdraw)
        self.big_container = tk.Frame(self.big_win, bg="#0f0f23")
        self.big_container.pack(fill=tk.BOTH, expand=True)
        tk.Label(self.big_container, text=tr("waiting"),
                 bg="#0f0f23", fg="#555555",
                 font=tkfont.Font(family="Helvetica", size=32)).pack(expand=True)

    def update_big_window(self, pairs, german_full="", spanish_full=""):
        """Reemplazar contenido de la ventana grande con texto y palabras."""
        for child in self.big_container.winfo_children():
            child.destroy()
        if not pairs and not german_full:
            tk.Label(self.big_container, text=tr("no_new_words"),
                     bg="#0f0f23", fg="#555555",
                     font=tkfont.Font(family="Helvetica", size=32)).pack(expand=True)
            return
        self.big_win.deiconify()

        # Texto completo arriba
        if german_full:
            text_frame = tk.Frame(self.big_container, bg="#16213e")
            text_frame.pack(fill=tk.X, padx=20, pady=(10, 5))
            tk.Label(text_frame, text=german_full.replace('\n', ' '),
                     bg="#16213e", fg="#ffffff",
                     font=tkfont.Font(family="Helvetica", size=22),
                     wraplength=900, justify="center").pack(padx=15, pady=(12, 4))
            if spanish_full:
                tk.Label(text_frame, text=spanish_full,
                         bg="#16213e", fg="#a0d0ff",
                         font=tkfont.Font(family="Helvetica", size=20),
                         wraplength=900, justify="center").pack(padx=15, pady=(4, 12))

        # Separador
        if pairs and german_full:
            tk.Frame(self.big_container, bg="#333355", height=2).pack(
                fill=tk.X, padx=40, pady=10)

        # Palabras en grid
        if pairs:
            words_frame = tk.Frame(self.big_container, bg="#0f0f23")
            words_frame.pack(fill=tk.BOTH, expand=True)
            words_frame.columnconfigure(0, weight=1)
            words_frame.columnconfigure(1, weight=1)
            screen_h = self.big_win.winfo_screenheight()
            font_size = max(20, min(60, (screen_h - 200) // (len(pairs) * 2)))
            for i, (de, es) in enumerate(pairs):
                words_frame.rowconfigure(i, weight=1)
                tk.Label(words_frame, text=de, bg="#0f0f23", fg="#e94560",
                         font=tkfont.Font(family="Helvetica", size=font_size, weight="bold"),
                         anchor="e").grid(row=i, column=0, sticky="nse", padx=(0, 20))
                tk.Label(words_frame, text=es, bg="#0f0f23", fg="#a0d0ff",
                         font=tkfont.Font(family="Helvetica", size=font_size),
                         anchor="w").grid(row=i, column=1, sticky="nsw", padx=(20, 0))

    def _bind_mousewheel(self, canvas):
        self.root.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-3, "units"))
        self.root.bind_all("<Button-5>", lambda e: canvas.yview_scroll(3, "units"))

    def _unbind_mousewheel(self):
        self.root.unbind_all("<Button-4>")
        self.root.unbind_all("<Button-5>")

    def add_word(self, german, spanish):
        """Agregar palabra al panel derecho (nuevas arriba)."""
        existing = self.words_inner.winfo_children()
        word_frame = tk.Frame(self.words_inner, bg="#1a1a2e", pady=2)
        if existing:
            word_frame.pack(fill=tk.X, pady=1, before=existing[0])
        else:
            word_frame.pack(fill=tk.X, pady=1)

        row = tk.Frame(word_frame, bg="#1a1a2e")
        row.pack(fill=tk.X, padx=5)

        de_label = tk.Label(row, text=german, bg="#1a1a2e", fg="#e94560",
                            font=tkfont.Font(family="Helvetica", size=11, weight="bold"),
                            anchor="w")
        de_label.pack(side=tk.LEFT)

        tk.Label(row, text=" → ", bg="#1a1a2e", fg="#555555").pack(side=tk.LEFT)

        es_label = tk.Label(row, text=spanish, bg="#1a1a2e", fg="#a0d0ff",
                            font=tkfont.Font(family="Helvetica", size=10),
                            anchor="w")
        es_label.pack(side=tk.LEFT)

        # Click para marcar como "aprendida"
        def mark_known(event=None):
            self.known_words.add(german.lower())
            save_known_words(self.known_words)
            word_frame.destroy()
        for widget in [de_label, es_label, row, word_frame]:
            widget.bind("<Button-1>", mark_known)
            widget.configure(cursor="hand2")

        # Scroll al tope
        self.words_canvas.yview_moveto(0)

    def show_known_words(self):
        """Ventana con palabras aprendidas."""
        win = tk.Toplevel(self.root)
        win.title(tr("known_title"))
        win.geometry("400x500")
        win.configure(bg="#1a1a2e")

        tk.Label(win, text=tr("known_count", n=len(self.known_words)),
                 bg="#1a1a2e", fg="#e0e0e0",
                 font=tkfont.Font(family="Helvetica", size=14, weight="bold")).pack(pady=10)

        text = tk.Text(win, bg="#16213e", fg="#a0d0ff",
                       font=tkfont.Font(family="Helvetica", size=11),
                       wrap=tk.WORD, relief="flat")
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        for word in sorted(self.known_words):
            if word.strip():
                text.insert(tk.END, f"{word}\n")
        text.configure(state=tk.DISABLED)

    def clear_known_words(self):
        """Resetear palabras conocidas."""
        self.known_words = set()
        save_known_words(self.known_words)
        # Limpiar panel
        for child in self.words_inner.winfo_children():
            child.destroy()

    def add_gallery_thumb(self, image_path, german_text):
        """Agregar thumbnail a la galeria."""
        try:
            img = Image.open(image_path)
            img.thumbnail((160, 90))
            photo = ImageTk.PhotoImage(img)
            self.gallery_images.append(photo)  # keep reference

            frame = tk.Frame(self.gallery_inner, bg="#1a1a2e", pady=2)
            frame.pack(fill=tk.X, pady=2, padx=5)

            label = tk.Label(frame, image=photo, bg="#1a1a2e")
            label.pack()

            # Click to show this image
            def show_image(path=image_path, text=german_text):
                self.display_screenshot(path, text)
            label.bind("<Button-1>", lambda e: show_image())
        except Exception:
            pass

    def display_screenshot(self, image_path, german_text=None):
        """Mostrar screenshot en el panel central."""
        try:
            img = Image.open(image_path)
            # Scale to fit
            w = self.img_label.winfo_width() or 780
            h = self.img_label.winfo_height() or 450
            img.thumbnail((w, h))
            photo = ImageTk.PhotoImage(img)
            self.img_label.configure(image=photo, text="")
            self.img_label.image = photo

            if german_text:
                self.german_label.configure(text=german_text)
                spanish_full = ""
                try:
                    spanish_full = self.translator.translate(german_text)
                    self.spanish_label.configure(text=spanish_full)
                except Exception:
                    self.spanish_label.configure(text=tr("no_translation"))

                # Extraer palabras nuevas
                self.extract_new_words(german_text, spanish_full)
        except Exception:
            pass

    def extract_new_words(self, text, spanish_full=""):
        """Extraer palabras y traducir las desconocidas."""
        words = split_words(text)

        # Filtrar conocidas y ya mostradas
        new_words = []
        for w in words:
            if w.lower() not in self.known_words:
                new_words.append(w)
                self.known_words.add(w.lower())

        # Traducir nuevas
        big_pairs = []
        for word in new_words:
            try:
                translation = self.translator.translate(word)
                if translation and translation.lower() != word.lower():
                    self.add_word(word, translation)
                    big_pairs.append((word, translation))
            except Exception:
                pass

        self.update_big_window(big_pairs, text, spanish_full)
        save_known_words(self.known_words)

    def ftp_download(self, remote_path, local_path):
        """Descargar archivo en una conexion separada."""
        ftp = ftplib.FTP()
        ftp.connect(SWITCH_HOST, SWITCH_PORT, timeout=5)
        ftp.login("anonymous", "")
        ftp.set_pasv(True)
        with open(local_path, 'wb') as f:
            ftp.retrbinary(f'RETR {remote_path}', f.write)
        try:
            ftp.quit()
        except Exception:
            pass

    def album_files(self, ftp):
        """Todas las capturas .jpg del album (emuMMC y sysMMC)."""
        out = set()
        def walk(d, depth):
            for l in ftp.sendcmd(f'STAT {d}').split('\n'):
                l = l.strip()
                if not l or l.startswith('213'):
                    continue
                n = l.split()[-1]
                if l.startswith('d') and depth < 3:
                    walk(f"{d}/{n}", depth + 1)
                elif depth == 3 and n.lower().endswith('.jpg'):
                    out.add(f"{d}/{n}")
        for base in ALBUM_BASES:
            try:
                walk(base, 0)
            except ftplib.error_perm:
                pass
        return out

    def ftp_poll(self):
        """Polling al FTP de la Switch. Detecta archivos nuevos en cualquier
        carpeta (el reloj de la Switch puede estar mal)."""
        poll_ftp = None
        seen = None

        while self.running:
            try:
                if poll_ftp is None:
                    poll_ftp = ftplib.FTP()
                    poll_ftp.connect(SWITCH_HOST, SWITCH_PORT, timeout=5)
                    poll_ftp.login("anonymous", "")
                    self.root.after(0, lambda: self.status_var.set(tr("connected")))

                files = self.album_files(poll_ftp)
                if seen is None:
                    seen = files
                new = sorted(files - seen)

                for remote_path in new:
                    bname = os.path.basename(remote_path)
                    local_file = os.path.join(CAPTURES_DIR, bname)
                    self.root.after(0, lambda b=bname: self.status_var.set(
                        tr("downloading", name=b)))
                    self.ftp_download(remote_path, local_file)
                    seen.add(remote_path)
                    text = ocr_dialog(local_file)
                    self.root.after(0, lambda p=local_file, t=text: self._on_new_capture(p, t))
                    self.root.after(0, lambda b=bname: self.status_var.set(
                        tr("capture", name=b)))

                if not new:
                    self.root.after(0, lambda n=len(files): self.status_var.set(
                        tr("waiting_album", n=n)))

                time.sleep(1)

            except KeyboardInterrupt:
                break
            except Exception:
                poll_ftp = None
                self.root.after(0, lambda: self.status_var.set(tr("reconnecting")))
                time.sleep(1)

    def _on_new_capture(self, image_path, german_text):
        """Callback cuando llega nueva captura."""
        if german_text:
            self.display_screenshot(image_path, german_text)
            self.add_gallery_thumb(image_path, german_text)
        else:
            self.display_screenshot(image_path)
            self.add_gallery_thumb(image_path, "")

    def demo_poll(self):
        """Modo demo: procesa las .jpg de una carpeta local, sin Switch."""
        images = sorted(os.path.join(self.demo_dir, f)
                        for f in os.listdir(self.demo_dir)
                        if f.lower().endswith('.jpg'))
        self.root.after(0, lambda: self.status_var.set(
            tr("demo", n=len(images), path=self.demo_dir)))
        for path in images:
            if not self.running:
                break
            text = ocr_dialog(path)
            self.root.after(0, lambda p=path, t=text: self._on_new_capture(p, t))
            time.sleep(self.demo_interval)

    def start_ftp_thread(self):
        target = self.demo_poll if self.demo_dir else self.ftp_poll
        thread = threading.Thread(target=target, daemon=True)
        thread.start()

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    def on_close(self):
        self.running = False
        self.root.destroy()

def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--demo", metavar="CARPETA",
                   help="procesar capturas .jpg de una carpeta local en vez de la Switch")
    p.add_argument("--interval", type=float, default=4.0,
                   help="segundos entre capturas en modo demo (por defecto: 4)")
    return p.parse_args()


if __name__ == '__main__':
    args = parse_args()
    if not args.demo:
        require_host()
    ensure_captures_dir()
    app = DialogueLens(demo_dir=args.demo, demo_interval=args.interval)
    app.run()
