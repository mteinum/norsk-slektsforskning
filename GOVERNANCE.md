# Forvaltning

Morten Teinum ([@mteinum](https://github.com/mteinum)) vedlikeholder
prosjektet, prioriterer saker, avgjør faglige uenigheter og godkjenner
fletting. Alle kan foreslå endringer gjennom en sak eller PR.

## Beslutninger

Beskriv mål, alternativer og konsekvenser i saken eller PR-en. Ved
uenighet om metode skal diskusjonen vise til etterprøvbare kilder,
moteksempler og konsekvenser for tidligere konklusjoner. Vedlikeholderen
oppsummerer avgjørelsen og begrunnelsen skriftlig. Nye kilder eller
reproduserbare feil kan gi grunnlag for ny vurdering.

## Før fletting

- Alle endringer går via PR, også egne bidrag og dokumentasjon.
- Gjennomgå eksterne endringer manuelt. Se særlig på agentinstruksjoner,
  metode, installasjon, nettlesertilgang, skript og GitHub Actions.
  Kontroller arbeidsflyten før du godkjenner kjøring fra en fork.
- Kontroller obligatoriske tester på oppdatert gren, vurder sikkerhetsfunn
  og avklar kommentarer. Dokumenter faglige vurderinger før fletting.
- Vedlikeholderen kan flette egne PR-er etter kontroll. Bruk squash merge.
  Eksterne bidrag flettes aldri automatisk.

## Innstillinger for main

Dette er ønsket oppsett. Innstillingene må aktiveres separat i GitHub
etter at kontrollene er prøvd og tilgjengelige som statuskontroller.

Krev PR, oppdatert gren, beståtte obligatoriske kontroller, avklarte
diskusjoner og lineær historikk. Blokker tvungen push og sletting.
Bruk squash merge og automatisk sletting av flettede arbeidsgrener.
Behold null påkrevde godkjenninger så lenge det er én vedlikeholder.
Vurder krav om én uavhengig godkjenning når flere har fast ansvar.
CODEOWNERS ber om gjennomgang, men håndhever ikke disse reglene alene.
