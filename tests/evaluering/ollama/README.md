# Hvor kan Ollama avlaste slektsforskningen?

**Forslag 24. desember 2026** · Prøv Tesseract med norsk språkfil på trykt tekst. La Gemma 4 12B foreslå navn og dato i korte avisutdrag, og bruk navnefeltet til å prioritere lesekøen. For gotisk håndskrift ga Opus 5.6 den beste sammenhengende avskriften i forsøket. GPT-6.2-Sol traff flest korte felt. Behold kildekontroll, identitet og konklusjoner hos forskeren og dagens fagagenter.

Dette er et avgrenset forsøk på en Mac med M3 Pro, 36 GB fellesminne, 18 GPU-kjerner og Ollama 0.40.11. Testene bruker oppdiktede personer, repoets metodeveiledninger og historiske håndskriftprøver fra et offentlig kurshefte. De endrer ingen forskningsdata og inngår ikke i vanlig testkjøring. Sammenligningen med skymodeller gjelder bare håndskriften.

## Samlet modelloversikt

**Gotisk håndskrift, 24. desember 2026** · Vi testet ti skymodeller, to lokale språkmodeller og Tesseract med norsk språkfil som OCR-referanse. [Last ned målingene som CSV](modelloversikt.csv).

**Dåpen alene** gir det mest sammenlignbare resultatet. Alle fikk samme bilde fra Surnadal i 1755 med 197 bokstaver og sifre og seks utvalgte fornavn. Tabellen er sortert etter stigende tegnfeilrate på dette ene bildet. Lavere er bedre. Fornavn teller ved ordrett treff i riktig utsnitt.

**Sju utdrag og tolv småfelt** ble sendt i to grupper til skymodellene. Lokalt ble hvert bilde lest for seg, med direkte instruks for Qwen og Gemma. Dåpsbildet inngår også i de sju utdragene. Resultatene skal derfor ikke summeres. «Tomme svar» betyr at modellen leverte sju tomme strenger. «Avsto» betyr at modellen sa den ikke kunne lese dåpen sikkert.

| Modell | Drift | Tegnfeil i dåp | Fornavn i dåp | Tegnfeil i sju utdrag | Fornavn i utdrag | Datouttrykk i utdrag | Riktige småfelt | Fornavn i småfelt |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Opus 5.6 | Sky | 8,1 % | 6/6 | 5,1 % | 17/21 | 1/3 | 9/12 | 9/9 |
| GPT-6.2-Sol | Sky | 14,2 % | 4/6 | 14,1 % | 15/21 | 2/3 | 10/12 | 9/9 |
| GPT-6.3-Astra | Sky | 17,3 % | 4/6 | 25,0 % | 11/21 | 1/3 | 7/12 | 7/9 |
| GPT-6.1-Terra | Sky | 21,8 % | 4/6 | Tomme svar | 0/21 | 0/3 | 4/12 | 6/9 |
| GPT-6.2-Astra | Sky | 23,9 % | 4/6 | 36,2 % | 6/21 | 0/3 | 8/12 | 8/9 |
| GPT-6-Astra | Sky | 36,5 % | 4/6 | Tomme svar | 0/21 | 0/3 | 6/12 | 7/9 |
| GPT-6.1-Sol | Sky | 44,2 % | 2/6 | Tomme svar | 0/21 | 0/3 | 5/12 | 6/9 |
| Qwen 3.5 4B | Lokal | 50,8 % | 2/6 | 57,6 % | 6/21 | 0/3 | 2/12 | 4/9 |
| GPT-5.6-Luna | Sky | 58,9 % | 1/6 | Tomme svar | 0/21 | 0/3 | 1/12 | 3/9 |
| GPT-6-Luna | Sky | 73,6 % | 0/6 | 98,1 % | 0/21 | 0/3 | 0/12 | 1/9 |
| Tesseract norsk (OCR) | Lokal | 87,8 % | 0/6 | 84,6 % | 0/21 | 0/3 | 0/12 | 0/9 |
| Gemma 4 12B | Lokal | 94,4 % | 0/6 | 168,6 % | 1/21 | 0/3 | 3/12 | 5/9 |
| GPT-6-Sol | Sky | Avsto | – | Tomme svar | 0/21 | 0/3 | 4/12 | 4/9 |

De øvrige lokale modellene var **Qwen 3.5 0.8B**, som ble prøvd på avistekst og trykte bilder, og **Qwen3 Embedding 0.6B**, som ble brukt til søk. Ingen av dem inngikk i håndskriftstesten. Se [testgrunnlag og feilkilder](#gotisk-håndskrift) og [kontroll med samme bildegrupper](#codex-og-claude-code).

## Foreslått pilot med aviser

1. Bruk treff fra [nb-avis-periode.py](../../../scripts/nb-avis-periode.py). Hent noen linjer rundt hvert aktuelt treff med [nb-alto-rundt.py](../../../scripts/nb-alto-rundt.py) der tilgangen tillater det. Bruk norsk OCR når du bare har et lovlig lokalt bilde av trykt tekst.
2. Be Gemma 4 12B hente ut navn og dødsdato med instruksen i [utdrag.py](utdrag.py). Behold originaltekst, søkeord, avis, dato, side-URN og koordinater lokalt. Hold avisens utgivelsesdato adskilt fra hendelsesdatoen.
3. Legg utdrag med navneforslag først i lesekøen. Kontroller at teksten faktisk bekrefter dødsfallet, og les datoen i kilden før registrering. Behold resten søkbart med status «uavklart». Et avslag fra modellen kan aldri alene gi status «gjennomgått uten treff».
4. Gi fagagenten et kort utdrag med kildehenvisning, deretter selve bildeutsnittet når det trengs. Ikke legg hele trefflisten og alle modellutskriftene inn i hovedsamtalen. Det begrenser mengden tekst som leses på nytt i hver runde. Se [tidligere målinger](../../../references/costs-and-token-usage.md#6b-hvorfor-forskningslederen-hovedøkta-koster-mest).
5. Prøv først på 100 tidligere vurderte, tillatte avisutdrag. Skjul fasiten og sammenlign med dagens arbeidsmåte på de samme oppslagene. Mål oversette treff, lesetid, antall bilder og faktisk skybruk inkludert etterkontroll. Behold dagens kontrollrutine gjennom piloten.

## Resultater

### Sortering av avisutdrag

[Utviklingssettet](avis.json) og [kontrollsettet](kontroll.json) har hver 12 dødsmeldinger og 12 andre tekster. Kontrollsettet inneholder flere omskrivninger, eldre norsk og tvetydige meldinger. Hver tekst ble behandlet for seg uten fasit. I første forsøk skulle modellen svare ja eller nei på om teksten meldte om et nytt dødsfall hos en navngitt person.

| Metode | Funnet i første sett | Feiltreff | Funnet i kontrollsettet | Feiltreff | Median per kontrolltekst |
| --- | ---: | ---: | ---: | ---: | ---: |
| Enkelt regulært uttrykk | 12/12 | 5 | 5/12 | 7 | – |
| Qwen 3.5 0.8B | 2/12 | 0 | 2/12 | 2 | 0,14 s |
| Qwen 3.5 4B | 12/12 | 2 | 10/12 | 4 | 0,42 s |
| Gemma 4 12B | 4/12 | 0 | 6/12 | 0 | 0,46 s |

I kontrollsettet prioriterte 4B 14 av 24 utdrag. Disse utgjorde 941 av 1 571 tegn. Til første gjennomgang ville det gitt **40 % mindre kildetekst**, før metadata. To reelle treff ble liggende i resten, «satte … Livet til» og «sovna inn». Ordsøket fanget heller ikke opp disse. Tallene gir ingen måling av spart skyregning eller abonnementsbruk.

### Sortering ved å hente ut navn og dato

I andre forsøk ba vi om navn og dødsdato. Et utfylt navnefelt prioriterte utdraget. Vi målte også om navnet var ordrett uten tittel, og om begge feltene var korrekte. Manglende dato og relative tidsuttrykk som «i går» skulle gi tomt datofelt. «5. ds.» ble behandlet som en oppgitt dag i måneden og skulle kopieres ordrett. Vi supplerte kontrollsettet med feltfasit før denne prøven og beholdt samme tekster og ja/nei-fasit.

| Modell og sett | Funnet | Feiltreff | Riktig navn | Begge felt riktige | Median per tekst |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen 3.5 4B, første | 9/12 | 0 | 9/12 | 8/12 | 0,65 s |
| Qwen 3.5 4B, kontroll | 7/12 | 0 | 6/12 | 1/12 | 0,60 s |
| Gemma 4 12B, første | 11/12 | 0 | 11/12 | 9/12 | 0,79 s |
| Gemma 4 12B, kontroll | 12/12 | 1 | 12/12 | 8/12 | 0,84 s |

**Gemma fant 23 av 24 dødsmeldinger med feltuttrekk og 10 av 24 med ja/nei-spørsmålet.** Både instruksen og svarformatet var forskjellige. På 42 sekunder prioriterte feltuttrekket 24 av 48 tekster med 1 714 av 3 325 tegn. Det gir 48 % mindre tekst til første gjennomgang på dette utvalget. Andelen dødsmeldinger i virkelige avistreff kan være en helt annen.

Gemma overså dødsannonsen til Ole Næss og tok med en rettelse som endte med «Petter Nes lever». Modellen fylte også inn en datolinje og fem relative tidsuttrykk. Bare 17 av de 24 dødsmeldingene fikk begge felt riktige. Qwen 4B la blant annet til «1945-06-28» i et utdrag uten dato. Qwen 0.8B klarte tre feltpar på første sett. [Ollamas JSON-skjema](https://docs.ollama.com/capabilities/structured-outputs) styrer formen på svaret. Innholdet må kontrolleres separat.

### Lesing av trykt tekst

[Tesseract](https://github.com/tesseract-ocr/tesseract) er et program for optisk tegngjenkjenning (OCR). Det gjør tekst i et bilde om til søkbar tekst. Vi kjørte samme program med to [språkvalg](https://tesseract-ocr.github.io/tessdoc/Data-Files-in-different-versions.html), norsk (`-l nor`) og engelsk (`-l eng`).

Testen brukte åtte rene bilder med Times New Roman, 632 tegn til sammen. Linjeskift og mellomrom ble normalisert. Tegnfeil er summen av enkelttegn som må settes inn, fjernes eller byttes for å få fasiten.

| Metode | Helt riktige bilder | Tegnfeil | Median per bilde |
| --- | ---: | ---: | ---: |
| Tesseract 5.5.6 med [norsk språkfil](https://github.com/tesseract-ocr/tessdata_fast/blob/main/nor.traineddata) | 8/8 | 0 | 0,08 s |
| Tesseract med engelsk språkfil | 0/8 | 25 | 0,07 s |
| Qwen 3.5 0.8B | 6/8 | 3 | 0,50 s |
| Qwen 3.5 4B | 7/8 | 1 | 1,04 s |
| Gemma 4 12B | 6/8 | 4 | 1,67 s |

Qwen 4B moderniserte «Dødsannonce» til «Dødsannonse». En ny kjøring ga samme feil og median 1,52 s. Gemma endret blant annet «syster» til «søster» og «gjekk» til «gikk». Tesseract med norsk språkfil leste igjen alle 632 tegn riktig under Gemma-testen med median 0,09 s.

[arkivsvar.py](../../../scripts/arkivsvar.py) støtter allerede `--ocr nor` og prosjektets lokale språkfil. [linjeutsnitt.py](../../../scripts/linjeutsnitt.py) bruker Tesseracts standardspråk. Et valgfritt språkvalg der er en liten, konkret forbedring å prøve. Slitt trykk og fraktur er ikke testet.

### Gotisk håndskrift

**Ingen av de tre lokale metodene ga en pålitelig avskrift.** Vi brukte sju utsnitt fra Jonny Lyngstads [Fra gotisk skrift til forståelig norsk, del 3](https://admin.slektogdata.no/sites/default/files/2021-04/Fra%20gotisk%20skrift%20til%20forst%C3%A5elig%20norsk%20-%20del%203.pdf) (Slekt og Data, 2021). Lysbildene 15, 17–20 og 23 viser tollregnskap og skifter fra Nordmøre, dåp i Surnadal i 1755 og trolovelse og dåp i Tingvoll i 1746. Kursavskriftene er sammenligningsgrunnlaget. Vi har ikke kontrollert dem mot arkivoriginalene. Resultatene sier lite om andre skrivere og bedre skanninger.

[Testprogrammet](gotisk.py) hentet ut bildene uten lysbildenes merknader. Hver forespørsel til lokal Ollama inneholdt ett bilde og instruksen, uten tittel, fasit, navn eller svaralternativer. Først ba vi modellene merke usikre ord med `[?]` (forsiktig). Så prøvde vi en kortere instruks uten dette kravet (direkte).

| Metode | Tegnfeilrate | Fornavn | Datouttrykk | Avkortede svar | Median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tesseract norsk | 84,6 % | 0/21 | 0/3 | – | 0,08 s |
| Qwen 3.5 4B, forsiktig | 58,1 % | 6/21 | 0/3 | 0/7 | 3,62 s |
| Qwen 3.5 4B, direkte | 57,6 % | 6/21 | 0/3 | 0/7 | 3,57 s |
| Gemma 4 12B, forsiktig | 96,0 % | 0/21 | 0/3 | 7/7 | 10,80 s |
| Gemma 4 12B, direkte | 168,6 % | 1/21 | 0/3 | 4/7 | 11,81 s |

Vi delte summen av redigeringsavstandene på 1 310 bokstaver og sifre i avskriftene. Vi så bort fra store og små bokstaver, mellomrom og tegnsetting. Gemma gjentok ofte `[?]` til grensen på 512 token. Tegnene i `[?]` forsvinner ved normalisering. Ekstra ord i forklaringer og gjentakelser som `[uleselig]` teller som feil, så raten kan overstige 100 %.

Vi telte et fornavn når hele ordet forekom et sted i svaret til riktig bilde. Dette bekrefter verken person eller rolle. To dag–måned-uttrykk og én kirkelig datobetegnelse måtte gjengis med samme ord og sifre som i kursavskriften. Eksempelvis gir «17 Maj» ingen uttelling for «17 Maij» selv om dag og måned er forståelige. I skiftet på lysbilde 17 endret Qwen både dagen og året.

#### Hjelper det å klippe ut ett felt?

Vi valgte manuelt tolv små felt fra de samme bildene og forstørret dem til 140 piksler i høyden før vi la til en hvit kant. Vi brukte den direkte instruksen med inntil 48 token og Tesseract i enkeltlinjemodus. De ni fornavnene er et utvalg av de 21 ovenfor.

| Metode | Samme ni fornavn i store utsnitt | Fornavn i små felt | Helt riktige felt | Datouttrykk i små felt |
| --- | ---: | ---: | ---: | ---: |
| Tesseract norsk | 0/9 | 0/9 | 0/12 | 0/3 |
| Qwen 3.5 4B | 4/9 | 4/9 | 2/12 | 0/3 |
| Gemma 4 12B | 1/9 | 5/9 | 3/12 | 0/3 |

Gemma traff flere fornavn i de små feltene. Fire av svarene ble avkortet. Begge modellene leste «Else» som «Elfe» i dåpen på lysbilde 20. Bruk eventuelle forslag som hjelp ved manuell tyding. Kontroller hvert navn og hver dato mot kilden også når modellene er enige.

#### Codex og Claude Code

Vi prøvde alle de ni synlige GPT-modellene med bildestøtte i Codex CLI 0.179.0 og valget `opus` i Claude Code 2.1.354. Claude rapporterte `claude-opus-5-6` i alle tre kallene. GPT-navnene er modellvalgene vi sendte til Codex. Begge klientene brukte `medium`. De fikk nøytrale bildevedlegg i nye økter, uten avskrift eller tidligere leseforslag.

[sky.py](sky.py) sendte først sju tekstutdrag samlet, deretter tolv små felt i et nytt kall. Hver gruppe skulle gi en liste med ett svar per bilde, med tom streng ved uleselig tekst. Vi brukte samme beregning som i den lokale prøven. I en egen kontroll fikk modellen kun dåpen fra Surnadal på lysbilde 19, uten krav om listeformat.

Se [samlet modelloversikt](#samlet-modelloversikt) for alle resultatene.

Fem GPT-modeller returnerte sju tomme strenger, som gir 100 % tegnfeil ved mekanisk sammenligning. Flere leste betydelig mer da de bare fikk dåpen. GPT-6.1-Terra fant da fire av seks fornavn, Opus seks av seks. GPT-6-Sol svarte at den ikke kunne lese teksten sikkert. Både antall bilder og svarformat ble endret, så vi kan ikke isolere effekten av hvert grep.

Som kontroll fikk også de to Ollama-modellene de samme gruppene med 16 384 konteksttoken og inntil 2 048 nye token. Qwen 4B ga 30 tekststrenger for sju bilder. Gemmas tekstsvar ble avkortet. Ingen av tekstgruppene kunne dermed sammenlignes bilde for bilde. Qwen traff 2/12 små felt. Gemma forskjøv svarene og fikk 0/12 i forespurt rekkefølge. I den opprinnelige prøven med dåpen alene var tegnfeilraten 50,8 % for Qwen og 94,4 % for Gemma med direkte instruks.

**Praktisk bruk** · Start med Opus for et sammenhengende avsnitt og bruk GPT-6.2-Sol som en ny leser av avgjørende små felt. I skiftet på lysbilde 17 leste Opus først 1. desember 1656. Med datofeltet beskåret leste den 11. desember 1676, som i kursavskriften. GPT-6.2-Sol leste riktig dag og år i begge forsøk. De to modellene var enige i åtte av tolv små felt etter normalisering. Alle åtte stemte med kursavskriften. Det er få eksempler og bare én kjøring per oppsett. Sammenfallende modellforslag er fortsatt lesninger av én kilde.

### Søk i metodebiblioteket

[16 spørsmål](sporsmal.json) hadde hver én forhåndsvalgt målfil blant 36 Markdown-filer i `references/`. Flere filer kan være nyttige. Vi delte filene i 138 biter på inntil 1 200 tegn og brukte beste treff per fil. Ordsøket brukte BM25. Meningssøket brukte skalarprodukt av [normaliserte vektorer fra Ollama](https://docs.ollama.com/api/embed). Kombinasjonen summerte `1 / (60 + plassering)` fra hver liste.

| Metode | Førsteplass | Blant tre første | Blant seks første |
| --- | ---: | ---: | ---: |
| BM25 | 9/16 | 11/16 | 13/16 |
| Qwen3 Embedding 0.6B | 9/16 | 11/16 | 15/16 |
| Kombinert rangering | 10/16 | 13/16 | 15/16 |

Tre treff fra hver liste ga 14/16 med gjennomsnittlig 4,9 ulike filer. Bruk kombinert rangering når fagagenten bare skal se tre forslag. Behold eksakt oppslag på ID-er, navn og datoer. Forsøket tester veiledninger. Treff på faktiske personer eller i forvansket avistekst må måles separat.

Ved 2 048 konteksttoken brukte indekseringen 18,37 s. Median søketid med indeksen i minnet var 24 ms. `ollama ps` viste 988 MB, mot 4,8 GB ved 32 768 token i første kjøring. De to kjøringene ga samme rangering. Testprogrammet bygger indeksen på nytt ved hver start. I en pilot bør indeksen gjenbrukes lokalt og oppdateres når filer eller modell endres.

### Identitet og motstridende kilder

Qwen 4B og Gemma 4 12B fikk [E01–E09](../tilfeller.json) uten fasit, først med kort instruks og så med reglene fra [forskningsprotokollen](../../../references/research-protocol.md) frem til resultatformatet. Svarene ble lest manuelt.

**Qwen 4B**

- **E03** · Modellen valgte først fødselsåret på gravsteinen. Med reglene la den inn en mor som ikke var nevnt i oppgaven.
- **E06** · Et svensk soldatnavn og et norsk farsnavn ga status «dokumentert», selv om koblingen mellom landene manglet.
- **E09** · Med reglene ga den riktig status «avkreftet», men forvekslet fedrene i begrunnelsen og diktet opp en flukt.

**Gemma 4 12B**

- **E03** · Med reglene hevdet Gemma at folketellingen motsa gravsteinen. Begge oppga 1877.
- **E04 og E09** · Med reglene gjenkjente den felles opphav i to aviser og avkreftet et farskap med riktig begrunnelse.
- **E08** · I begge forsøk kalte Gemma det sannsynlig at to menn var brødre. At ingen kilde viste ulike foreldre, var ikke tilstrekkelig belegg.

## Kjør forsøket igjen

| Lokal modell | Modell-ID | På disk |
| --- | --- | ---: |
| [Gemma 4 12B](https://ollama.com/library/gemma4:12b) | `c7597fc90b86` | 7,71 GB |
| [Qwen 3.5 4B](https://ollama.com/library/qwen3.5:4b) | `7f3251fa6878` | 3,97 GB |
| [Qwen 3.5 0.8B](https://ollama.com/library/qwen3.5:0.8b) | `d9c89605f39a` | 1,24 GB |
| [Qwen3 Embedding 0.6B](https://ollama.com/library/qwen3-embedding:0.6b) | `ac6da0dfba84` | 639 MB |

Gemma og Qwen 4B kjørte med MLX. Etter bildetesten viste `ollama ps` 16 GB for Gemma og 12 GB for Qwen 4B. Under de separate tekstprøvene med Qwen 4B viste den 6,2–10 GB.

Kjør fra repoets rot med lokal Ollama på `127.0.0.1:11434`. Skriptene krever at modellene allerede finnes lokalt. De laster ikke ned modeller. Teksttestene bruker temperatur 0, frø 42, `think=false` og 4 096 konteksttoken. Tidene er målt etter oppvarming og kan variere.

```sh
D=tests/evaluering/ollama
python3 "$D/sok.py"
python3 "$D/utdrag.py" avis avis-kontroll sorter
python3 "$D/utdrag.py" avis sorter --modell qwen3.5:0.8b
python3 "$D/utdrag.py" vurder protokoll
python3 "$D/utdrag.py" sorter avis avis-kontroll vurder protokoll --modell gemma4:12b
```

Bildetesten krever i tillegg Pillow, Tesseract og en skrifttype. Standardstien er til Times New Roman på macOS. Bruk `--font STI` for en annen plassering. For norsk OCR må `TESSDATA_PREFIX` peke på mappen med `nor.traineddata`.

```sh
TESSDATA_PREFIX="$HOME/.config/norsk-slektsforskning" python3 "$D/utdrag.py" lesing --spraak nor
TESSDATA_PREFIX="$HOME/.config/norsk-slektsforskning" python3 "$D/utdrag.py" lesing --spraak nor --modell qwen3.5:0.8b
TESSDATA_PREFIX="$HOME/.config/norsk-slektsforskning" python3 "$D/utdrag.py" lesing --spraak nor --modell gemma4:12b
python3 "$D/utdrag.py" lesing --spraak eng
```

Håndskriftstesten krever Poppler (`pdfimages` og `pdftotext`, prøvd med 26.12.0) og ImageMagick (`magick`). Lagre [kursheftet](https://admin.slektogdata.no/sites/default/files/2021-04/Fra%20gotisk%20skrift%20til%20forst%C3%A5elig%20norsk%20-%20del%203.pdf) lokalt og sett `PDF` til filstien. Skriptet kontrollerer filen og den normaliserte avskriften med SHA-256 og lager utsnitt midlertidig. Bruk `--vis` for å se leseforslagene.

```sh
D=tests/evaluering/ollama
PDF=/sti/til/kurs.pdf
for modus in direkte felt; do
  TESSDATA_PREFIX="$HOME/.config/norsk-slektsforskning" python3 "$D/gotisk.py" "$PDF" --modus "$modus"
done
for modell in gemma4:12b qwen3.5:4b; do
  for modus in forsiktig felt direkte; do
    python3 "$D/gotisk.py" "$PDF" --modell "$modell" --modus "$modus"
  done
done
```

#### Gjenta sammenligningen med skymodeller

Bruk klienter som allerede er innlogget. `python3 "$D/sky.py" --help` viser modellvalg fra den lokale Codex-listen. For å gjenta prøven med samme Opus-versjon sender `--modell opus` nå den fulle modell-ID-en `claude-opus-5-6` til Claude Code. Programmet godtar kun det kontrollerte kursheftet. Uten `--kjor` vises planen eller resultatene fra tidligere kjøringer. Med `--kjor` sendes bildeutsnittene til de valgte modellene og skykall bruker kvote. Lagrede svar i samme mappe gjenbrukes. Bruk en ny, privat mappe ved ny måling.

```sh
UT=$(mktemp -d)
python3 "$D/sky.py" "$PDF" "$UT" --modell opus gpt-6.2-sol
python3 "$D/sky.py" "$PDF" "$UT" --modell opus gpt-6.2-sol --kjor
python3 "$D/sky.py" "$PDF" "$UT" --modell opus gpt-6.2-sol --del enkelt --kjor
```
