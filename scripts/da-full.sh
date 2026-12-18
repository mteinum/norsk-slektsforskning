#!/bin/zsh
# da-full.sh KILDE-ID BILDENR UTFIL.jpg
set -eu
python3 "$0:h/arkivbilde.py" full "$1" "$2" "$3"
