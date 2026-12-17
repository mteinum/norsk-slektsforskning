#!/bin/zsh
# Bygger trykkutgaven (bok, A3-tavle, omslag) og skjermutgaven, og legger PDF-ene i ../rapporter.
set -e
cd "$(dirname "$0")"
python3 lag_latex.py
for f in bok tavle-a3 omslag hovedrapport; do
  latexmk -lualatex -interaction=nonstopmode -halt-on-error -silent $f.tex >/dev/null || { echo "Feil i $f.tex, se $f.log"; exit 1; }
done
R=../rapporter; mkdir -p $R/trykk
cp bok.pdf $R/trykk/innmat-A4.pdf
cp tavle-a3.pdf $R/trykk/utbrett-anetavle-A3.pdf
cp omslag.pdf $R/trykk/omslag-forside-A4.pdf
N=$(sed -n "s/^% filnavn: *//p" bok-oppsett.tex 2>/dev/null); cp hovedrapport.pdf $R/Anetavle${N:+-$N}.pdf
qpdf --empty --pages omslag.pdf bok.pdf tavle-a3.pdf -- $R/Bok-proeve-samlet.pdf
gs -q -dNOPAUSE -dBATCH -sDEVICE=pdfwrite -dCompatibilityLevel=1.6 -dPDFSETTINGS=/ebook -dColorImageResolution=150 -dGrayImageResolution=150 -sOutputFile=$R/Bok-proeve-epost.pdf $R/Bok-proeve-samlet.pdf
echo "Innmat: $(pdfinfo bok.pdf | awk '/^Pages/{print $2}') sider"
