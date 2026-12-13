#!/usr/bin/env python3
"""Versión de terminal: OCR en tiempo real de las capturas de la Switch vía FTP
(sin GUI ni traducción). Solo mira la carpeta del álbum con la fecha de hoy."""

import ftplib
import os
import time
from datetime import datetime

from common import (ALBUM_BASES, CAPTURES_DIR, SWITCH_HOST, SWITCH_PORT,
                    ensure_captures_dir, ocr_dialog, require_host)

def log(msg):
    now = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"  [{now}] {msg}", flush=True)

def try_list_and_download(remote_dir, last_file):
    ftp = ftplib.FTP()
    ftp.connect(SWITCH_HOST, SWITCH_PORT, timeout=3)
    ftp.login("anonymous", "")
    ftp.set_pasv(True)

    files = ftp.nlst(remote_dir)
    jpgs = sorted([f for f in files if f.lower().endswith('.jpg')])
    latest = jpgs[-1] if jpgs else None

    if not latest or os.path.basename(latest) == last_file:
        ftp.quit()
        return None, None, last_file

    bname = os.path.basename(latest)
    local_file = os.path.join(CAPTURES_DIR, bname)

    t0 = time.time()
    with open(local_file, 'wb') as f:
        ftp.retrbinary(f'RETR {latest}', f.write)
    t_dl = time.time() - t0

    try:
        ftp.quit()
    except Exception:
        pass

    fsize = os.path.getsize(local_file) / 1024
    log(f"Descargada en {t_dl:.2f}s ({fsize:.0f}KB)")
    return local_file, bname, bname

def main():
    require_host()
    ensure_captures_dir()
    print("=== Dialogue Lens (OCR) - Esperando capturas ===")
    print("Toma una captura en la Switch y el texto aparecerá aquí")
    print("Presiona Ctrl+C para detener")
    print()

    today = datetime.now().strftime("%Y/%m/%d")
    remote_dir = f"{ALBUM_BASES[0]}/{today}"
    last_file = None
    fails = 0

    while True:
        try:
            t0 = time.time()
            local_file, bname, last_file = try_list_and_download(remote_dir, last_file)
            t_total = time.time() - t0

            if local_file:
                text = ocr_dialog(local_file)
                if text:
                    print("─────────────────────────────────────")
                    print(f"  [{datetime.now().strftime('%H:%M:%S')}] {bname} ({t_total:.1f}s)")
                    print("─────────────────────────────────────")
                    print(text)
                    print(flush=True)
                else:
                    log(f"(sin texto) {bname}")
                fails = 0
                log("Descansando 10s para no saturar...")
                time.sleep(10)
            else:
                fails = 0
                time.sleep(1)

        except KeyboardInterrupt:
            break
        except Exception:
            fails += 1
            if fails == 1:
                log("servidor ocupado, esperando 3s...")
            time.sleep(3)

if __name__ == '__main__':
    main()
