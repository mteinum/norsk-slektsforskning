# Mottak av arkivleveranser (originaldokumenter)

Arbeidsflyt for kopier som kommer fra arkiver (PDF, TIFF, JPEG, papirkopier som skannes). Målet er at originalen aldri endres, og at all tolkning kan spores tilbake til en bestemt side.

## Mappestruktur per leveranse

```
leveranser/<ID>-<arkiv>-<kortnavn>/
  original/          # filene slik de kom. Skrivebeskyttes. Aldri redigeres.
  SHA256SUMS         # kontrollsummer for original/
  metadata.md        # arkiv, signatur, mottatt dato, kanal, kostnad, vilkår
  sider.md           # sidekart: fil → arkivets folio/blad → innhold
  transkripsjon/     # på originalspråket, én fil per dokument
  oversettelse/      # norsk oversettelse, én fil per dokument (aldri i samme fil som transkripsjonen)
  analyse.md         # tolkning, kildekritikk, uenighet med andre kilder
  utsnitt/           # bearbeidede utsnitt til boka (kopier, ikke originaler)
```

## Trinn

1. **Bevar originalen.** Kopier filene uendret til `original/` og kjør `chmod a-w original/*`. Pakk ikke ut, komprimer ikke og gi ikke nye navn. Lagre e-posten eller følgebrevet som PDF i `original/`.
2. **Kontrollsummer.** `cd original && shasum -a 256 * > ../SHA256SUMS`. Kontroller senere med `shasum -a 256 -c ../SHA256SUMS`.
3. **Metadata** (`metadata.md`): ID i bestillingsregisteret, institusjon, arkivsignatur slik arkivet oppgir den, dokumenttittel, datering, antall sider/bilder, mottatt dato, kanal, kostnad, saksnummer hos arkivet og **vilkår for gjengivelse** (sitat fra svaret).
4. **Sidekart** (`sider.md`): én linje per fil/side med arkivets folio- eller bladnummer, recto/verso, dokumenttype (dom, personalbogen, brev, omslag) og merknad om stempler og påtegninger. Sidereferanser i alt annet arbeid peker hit.
5. **Transkripsjon på originalspråket.** Linje for linje, med original rettskrivning. Merk:
   - usikre ord: `[ord?]`
   - uleselig: `[uleselig, ca. 2 ord]`
   - utstrøket: `~~tekst~~`; tilføyd over linjen: `\tekst/`
   - forkortelser beholdes, eventuelt oppløst i hakeparentes: `Ger[icht]`
   - fortrykt tekst og håndskrift skilles (f.eks. håndskrift i *kursiv*)
   - stempel og påtegninger gjengis separat under «Påtegninger»
6. **Norsk oversettelse** i egen fil, avsnitt for avsnitt med henvisning til sidekartet. Usikkerhet fra transkripsjonen føres videre. Juridiske og militære faguttrykk forklares i fotnote, ikke i teksten.
7. **Analyse og kildekritikk** (`analyse.md`): hvem skrev dokumentet, når, med hvilket formål; er det original, gjenpart eller avskrift; hva bekrefter eller motsier det i andre kilder. Skill mellom *står i dokumentet*, *tolkning* og *ikke funnet*.
8. **Publiseringsrettigheter.** Bruk bare det arkivet har tillatt. Noter kreditering ordrett. Ved tvil: siter kort og vis ikke bildet.
9. **Integrasjon.** Nye hendelser i slektsdataene får sikkerhet S (samtidig dokument), med kilde = arkiv + signatur + side. Oppdater bestillingsregisteret (Mottatt → Transkribert → Analysert → Integrert).

## Regler for KI-assistert lesing

- KI kan foreslå transkripsjon, men **teksten må kontrolleres mot bildet** før den lagres, og filen merkes «kontrollert av … dato».
- Rekonstruksjon av uleselig tekst føres aldri inn i transkripsjonen. Forslag skrives i analysen og merkes som tolkning.
- Oversettelsen skal aldri erstatte transkripsjonen som kilde.
