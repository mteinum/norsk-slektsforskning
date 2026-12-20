# Kontroller henvisninger mot separat registrerte metadata

Før katalog og bildeoversikt fra arkivet separat fra påstandene i poster.
Lagre lokalt som forskning/register.json. Bruk bare betrodde registre og filstier.
Eksempelet har oppdiktede ID-er og mangler originalfil med vilje.

```json
{"katalog":{"12":{"boktype":"klokkerbok","signatur":"A",
 "bilder":{"4":{"trykt_side":"2","bilde_id":"abc"}}}},
 "poster":[{"kilde_id":"12","boktype":"klokkerbok","signatur":"A",
 "trykt_side":"2","bilde_id":"abc","visningsnummer":4,"manifest_indeks":3,
 "original_lest":false,"innførsel":"dåp-2-1","hendelse":"H1"}]}
```

```sh
python3 "$S/kildeverifisering.py" forskning/register.json --alle --offline
python3 "$S/kildeverifisering.py" forskning/register.json --kilde 12 --metadata
```

S er skillens scripts-mappe. Standard er lokal kontroll. --metadata leser én
offentlig visning og sjekker bilde-ID og sperretekst. Velg en fil eller kilde
med nøyaktig én post. Respekter pauser og tilgangsvilkår. Ved avslag stopper oppslaget.
Boktype, signatur og trykt side sammenlignes med lokal katalog også i nettmodus.

Oppgi fil (JPEG/PNG relativt til registeret) og sha256 fra kildecachen per post.
Legg eventuelt inn manifest fra nye-manifest.py som filsti under katalogens bok
når visningene har samme bilderekkefølge og ID-er. Regn indeks fra 0 og visning fra 1.
Legg kjente sperrebilders SHA-256 i toppfeltet plassholdere. Enkel formatkontroll
kan ikke avsløre alle skadde filer eller sperrebilder. Les originalen visuelt før
original_lest settes til true. Behold ulike datoer fra parallelle bøker og vurder
avskrift når hendelse er felles. Bruk stabil innførsel per post i boka på tvers
av personer. Utgangskoder er 0 uten avvik, 1 ved funn og 2 ved feil.
