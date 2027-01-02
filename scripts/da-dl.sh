#!/bin/zsh
# Henter skannede sider fra Digitalarkivet, én om gangen med pause.
# Bruk: da-dl.sh KILDE-ID FRA TIL [UTKATALOG]
# Lagrer UTKATALOG/KILDE/NNNN.jpg (maks 1800 px). Stopper ved feil eller to like bilder.
set -u
SRC=$1; FROM=$2; TO=$3; OUT=${4:-./da-bilder}
D=$OUT/$SRC; mkdir -p $D
set -e
prev=""
for n in $(seq "$FROM" "$TO"); do
  f="$D/$(printf %04d "$n").jpg"
  if [[ ! -s "$f" || -n "${SLEKT_KILDECACHE:-}" ]]; then
    python3 "$0:h/arkivbilde.py" liten "$SRC" "$n" "$f" "" "$prev"
    sleep 6
  fi
  prev="$f"
done
