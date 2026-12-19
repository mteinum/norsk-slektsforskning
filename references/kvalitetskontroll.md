# Kontroll av slektsdata

Kjør i slektsprosjektet. Alle verktøyene leser samme format. Standard er `kode/personer.py` med personlisten `P`. Filen kjøres i en midlertidig arbeidsmappe som beskytter mot utilsiktet HTML-eksport i prosjektet. Python-kode kan fortsatt lese og skrive filer. Bruk bare betrodd kode. For data fra andre kan du gi `--personer eksport.json` med en liste eller et objekt med `P`.

```bash
S="$HOME/.claude/skills/norsk-slektsforskning/scripts"
python3 "$S/kvalitetskontroll.py" --format json
python3 "$S/kronologikontroll.py"
python3 "$S/kildekonsistens.py" --streng
python3 "$S/beviskonsistens.py" --rapport vurdering.md --rapport fagfelle.json
```

H1 betyr første hendelse på personen. H-numre følger rekkefølgen i dataene. Returkode 1 betyr feil, eller ethvert funn med `--streng`. Returkode 2 betyr at inndata eller argumenter må rettes. Rundemålingens `slutt` tar også imot `--rapport` og legger kontrollene i JSON-feltet `kvalitet`. Den rapporterer faglige avvik uten å avbryte målingen. Kontrollene gjelder hele datasettet. Sammenlign med tidligere funn før du tilskriver et avvik den siste runden.

## Kronologi

Skriptet gjenbruker slektskontroll.py. Personen trenger `nr`. Bruk `liv` som «1830 – 1899», eventuelt `fodt`, `dod`, `dapt`, `begravet`, `far` og `mor` (lokale numre for foreldrene). Foreldrenumre i parentes i `foreldre` gjenkjennes når de følger anenummereringen. Angi eksplisitte numre ved anetap. Datoer kan være år, DD.MM.ÅÅÅÅ eller ÅÅÅÅ-MM-DD. Delvise og omtrentlige datoer sammenlignes med intervaller.

For hendelser brukes formen `[dato, tekst, kilde, url, merke]`. Kontroll av egne livshendelser bruker enkle innledninger som «Født», «Døpt» og «Døde». T-rader holdes utenfor datoutledningen. Verifiser alltid hvem friteksten gjelder. Alder i hele år kontrolleres ved eksakt fødselsdato og dødsrad med eksakt dato og «N år». Motstridende datoer gir avvik. Barn med samme mor og 1–209 dager mellom eksakte fødsler flagges for lesing. Samme dato alene utløser ingen advarsel.

## Kilder

For Digitalarkivets /view/-lenker sammenlignes boktype per kilde, skrevet bildenummer mot lenken og bildenummer per folio eller side og løpenummer. Ulike sidetall på et oppslag kan være riktige. Et likt kildefelt med løpe- eller bildenummer og flere URL-er bør kontrolleres.

Legg eventuelt til et siste objekt på hendelsen for å sammenligne ordrette lesninger av **samme felt på samme innførsel**. Bruk for eksempel `{"transkripsjon_id":"rad-7-felt-3","transkripsjon":"ordlyd"}`. Beskrivelsene av ulike personers roller sammenlignes ikke som sitater. To lesninger av samme bilde er fortsatt ett kildeopphav.

## Bevis

Gi samme presise påstand samme ID på tvers av gjeldende vurderinger. En vurderingsliste kan stå i `VURDERINGER` ved siden av `P` eller i en separat JSON-fil. ANETAP leses med ID som `ane-22-8` ved koblingen 22 til 8. Bevis og identitet er separate tall fra 0 til 4. Status er et eget tekstfelt.

```json
[{"id":"kobling-A","bevis":2,"identitet":3,"status":"mulig"}]
```

I en Markdown-rapport skal hver sammenlignbar vurdering stå på egen linje slik:

```markdown
<!-- vurdering {"id":"kobling-A","bevis":3,"identitet":3,"status":"sannsynlig"} -->
```

Eksemplene gir avvik på bevis og status. Identitetsgraden er lik. Bruk bare aktuelle vurderinger av samme spørsmål. Rapporter uten markører blir avvist. Vanlig rapportprosa tolkes ikke automatisk. En enkel tilleggssjekk sammenholder grader i personens hendelsestekst og `usikkert`. Slike treff krever alltid manuell vurdering.

Rapporten bruker lokale numre fremfor navn. Datoer og relasjoner kan likevel være personopplysninger. Vurder personvern før deling.
