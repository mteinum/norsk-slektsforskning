#!/bin/zsh
# Henter én side i full oppløsning (til utsnitt/transkripsjon).
# Bruk: da-full.sh KILDE-ID BILDENR UTFIL.jpg
id=$(curl -s -A "Mozilla/5.0" "https://media.digitalarkivet.no/view/$1/$2" | grep -oE 'media.digitalarkivet.no/image/[0-9a-f-]+' | head -1)
[ -z "$id" ] && { echo "fant ikke bilde (sperret?)"; exit 1; }
curl -s -A "Mozilla/5.0" "https://$id" -o "$3.raw" && sips -s format jpeg "$3.raw" --out "$3" >/dev/null && rm "$3.raw" && sips -g pixelWidth -g pixelHeight "$3" | tail -2
