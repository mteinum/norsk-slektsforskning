#!/bin/zsh
# Les en vernet NB-bok i NBs egen leser i en godkjent Chrome-fane: bla og ta skjermbilde.
# Henter ikke sidebilder fra bildetjenesten. Krever macOS, kanal «applescript» og TAB=<fane-id>.
# Bruk:
#   TAB=… nb-leser.sh aapne URN DIGITALSIDE   åpner oppslaget med denne digitale siden (1 = første bilde)
#   TAB=… nb-leser.sh neste | forrige         blar ett oppslag
#   TAB=… nb-leser.sh etikett                 skriver leserens sideetikett, f.eks. 214-215/597
#   TAB=… nb-leser.sh bilde UT.png            skjermbilde av Chrome-vinduet med fanen
set -eu
: "${TAB:?sett TAB=fane-id}"
her=${0:A:h}
js() { "$her/chrome-js.sh" "$1"; }
klikk() {
  js "(()=>{const b=[...document.querySelectorAll('button')].filter(x=>x.getAttribute('aria-label')==='$1');if(!b.length)return 'mangler knapp';b[b.length-1].click();return 'ok'})()"
}
etikett() { js "[...document.querySelectorAll('button')].map(x=>x.innerText.trim()).find(t=>/^\d+(-\d+)?\/\d+\$/.test(t))||''"; }
case "${1:-}" in
  aapne)
    urn=${2:?URN}; side=${3:?digital side}
    [[ $urn == URN:NBN:no-nb_* && $side == <-> && $side -ge 1 ]] || { print -u2 "Ugyldig URN eller side."; exit 2; }
    js "location.href='https://www.nb.no/items/$urn?page=$((side-1))';'ok'" >/dev/null
    sleep ${NB_PAUSE:-8}; etikett ;;
  neste) klikk "Neste side" >/dev/null; sleep ${NB_PAUSE:-5}; etikett ;;
  forrige) klikk "Forrige side" >/dev/null; sleep ${NB_PAUSE:-5}; etikett ;;
  etikett) etikett ;;
  bilde)
    ut=${2:?UT.png}
    # Lukk tillatelsesboksen, finn vinduet med fanen og legg det fremst.
    js "(()=>{const c=document.querySelector('button[aria-label=\"Steng tillatelse dialog\"]');if(c)c.click();return 'ok'})()" >/dev/null
    grenser=$(osascript - "$TAB" <<'AS'
on run argv
  set tid to item 1 of argv
  tell application "Google Chrome"
    repeat with w in windows
      repeat with t in tabs of w
        if (id of t as text) is tid then
          set index of w to 1
          activate
          set b to bounds of w
          return ((item 1 of b) as text) & " " & (item 2 of b) & " " & (item 3 of b) & " " & (item 4 of b)
        end if
      end repeat
    end repeat
    error "Valgt fane finnes ikke lenger."
  end tell
end run
AS
)
    skjerm=$(osascript -e 'tell application "Finder" to get item 3 of (get bounds of window of desktop)')
    sleep 1
    tmp=$(mktemp -t nbleser).png
    screencapture -x "$tmp"
    b=(${=grenser})
    bredde=$(magick identify -format '%w' "$tmp")
    # Skjermbildet kan ha dobbel oppløsning (Retina): regn skala fra skjermbredden.
    magick "$tmp" -crop "$(( (b[3]-b[1]) * bredde / skjerm ))x$(( (b[4]-b[2]) * bredde / skjerm ))+$(( b[1] * bredde / skjerm ))+$(( b[2] * bredde / skjerm ))" +repage "$ut"
    rm -f "$tmp"; print "$ut" ;;
  *) print -u2 "Bruk: TAB=… nb-leser.sh aapne URN SIDE | neste | forrige | etikett | bilde UT.png"; exit 2 ;;
esac
