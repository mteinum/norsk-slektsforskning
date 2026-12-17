#!/bin/zsh
# Hent bilde nr I (0-basert) fra en nye-manifest-json.  Bruk: nye-img.sh MANIFEST.json I BREDDE UT.jpg
u=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['images'][int(sys.argv[2])])" "$1" "$2")
curl -s -A "Mozilla/5.0" "$u/full/$3,/0/default.jpg" -o "$4"; sleep 3
