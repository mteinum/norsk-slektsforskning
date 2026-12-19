"""Oversett P til slektskontroll og sjekk kalenderdatoer, alder og søskenintervaller."""
from collections import defaultdict
from datetime import date
import re

import slektskontroll
from kvalitetskontroll import funn, kjør


def normaliser(t):
    t = t.split("(")[0].strip()
    if re.fullmatch(r"\d{4}-\d\d-\d\d", t):
        d = date.fromisoformat(t)
        return f"{d.day}.{d.month}.{d.year}"
    m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", t)
    if m:
        date(*reversed(list(map(int, m.groups()))))
    return t


def eksakt(t):
    if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{4}", t):
        return date(*reversed(list(map(int, t.split(".")))))


def alder(født, ved):
    return ved.year - født.year - ((ved.month, ved.day) < (født.month, født.day))


def kontroller(data, rapporter=()):
    personer, søsken = [], defaultdict(list)
    for p in data["P"]:
        nr = p["nr"]
        sted = f"nr. {nr}"
        q = dict(id=nr, navn=sted, vielser=[], fodt_kilder=[])
        personer.append(q)
        for rolle, n in (("far", 2 * nr), ("mor", 2 * nr + 1)):
            q[rolle] = p.get(rolle)
            if rolle not in p and re.search(rf"\({n}\)", p.get("foreldre") or ""):
                q[rolle] = n
        liv = re.split(r"\s*[–—]\s*|\s+-\s+|(?<=\d{4})-(?=\d{4}\b)", p.get("liv") or "", 1)
        datoer = defaultdict(list)
        for j, felt in enumerate(("fodt", "dod", "dapt", "begravet")):
            t = p.get(felt) or (liv[j] if j < len(liv) else "")
            if t and t.strip() != "?":
                datoer[felt].append((t, felt))
        aldre = []
        for i, h in enumerate(p.get("hendelser", []), 1):
            t, tekst = h[:2]
            etikett = f"H{i}"
            try:
                t = normaliser(t)
            except ValueError:
                yield funn("ugyldig_dato", sted + "/" + etikett, "Sjekk kalenderdato", "feil")
                continue
            if h[4] == "T":
                continue
            if re.match(r"^(?:død|døde|født|begravet|gravlagt|døpt):\s*«", tekst, re.I):
                yield funn("sjekk_person", sted + "/" + etikett,
                           "Navngitt i sitat. Kontroller hvem hendelsen gjelder", "manuell")
                continue
            for felt, uttrykk in (("fodt", "født|fødd"), ("dod", "død|døde"),
                                  ("dapt", "døpt|døypt"), ("begravet", "begravet|gravlagt")):
                if re.match(rf"^(?:{uttrykk})\b", tekst, re.I):
                    datoer[felt].append((t, etikett))
            if re.match(r"^(viet|vigd|gift med)\b", tekst, re.I):
                q["vielser"].append((t, None))
            m = re.search(r"\b(\d{1,3}) år(?: gammel)?\b", tekst, re.I)
            if m and re.match(r"^(død|døde)\b", tekst, re.I) and eksakt(t):
                aldre.append((eksakt(t), int(m[1]), etikett))
        for felt, verdier in datoer.items():
            gyldige = []
            for t, ref in verdier:
                try:
                    t = normaliser(t)
                except ValueError:
                    yield funn("ugyldig_dato", sted + "/" + ref, "Sjekk kalenderdato", "feil")
                    continue
                if slektskontroll.intervall(t):
                    gyldige.append((t, ref))
                elif t:
                    yield funn("ukjent_dato", sted + "/" + ref, "Kan ikke tolke dato", "manuell")
            if not gyldige:
                continue
            if felt == "fodt":
                q["fodt_kilder"] = gyldige
            minste = max(slektskontroll.intervall(t)[0] for t, _ in gyldige)
            største = min(slektskontroll.intervall(t)[1] for t, _ in gyldige)
            if minste > største:
                if felt != "fodt":
                    yield funn("datokonflikt", sted, felt + " – " + ", ".join(f"{r}={t}" for t, r in gyldige))
                continue  # Ikke bygg følgefeil på en vilkårlig dato.
            q[felt] = next((t for t, _ in gyldige if eksakt(t)), gyldige[0][0])
        født = eksakt(q.get("fodt", ""))
        if født:
            if q["mor"] is not None:
                søsken[q["mor"]].append((født, nr))
            for ved, oppgitt, ref in aldre:
                beregnet = alder(født, ved)
                if oppgitt != beregnet:
                    yield funn("alder", sted + "/" + ref, f"Oppgitt {oppgitt} år, beregnet {beregnet}")
    for f in slektskontroll.kontroller(personer):
        yield funn(f["kode"], f"nr. {f['person']}", f["tekst"], f["klasse"])
    for barn in søsken.values():
        barn.sort()
        for (d1, n1), (d2, n2) in zip(barn, barn[1:]):
            dager = (d2 - d1).days
            if 0 < dager < 210:
                yield funn("kort_intervall", f"nr. {n1}, {n2}", f"{dager} dager mellom fødslene", "manuell")


if __name__ == "__main__":
    raise SystemExit(kjør({"kronologi": kontroller}))
