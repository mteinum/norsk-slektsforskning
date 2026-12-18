#!/bin/zsh
# nye-img.sh MANIFEST.json INDEKS BREDDE UT.jpg (indeks fra null)
set -eu
python3 "$0:h/arkivbilde.py" ny "$1" "$2" "$4" "$3"
sleep 3
