# Anetabell, anetap og motstridende påstander

Bruk dette til å erstatte en håndskrevet tabell i en bok. Kjør bare på betrodd Python-kode. Verktøyet kjører personfila og henter data fra `P`. Det krever ingen HTML-kapitler eller bibliografiregler.

## Minimalt eksempel

I et eksisterende prosjekt beholder du `P` og legger bare til de valgene som mangler. Alle eksemplene under er oppdiktede.

```python
P = [
    dict(nr=2, navn="Per Eksempel", liv="1831–1902", tabellstatus="sannsynlig"),
    dict(nr=4, navn="Ola Eksempel", liv="1801–1870"),
    dict(nr=5, navn="Eva Eksempel", liv="1812–1880"),
]
TABELL_NUMRE = [2, 4, 5]
ANETAP = [
    dict(ane=10, samme_som=4, bevis=1, identitet=2, status="mulig",
         grunnlag="Likt navn i to innførsler. Undersøk mulig navnebror."),
]
PASTANDER = [
    dict(nr=2, felt="født", verdi="1831", kilde="Telling A, side 5"),
    dict(nr=2, felt="født", verdi="1831-03-05", kilde="Dåpsbok B, side 12"),
]
```

`TABELL_NUMRE` bestemmer hvilke personer du har godkjent for tabellen. Bekreft manuelt at navn og levetid kan deles. Valgte personer merket `privat=True` eller `levende=True` avvises. For en vanlig person vises `tabellstatus` ordrett eller «Ikke vurdert». En endring i hendelsene endrer ikke automatisk personens `liv`. Kontroller dette feltet mot kildene.

Ved anetap kan én person ha flere plasser i treet. Oppgi én rad per ekstra plass. I eksemplet prøves påstanden om at faren til nr. 5 også er nr. 4. Vurder hver forelder separat. Målet skal være en registrert person. Tabellen viser en henvisning når både barnet og målet er valgt. Avkreftede koblinger vises ikke. Ingen aner slås sammen eller får høyere status av verktøyet.

Bruk statusene i [forskningsprotokollen](research-protocol.md) med små bokstaver. For «sannsynlig» kreves `opphav` med minst to forskjellige identifikatorer og ingen uavklart `motstrid`. Identifikatorene skal representere uavhengige opplysninger om akkurat dette slektsleddet. En fagfelle må vurdere uavhengigheten. For «dokumentert» kreves bevis 4 og identitet minst 3. Les originalen før du velger graden.

`PASTANDER` er valgfri. Bruk ett kildeutsagn per rad. For `far` og `mor` er verdi et registrert personnummer i anetavla. For `født`, `døpt`, `død`, `begravet` og `jordfestet` brukes ÅÅÅÅ, ÅÅÅÅ-MM eller ÅÅÅÅ-MM-DD. År og måned er intervaller. Ulike datoer for dåp og fødsel er tillatt. To uforenlige utsagn om samme felt gir kontrollvarsel med radnumre. Historiske kalenderdatoer må normaliseres før sammenligning. Fritekst tolkes ikke.

## Fra prosjektmappa

```sh
tabell="$HOME/.claude/skills/norsk-slektsforskning/assets/latex/anetabell.py"
python3 "$tabell" kode/personer.py
mkdir -p latex/generert
python3 "$tabell" kode/personer.py --skriv latex/generert/anetabell.tex
python3 "$tabell" kode/personer.py --sjekk latex/generert/anetabell.tex
```

Bruk `\usepackage{longtable}` i dokumenthodet og `\input{generert/anetabell}` i kapitlet. Kjør genereringen før hver bygging med stopp ved feil. Returkode 1 betyr avvik eller utdatert tabell. Returkode 2 betyr feil i data eller argumenter. Ta vare på kildene ved uenighet og avklar med fagfelle før publisering.

Den komplette bokmalen bruker automatisk den nye tabellen i `generert/aneliste.tex` når `TABELL_NUMRE` finnes. Kopier da også `anetabell.py` ved siden av `lag_latex.py`. Uten valget beholdes den opprinnelige listen med sidetall. Utvalget gjelder bare tabellen. Kontroller personsider, A3-tavle og fritekst separat før deling. Andre deler av den komplette bokmalen krever fortsatt prosjektets kapitler og kilderegler.
