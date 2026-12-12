#!/usr/bin/env bash
# Copia en bucle el álbum de capturas de la Switch al PC vía FTP.
# Uso: SWITCH_HOST=192.168.1.50 ./sync_album.sh [carpeta_destino]
set -u

SWITCH_HOST="${SWITCH_HOST:?Define SWITCH_HOST con la IP de la Switch}"
SWITCH_PORT="${SWITCH_PORT:-5000}"
REMOTE_DIR="${REMOTE_DIR:-/Nintendo/Album/}"
LOCAL_DIR="${1:-$HOME/Switch_Capturas}"
MARKER="$(mktemp)"
trap 'rm -f "$MARKER"' EXIT

mkdir -p "$LOCAL_DIR"

echo "Sincronizando capturas de Switch ($SWITCH_HOST:$SWITCH_PORT) -> $LOCAL_DIR"
echo "Presiona Ctrl+C para detener"
echo ""

while true; do
    wget -q -r -nH -np --cut-dirs=2 -P "$LOCAL_DIR" \
        "ftp://$SWITCH_HOST:$SWITCH_PORT$REMOTE_DIR" \
        --no-clobber 2>/dev/null

    nuevas=$(find "$LOCAL_DIR" -type f -newer "$MARKER" 2>/dev/null | wc -l)
    if [ "$nuevas" -gt 0 ]; then
        echo "[$(date +%H:%M:%S)] $nuevas captura(s) nueva(s) descargada(s)"
    fi
    touch "$MARKER"

    sleep 5
done
