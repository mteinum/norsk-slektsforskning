#!/usr/bin/env python3
"""Automatisert genealogisk kvalitetskontroll.

Inndata er en liste personer (dict). Alle felt unntatt id og navn er valgfrie:
  id, navn
  fodt, dod, dapt, begravet      dato som tekst: «17.03.1904», «03.1904», «1904», «ca. 1904», «1813/15»,
                                 «før 1875», «etter 1900»
  fodt_kilder                    [(dato, kilde)] alle fødselsopplysninger som finnes i kildene
  far, mor                       id eller None
  kobling_far, kobling_mor       «sikker» | «sannsynlig» | «usikker» (styrken i foreldrekoblingen)
  vielser                        [(dato, ektefelle_id)]
  hendelser                      [(dato, tekst, kilde)]
  rolle, forventet_rolle         slektskapsbetegnelse i teksten og den som er utledet av strukturen
  kobling_vist_som_sikker        True hvis boktekst/tavle viser en usikker kobling uten forbehold

Hvert funn klassifiseres:
  feil       kan ikke være riktig (født etter egen død, barn født før forelderen)
  avvik      plausibelt, men bør forklares (motstridende fødselsdatoer, posthumt barn)
  manuell    krever skjønn (uvanlig foreldrealder, overlappende ekteskap, mulig dublett)

Kontrollene tar hensyn til omtrentlige datoer: et årstall gir et intervall (hele året), «ca.»
gir ±2 år, «1813/15» gir 1813–1815. En kontroll slår bare til når intervallene ikke kan overlappe.
"""
import re
from collections import defaultdict

MOR_MIN, MOR_MAKS, FAR_MIN, FAR_MAKS = 14, 50, 15, 75
SVANGERSKAP_DAGER = 310   # ca. 44 uker


def intervall(s):
    """Tekstdato -> (tidligst, senest) som (år, mnd, dag)-tupler, eller None."""
    if not s or not isinstance(s, str):
        return None
    t = s.strip()
    m = re.match(r"(før|etter)\s+(\d{4})\b", t, re.I)
    if m:
        y = int(m.group(2))
        return ((y - 120, 1, 1), (y, 12, 31)) if m.group(1).lower() == "før" else ((y, 1, 1), (y + 120, 12, 31))
    ca = bool(re.match(r"(ca\.?|omkring|om lag)\s*", t, re.I))
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b", t)
    if m and not ca:
        d, mn, y = map(int, m.groups())
        return (y, mn, d), (y, mn, d)
    m = re.search(r"\b(\d{1,2})\.(\d{4})\b", t)
    if m and not ca:
        mn, y = map(int, m.groups())
        return (y, mn, 1), (y, mn, 31)
    m = re.search(r"\b(\d{4})(?:\s*/\s*(\d{2,4}))?\b", t)
    if not m:
        return None
    y1 = int(m.group(1)); y2 = m.group(2)
    y2 = int(y2) if y2 and len(y2) == 4 else (int(str(y1)[:2] + y2) if y2 else y1)
    if ca:
        y1, y2 = y1 - 2, y2 + 2
    return (y1, 1, 1), (y2, 12, 31)


def _dager(a):
    y, m, d = a
    return y * 365.25 + (m - 1) * 30.44 + d


def _før(a, b, margin=0):
    """Sant hvis a garantert er før b (med margin i dager)."""
    return _dager(a[1]) + margin < _dager(b[0])


def _år_mellom(a, b):
    """(minste, største) antall år fra a til b."""
    return (_dager(b[0]) - _dager(a[1])) / 365.25, (_dager(b[1]) - _dager(a[0])) / 365.25


def kontroller(personer):
    P = {p["id"]: p for p in personer}
    funn = []

    def f(klasse, pid, kode, tekst):
        funn.append({"klasse": klasse, "person": pid, "kode": kode, "tekst": tekst})

    for p in personer:
        pid = p["id"]
        fø, dø = intervall(p.get("fodt")), intervall(p.get("dod"))
        dap, beg = intervall(p.get("dapt")), intervall(p.get("begravet"))
        if fø and dø and _før(dø, fø):
            f("feil", pid, "fodt_etter_dod", f"født {p['fodt']} etter død {p['dod']}")
        if fø and dap and _før(dap, fø):
            f("feil", pid, "dap_for_fodsel", f"døpt {p['dapt']} før født {p['fodt']}")
        if dø and beg and _før(beg, dø):
            f("feil", pid, "begravet_for_dod", f"begravet {p['begravet']} før død {p['dod']}")
        for dato, ekt in p.get("vielser", []):
            v = intervall(dato)
            if v and dø and _før(dø, v):
                f("feil", pid, "vielse_etter_dod", f"gift {dato} etter død {p['dod']}")
            if v and fø:
                lo, hi = _år_mellom(fø, v)
                if hi < 14:
                    f("feil", pid, "vielse_som_barn", f"gift {dato}, høyst {hi:.0f} år")
        # motstridende fødselsdatoer
        datoer = {}
        for dato, kilde in p.get("fodt_kilder", []):
            iv = intervall(dato)
            if iv:
                datoer.setdefault(dato, []).append(kilde)
        ivs = [(d, intervall(d)) for d in datoer]
        uforenlig = any(_før(a[1], b[1]) or _før(b[1], a[1]) for i, a in enumerate(ivs) for b in ivs[i + 1:])
        if uforenlig:
            f("avvik", pid, "motstridende_fodselsdatoer",
              "; ".join(f"{d} ({', '.join(k)})" for d, k in datoer.items()))
        # foreldre
        for rolle, pid_f, mn, mk in (("mor", p.get("mor"), MOR_MIN, MOR_MAKS), ("far", p.get("far"), FAR_MIN, FAR_MAKS)):
            q = P.get(pid_f)
            if not q or not fø:
                continue
            qf, qd = intervall(q.get("fodt")), intervall(q.get("dod"))
            if qf and _før(fø, qf):
                f("feil", pid, "barn_for_forelder", f"født {p['fodt']} før {rolle} {q['navn']} ({q['fodt']})")
            elif qf:
                lo, hi = _år_mellom(qf, fø)
                if hi < mn or lo > mk:
                    f("manuell", pid, "foreldrealder", f"{rolle} {q['navn']} var {lo:.0f}–{hi:.0f} år")
            if qd and rolle == "mor" and _før(qd, fø):
                f("feil", pid, "fodt_etter_mors_dod", f"født {p['fodt']} etter morens død {q['dod']}")
            if qd and rolle == "far" and _før(qd, fø):
                if _før(qd, fø, SVANGERSKAP_DAGER):
                    f("feil", pid, "fodt_lenge_etter_fars_dod", f"født {p['fodt']}, faren døde {q['dod']}")
                else:
                    f("avvik", pid, "posthumt_barn", f"født {p['fodt']} etter farens død {q['dod']} (mulig posthumt)")
        # usikkerhet som forsvinner oppover
        for side in ("far", "mor"):
            q = P.get(p.get(side))
            if q and p.get("kobling_" + side) in ("usikker", "sannsynlig"):
                for s2 in ("far", "mor"):
                    if q.get(s2) and q.get("kobling_" + s2, "sikker") == "sikker":
                        f("manuell", q["id"], "usikkerhet_forsvinner",
                          f"{q['navn']} er bare {p['kobling_' + side]} forelder til {p['navn']}, men koblingen videre til {s2} er markert sikker")
        if p.get("kobling_vist_som_sikker"):
            f("feil", pid, "usikker_vist_som_sikker", "usikker foreldrekobling vises uten forbehold")
        if p.get("rolle") and p.get("forventet_rolle") and p["rolle"] != p["forventet_rolle"]:
            f("feil", pid, "slektskapsbetegnelse", f"«{p['rolle']}», ventet «{p['forventet_rolle']}»")
        for dato, tekst, kilde in p.get("hendelser", []):
            if not (kilde or "").strip():
                f("feil", pid, "mangler_kilde", f"{dato}: {tekst[:60]}")
    # overlappende ekteskap
    for p in personer:
        vs = sorted(((intervall(d), e) for d, e in p.get("vielser", []) if intervall(d)), key=lambda x: _dager(x[0][0]))
        for (v1, e1), (v2, e2) in zip(vs, vs[1:]):
            q = P.get(e1)
            qd = intervall(q.get("dod")) if q else None
            if q and qd and _før(v2, qd):
                f("manuell", p["id"], "overlappende_ekteskap", f"gift igjen før {q['navn']} døde ({q.get('dod')})")
    # mulige dubletter
    grupper = defaultdict(list)
    for p in personer:
        iv = intervall(p.get("fodt"))
        if iv:
            grupper[(re.sub(r"\W+", " ", p["navn"].lower()).strip(), iv[0][0])].append(p["id"])
    for (navn, år), ids in grupper.items():
        if len(ids) > 1:
            f("manuell", ids[0], "mulig_dublett", f"{navn} ({år}): {ids}")
    return funn


# Slektskapsbetegnelser fra anenummer (Ahnentafel), på norsk
_LEDD = {0: "far", 1: "mor"}


def sti(nr):
    """Anenummer -> sti fra hovedpersonen, f.eks. 23 -> ['far', 'mor', 'mor', 'mor']."""
    biter = bin(nr)[3:]
    return [_LEDD[int(b)] for b in biter]


def betegnelse(nr):
    """Norsk betegnelse for anenummer: 2 Far, 5 Farmor, 10 Farmors far, 23 Tippoldemor (farmors mormor)."""
    if nr == 1:
        return "Hovedpersonen"
    s = sti(nr)
    if len(s) == 1:
        return s[0].capitalize()
    if len(s) == 2:
        return (s[0] + s[1]).capitalize()
    if len(s) == 3:
        return (s[0] + s[1]).capitalize() + "s " + s[2]
    if len(s) == 4:
        kjønn = "Tippoldefar" if s[3] == "far" else "Tippoldemor"
        return f"{kjønn} ({s[0]}{s[1]}s {s[2]}{s[3]})"
    return " ".join(s)


def anenummer_i_barnets_tre(n, side="far"):
    """Omregner anenummer n i en persons tre til nummeret i barnets tre (barnet er nr. 1).
    Personen blir nr. 2 (side="far") eller nr. 3 (side="mor"); hver ane flyttes én generasjon ut.
    far: n + 2^⌊log₂ n⌋   mor: n + 2·2^⌊log₂ n⌋"""
    if not isinstance(n, int) or n < 1:
        raise ValueError("Anenummer må være et positivt heltall")
    topp = 1 << (n.bit_length() - 1)
    return n + topp if side == "far" else n + 2 * topp
