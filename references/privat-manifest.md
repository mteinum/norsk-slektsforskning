# Valgfritt manifest i private prosjekter

Behold `privat/` i `.gitignore`. Vanlig bruk krever ingen manifestfil. Legg aldri inn passord, nøkler, innloggingsdata eller materiale med lagringsrestriksjoner. Et privat repo gir alle leserne tilgang til historikken.

Nye prosjekter får testen automatisk. I et eksisterende prosjekt kan du kopiere [testen](../assets/prosjekt/test_personvern.py) til et ledig navn, for eksempel `tests/test_privat_manifest.py`. Behold egne kontroller av opplysninger utenfor privatmappen.

Hvis eieren uttrykkelig godkjenner bestemte filer i et privat repo, oppretter eieren `privat/MANIFEST.md`. Bruk én rad per godkjent fil. Erstatt eksempelverdien med de 64 små heksadesimale tegnene fra `shasum -a 256 "privat/eksempel.txt"`.

| Sti | SHA-256 | Dato | Kategori |
|---|---|---|---|
| `privat/eksempel.txt` | erstatt-med-kontrollsum | 2026-01-01 | syntetisk eksempel |

Etter manuell gjennomgang legges bare manifestet og de spesifikke godkjente filene i indeksen. Kjør `python3 -m unittest discover -s tests` før commit. Ikke oppdater kontrollsummer automatisk for å få grønn test.

Testen sammenligner rå byte i indeksen og arbeidskopien. Linjeskiftkonvertering og Git LFS kan derfor gi avvik. Bruk vanlige UTF-8-stier uten loddrett strek. Symlenker avvises. Testen kan ikke verifisere samtykke, tidligere commits, repoets synlighet eller om noen har endret både manifest og innhold. Den erstatter ikke tilgangskontroll.
