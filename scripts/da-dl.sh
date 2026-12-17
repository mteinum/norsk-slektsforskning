#!/bin/zsh
# Henter skannede sider fra Digitalarkivet, én om gangen med pause.
# Bruk: da-dl.sh KILDE-ID FRA TIL [UTKATALOG]
# Lagrer UTKATALOG/KILDE/NNNN.jpg (maks 1800 px). Stopper ved 503/sperre.
set -u
SRC=$1; FROM=$2; TO=$3; OUT=${4:-./da-bilder}
D=$OUT/$SRC; mkdir -p $D
for n in $(seq $FROM $TO); do
  f=$D/$(printf %04d $n).jpg; [ -s $f ] && continue
  id=$(curl -s -A "Mozilla/5.0" "https://media.digitalarkivet.no/view/$SRC/$n" | grep -oE 'media.digitalarkivet.no/image/[0-9a-f-]+' | head -1)
  [ -z "$id" ] && { echo "sperret/ingen side ved $n – stopper. Vent noen minutter."; exit 1; }
  curl -s -A "Mozilla/5.0" "https://$id" -o $f.raw && sips -s format jpeg -Z 1800 $f.raw --out $f >/dev/null 2>&1; rm -f $f.raw
  sleep 6
done
echo "ferdig $SRC $FROM-$TO -> $D"
