# Bidra til norsk slektsforskning

Velkommen! Små rettelser kan sendes direkte som PR. Diskuter nye
avhengigheter, større endringer og endret forskningsmetode i en sak først.
Bruk norsk bokmål i brukerrettet dokumentasjon og forklar faguttrykk.

## Fra idé til PR

1. Eksterne bidragsytere lager en fork. Lag en egen gren fra oppdatert
   `main` og hold deg til én logisk endring.
2. Beskriv problemet med et minimalt, oppdiktet eksempel. Oppgi forventet og
   faktisk resultat ved feil. Bruk PR også for dokumentasjon og agentregler.
3. Støtt Python 3.10 og nyere. Foretrekk standardbiblioteket, og begrunn
   avhengigheter med behov, vedlikehold og lisens. Bevar eksisterende
   kommandolinjevalg og dataformater eller dokumenter migrering.
4. Legg ved tester for ny funksjonalitet og om mulig en regresjonstest for feil.
   Simuler nett, innlogging og modellkall. Kjør fra repoets rot med Python
   og Zsh. Pillow, ReportLab og ImageMagick 7 gir bedre testdekning.
   Oppgi relevante tester som ble hoppet over.
5. Oppdater [skriptoversikten](scripts/README.md) i **samme commit** når du
   endrer, flytter, legger til eller fjerner skript. Kontroller lenker, formål,
   argumenter, forventet resultat og kjørbare eksempler med arbeidsmappe.
6. Åpne PR mot `main`, fyll ut malen og svar på kommentarer.
   Vedlikeholderen gjennomgår eksterne bidrag før fletting.

```sh
python3 -m unittest discover -s tests -v
git diff --check
```

## Faglig kvalitet

Oppgi arkiv, serie, tidsrom, stabil kildehenvisning og hva du faktisk har
kontrollert. Skill mellom primærkilde, avskrift og sekundærkilde.
Dokumenter hull, motstrid og alternative tolkninger. En hypotese skal
ikke automatisk bli et faktum. Begrunn metodeendringer faglig mot
[forskningsprotokollen](references/research-protocol.md). Endret bevisvurdering
krever eksempler med både støttende og motstridende opplysninger.
Endringer som svekker kildekritikken krever særskilt faglig gjennomgang.

## Personvern, rettigheter og KI

Bruk bare syntetiske persondata i tester og eksempler. Hold private
slektsprosjekter, opplysninger om levende personer, sperrelister, passord,
informasjonskapsler og nettleserprofiler utenfor både Git, saker og logger.
Kontroller delingsrettigheter før du legger ved bilder eller avskrifter.
Respekter arkivenes tilgangsvilkår. Bidra bare med materiale du kan dele
under prosjektets [MIT-lisens](LICENSE).

KI er velkommen. Oppgi verktøy, hva det gjorde og hvordan du kontrollerte
resultatet. Du må forstå og teste bidraget og verifisere faglige påstander
og kildehenvisninger mot originalen. Merk uavklarte opplysninger tydelig.
