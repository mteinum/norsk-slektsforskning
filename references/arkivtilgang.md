# Tilgang og bildenummer

Logg visning, tidspunkt, fil-ID og bildenummer. I et ordnet manifest er indeks i nullbasert og plassnummer i+1. Kontroller mot filnavn og trykt side i originalen. Ikke bruk en fast sideforskyvning. Sammenlign med én kjent tilgjengelig side ved tvil. Stopp etter maksimalt to prøvebilder ved uklar tilgang. Bruk aldri en annen kanal for å omgå klausuler.

da-full.sh og da-dl.sh bruker den eldre visningen. nye-img.sh bruker det nye manifestet. Vurder begge offisielle visningers publiserte informasjon før du omtaler en hel kilde som klausulert. Ingen automatisk overgang ved avvisning. Les eventuell åpningsdato og registrer hvilken visning den gjelder. Ved motstrid, avklar med arkivet.

- 400 er en avvist forespørsel. 401 krever autentisering. 403 betyr avvist tilgang i denne visningen for dette kallet. 429 betyr stopp og vent. 5xx er tjenestefeil.
- HTML med eksplisitt sperremelding i eldre visning stopper hentingen. To påfølgende identiske bilder stopper en serie. Et enkelt plassholderbilde kan fortsatt være en gyldig bildefil. Se på resultatet før arkivering. Et bilde som ikke er forsøkt åpnet er uundersøkt.
- Hvert hentet bilde gir JSON med indeks, bildenummer, fil-ID og SHA-256. Oppbevar denne lokalt med bildet. Registrer trykt side etter lesning. Bevar avgjørende bilder i godkjent kildecache når vilkårene tillater det.

## Valgt Chrome-fane

Bare etter uttrykkelig samtykke til søk etter en bestemt fane kan hovedagenten bruke nettleservalg.py --applescript --valgt-url --domener arkiv.example og gi én offentlig HTTPS-adresse på standard input. Chrome sammenligner fanenes adresser lokalt. Ingen titler eller adresselister returneres. Null eller flere treff stopper valget. Bruk aktiv fane for adresser med parametre. Eksakt treff gjelder ved valg. Kjør --kontroller-fane med samme domene før hver handling og --slipp etterpå.
