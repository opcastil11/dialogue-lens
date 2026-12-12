#!/usr/bin/env python3
"""Ventana independiente: muestra palabras de la ultima captura en grande.
Vigila la carpeta capturas/, hace OCR y traduce por su cuenta."""

import os
import threading
import tkinter as tk
from tkinter import font as tkfont

from common import CAPTURES_DIR, GoogleTranslator, ocr_dialog, split_words


class BigWords:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Palabras - Ultima Captura")
        self.root.geometry("1000x600")
        self.root.configure(bg="#0f0f23")

        self.container = tk.Frame(self.root, bg="#0f0f23")
        self.container.pack(fill=tk.BOTH, expand=True, padx=30, pady=30)

        self.translator = GoogleTranslator()
        self.last_mtime = 0
        self.processing = False
        self.show_message("Esperando captura...")
        self.poll()

    def show_message(self, text):
        for child in self.container.winfo_children():
            child.destroy()
        tk.Label(self.container, text=text,
                 bg="#0f0f23", fg="#555555",
                 font=tkfont.Font(family="Helvetica", size=32)).pack(expand=True)

    def extract_and_translate(self, text):
        pairs = []
        for word in split_words(text):
            try:
                translation = self.translator.translate(word)
                if translation and translation.lower() != word.lower():
                    pairs.append((word, translation))
            except Exception:
                pass
        return pairs

    def update_words(self, pairs):
        for child in self.container.winfo_children():
            child.destroy()

        if not pairs:
            self.show_message("Sin palabras nuevas")
            return

        self.container.columnconfigure(0, weight=1)
        self.container.columnconfigure(1, weight=1)

        for i, (german, spanish) in enumerate(pairs):
            tk.Label(self.container, text=german, bg="#0f0f23", fg="#e94560",
                     font=tkfont.Font(family="Helvetica", size=36, weight="bold"),
                     anchor="e").grid(row=i, column=0, sticky="e", padx=(0, 20), pady=8)

            tk.Label(self.container, text=spanish, bg="#0f0f23", fg="#a0d0ff",
                     font=tkfont.Font(family="Helvetica", size=36),
                     anchor="w").grid(row=i, column=1, sticky="w", padx=(20, 0), pady=8)

    def get_latest_file(self):
        try:
            files = [f for f in os.listdir(CAPTURES_DIR) if f.endswith('.jpg')]
            if not files:
                return None
            files.sort()
            return files[-1]
        except OSError:
            return None

    def process_file(self, path, mtime):
        """Corre en thread aparte para no bloquear la UI."""
        try:
            text = ocr_dialog(path)
            if text:
                pairs = self.extract_and_translate(text)
                self.root.after(0, lambda: self.update_words(pairs))
            else:
                self.root.after(0, lambda: self.show_message("Sin texto detectado"))
            self.last_mtime = mtime
        except Exception:
            pass
        self.processing = False

    def poll(self):
        if not self.processing:
            latest = self.get_latest_file()
            if latest:
                path = os.path.join(CAPTURES_DIR, latest)
                try:
                    mtime = os.path.getmtime(path)
                    if mtime != self.last_mtime:
                        self.processing = True
                        threading.Thread(target=self.process_file,
                                         args=(path, mtime), daemon=True).start()
                except OSError:
                    pass
        self.root.after(1000, self.poll)

    def run(self):
        self.root.mainloop()


if __name__ == '__main__':
    BigWords().run()
