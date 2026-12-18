#!/usr/bin/env python3
"""Mål tokenbruk og beregn kostnad for agentoppdrag.

  agentbruk.py FIL [FIL ...] [--priser PRISFIL] [--format markdown|json|tekst] [--fra ISO] [--til ISO]
  agentbruk.py --session ØKT-ID [--tilknyttet FIL ...] [--prosjekter MAPPE] [--uten-kandidater] [samme valg]
               (hovedagent: <prosjekt>/<økt>.jsonl; underagenter: <prosjekt>/<økt>/subagents/agent-*.jsonl;
                isolerte kjøringer telles bare når de oppgis med --tilknyttet; andre økter med overlappende
                tidsrom listes som «usikker tilknytning» og telles ikke)
               [--valuta NOK --kurs 10.00 [--kurs-kilde K] [--kurs-dato D]]
               [--budsjett NAVN=TOKENS] [--budsjett-agent NAVN=USD] [--budsjett-usd USD]

FIL kan være (formatet avgjøres av innholdet, ikke filendelsen):
  - resultat-JSON fra `claude -p --output-format json` (kompakt eller med innrykk)
  - transkripsjon (JSONL, én JSON per linje) fra ~/.claude/projects/<prosjekt>/<økt>.jsonl eller
    <økt>/subagents/agent-*.jsonl, også via symlenker som *.output, med én eller flere meldinger

Tall per fil:
  input            ikke-cachede inn-tokens
  cache_creation   tokens skrevet til prompt-cachen (ny kontekst); delt i 5 min / 1 t når feltet
                   `usage.cache_creation` finnes
  cache_read       tokens lest fra cachen (samme kontekst sendt på nytt hver runde)
  output           ut-tokens (inkludert tenketokens)
  nye_inn          input + cache_creation
  behandlet        input + cache_creation + cache_read + output (ikke det samme som kontekstvinduet)

Kostnad holdes adskilt:
  rapportert_usd   `total_cost_usd` fra Claude Code (bare i resultat-JSON)
  estimert_usd     API-listepris beregnet fra tokentallene og en versjonert prisfil (scripts/priser/).
                   Ukjent cache-varighet gir et intervall (lav = 5 min, høy = 1 t).
  ukjent           modeller uten pris. De regnes aldri som 0: summen merkes som ufullstendig.
Faktisk abonnementsbelastning er ikke kjent for verktøyet og vises ikke. Tokentall kan ikke regnes om
til prosent av en brukskvote.

Deduplisering i transkripsjoner: samme `message.id` står på én linje per innholdsblokk med samme `usage`;
den telles én gang. Linjer uten id telles hver for seg (med advarsel). Ved overlapp mellom filer
tilordnes meldingen den første filen i argumentlisten der den passer tidsfilteret.
Ved motstridende modell eller usage beregnes et prisintervall fra hele observasjoner.
Tokentall viser én observasjon fra første fil. Summen merkes ufullstendig.
"""
import argparse, glob, json, math, os, sys

PRISMAPPE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "priser")
FELT = ("input", "cache_creation", "cache_read", "output")


# ---------- prisgrunnlag ----------

def standard_prisfil():
    filer = sorted(glob.glob(os.path.join(PRISMAPPE, "*.json")))
    return filer[-1] if filer else None


def last_priser(sti):
    if not sti:
        return {"versjon": "ingen", "valuta": "USD", "modeller": {}, "aliaser": {}}
    d = json.load(open(sti, encoding="utf-8"))
    d.setdefault("aliaser", {})
    d["fil"] = os.path.basename(sti)
    return d


def pris_for(priser, modell):
    m = priser["aliaser"].get(modell, modell)
    if m in priser["modeller"]:
        return priser["modeller"][m]
    kandidater = [k for k in priser["modeller"] if m.startswith(k)]
    return priser["modeller"][max(kandidater, key=len)] if kandidater else None


# ---------- lesing ----------

def _tom():
    return {k: 0 for k in FELT} | {"cache_5m": 0, "cache_1h": 0, "cache_ukjent": 0}


def _legg_til(t, u):
    cc = u.get("cache_creation_input_tokens", 0) or 0
    t["input"] += u.get("input_tokens", 0) or 0
    t["cache_creation"] += cc
    t["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
    t["output"] += u.get("output_tokens", 0) or 0
    c = u.get("cache_creation")
    if isinstance(c, dict):
        c5, c1 = c.get("ephemeral_5m_input_tokens", 0) or 0, c.get("ephemeral_1h_input_tokens", 0) or 0
        t["cache_5m"] += c5
        t["cache_1h"] += c1
        t["cache_ukjent"] += max(cc - c5 - c1, 0)
    else:
        t["cache_ukjent"] += cc


_BRUKFELT = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def _bruk(u):
    """Sammenligningsnøkkel for usage: de fire tellerne og 5 min/1 t-fordelingen."""
    c = u.get("cache_creation") if isinstance(u.get("cache_creation"), dict) else {}
    return tuple(u.get(k, 0) or 0 for k in _BRUKFELT) + (c.get("ephemeral_5m_input_tokens"), c.get("ephemeral_1h_input_tokens"))


def _fra_bruk(t):
    u = dict(zip(_BRUKFELT, t[:4]))
    if t[4] is not None or t[5] is not None:
        u["cache_creation"] = {"ephemeral_5m_input_tokens": t[4] or 0, "ephemeral_1h_input_tokens": t[5] or 0}
    return u


def _fra_resultat(d, r):
    r["format"] = "json"
    r["datatap"] = not (d.get("modelUsage") or d.get("usage"))
    r["runder"] = d.get("num_turns") or 0
    r["rapportert_usd"] = d.get("total_cost_usd")
    mu = d.get("modelUsage") or {}
    if mu:
        for modell, v in mu.items():
            t = r["per_modell"].setdefault(modell, _tom())
            c5, c1 = v.get("cacheCreationEphemeral5mInputTokens"), v.get("cacheCreationEphemeral1hInputTokens")
            u = {"input_tokens": v.get("inputTokens", 0), "output_tokens": v.get("outputTokens", 0),
                 "cache_read_input_tokens": v.get("cacheReadInputTokens", 0),
                 "cache_creation_input_tokens": v.get("cacheCreationInputTokens", 0)}
            if c5 is not None or c1 is not None:
                u["cache_creation"] = {"ephemeral_5m_input_tokens": c5 or 0, "ephemeral_1h_input_tokens": c1 or 0}
            _legg_til(t, u)
    elif d.get("usage"):
        u = dict(d["usage"])
        _legg_til(r["per_modell"].setdefault("(ukjent modell)", _tom()), u)
        r["advarsler"].append("resultat uten modelUsage: modell ukjent")
    else:
        r["advarsler"].append("JSON uten usage eller modelUsage: ingen tokentall")


def _meldinger(fil, r):
    """Strøm JSONL linje for linje (lite minne). Gir (linjenr, objekt)."""
    with open(fil, encoding="utf-8", errors="replace") as f:
        forrige = None
        for nr, linje in enumerate(f, 1):
            if not linje.strip():
                continue
            try:
                yield nr, json.loads(linje)
            except json.JSONDecodeError:
                r["datatap"] = True
                if not linje.endswith("\n"):
                    r["advarsler"].append(f"linje {nr}: avbrutt siste linje (delvis skrevet fil?)")
                else:
                    r["advarsler"].append(f"linje {nr}: ugyldig JSON")
            forrige = nr


def les(fil, sette_id=None, fra=None, til=None):
    """Les én fil. sette_id: delt indeks over observasjoner på tvers av filer."""
    r = {"datatap": True, "fil": fil, "navn": os.path.basename(fil).rsplit(".", 1)[0], "format": None, "runder": 0,
         "per_modell": {}, "rapportert_usd": None, "advarsler": [], "agenttype": None, "beskrivelse": None}
    meta = os.path.realpath(fil).rsplit(".", 1)[0] + ".meta.json"   # Claude Code: agent-<id>.meta.json
    if os.path.exists(meta):
        try:
            md = json.load(open(meta, encoding="utf-8"))
            r["agenttype"], r["beskrivelse"] = md.get("agentType"), md.get("description")
        except (json.JSONDecodeError, OSError):
            r["advarsler"].append("meta.json kunne ikke leses")
    if os.path.getsize(fil) == 0:
        r["format"] = "tom"; r["advarsler"].append("tom fil"); return r
    with open(fil, encoding="utf-8", errors="replace") as f:
        første = f.readline()
    try:
        obj = json.loads(første)
        en_linje_json = True
    except json.JSONDecodeError:
        en_linje_json = False
    if not en_linje_json:
        try:                                    # formatert JSON (claude -p med innrykk) – små filer
            obj = json.load(open(fil, encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            obj = None
        if isinstance(obj, dict):
            _fra_resultat(obj, r); return r
        if obj is None and not første.lstrip().startswith("{"):
            r["format"] = "ukjent"; r["advarsler"].append("ikke JSON eller JSONL"); return r
    elif isinstance(obj, dict) and ("total_cost_usd" in obj or "modelUsage" in obj or obj.get("type") == "result"):
        with open(fil, encoding="utf-8") as f:
            f.readline()
            resten = f.read().strip()
        if not resten:
            _fra_resultat(obj, r); return r
    r["format"] = "jsonl"
    r["datatap"] = False
    har_bruk = False
    indeks = {} if sette_id is None else sette_id
    r["meldinger"] = []
    uten_id, gjentatt, uten_tid = 0, 0, 0
    for nr, d in _meldinger(fil, r):
        m = d.get("message") if isinstance(d, dict) else None
        if not isinstance(m, dict) or not isinstance(m.get("usage"), dict):
            continue
        har_bruk = True
        if fra or til:
            ts = d.get("timestamp")
            if not ts:
                uten_tid += 1
            elif (fra and ts < fra) or (til and ts >= til):
                continue
        modell = m.get("model") or "(ukjent modell)"
        if modell == "<synthetic>":
            continue
        mid = m.get("id")
        if not mid:
            uten_id += 1
            _legg_til(r["per_modell"].setdefault(modell, _tom()), m["usage"])
            r["runder"] += 1
            continue
        obs = (modell, _bruk(m["usage"]))
        if mid not in indeks:
            # Del alternativene med første fil. Beregn først etter siste fil.
            alternativer = [obs]
            indeks[mid] = (fil, alternativer)
            r["meldinger"].append(alternativer)
            r["runder"] += 1
            continue
        første, alternativer = indeks[mid]
        if første != fil:
            gjentatt += 1
        if obs not in alternativer:
            alternativer.append(obs)
            if første != fil:
                r["datatap"] = True
                r["advarsler"].append("ulik usage eller modell for en melding i en tidligere fil")
            elif sum(obs[1][:4]) > sum(alternativer[0][1][:4]):
                # Vis én hel observasjon i tokentabellen, aldri feltvise maksima.
                alternativer[0], alternativer[-1] = obs, alternativer[0]
    if uten_tid:
        r["advarsler"].append(f"{uten_tid} meldinger uten tidsstempel er tatt med tross --fra/--til")
    if uten_id:
        r["advarsler"].append(f"{uten_id} meldinger uten message.id (telles hver for seg)")
    if gjentatt:
        r["advarsler"].append(f"{gjentatt} melding-id-er allerede telt i en annen fil, hoppet over")
    if not har_bruk:
        r["datatap"] = True
    if not har_bruk and not r["advarsler"]:
        r["advarsler"].append("ingen meldinger med usage")
    return r


# ---------- beregning ----------

def kostnad(t, p):
    """(lav, høy) i USD for tokentall t med pris p (per million)."""
    fast = (t["input"] * p["input"] + t["cache_read"] * p["cache_read"] + t["output"] * p["output"]
            + t["cache_5m"] * p["cache_write_5m"] + t["cache_1h"] * p["cache_write_1h"]) / 1e6
    u = t["cache_ukjent"] / 1e6
    return fast + u * p["cache_write_5m"], fast + u * p["cache_write_1h"]


def beregn(r, priser):
    konflikttall, konfliktpriser, konfliktvalg = [], {}, []
    ukjente = set()
    for valg in r.pop("meldinger", []):
        modell, bruk = valg[0]
        if len(valg) == 1:
            _legg_til(r["per_modell"].setdefault(modell, _tom()), _fra_bruk(bruk))
            continue
        r["datatap"] = True
        r["advarsler"].append("ulik usage eller modell for samme melding, tokentall viser én observasjon")
        gruppe = modell if all(m == modell for m, _ in valg) else "(modellkonflikt)"
        intervaller = []
        for m, u in valg:
            pris = pris_for(priser, m)
            if pris is None:
                ukjente.add(m)
                continue
            t = _tom()
            _legg_til(t, _fra_bruk(u))
            intervaller.append(kostnad(t, pris))
        # Ved ukjent alternativ finnes ingen sikker nedre kostnad for meldingen.
        if len(intervaller) == len(valg):
            lav = min(l for l, h in intervaller)
            høy = max(h for l, h in intervaller)
            konfliktpriser.setdefault(gruppe, []).append((lav, høy))
        konflikttall.append((gruppe, bruk))
        konfliktvalg.append(valg)

    beløp = {}
    for modell, t in r["per_modell"].items():
        pris = pris_for(priser, modell)
        if pris is None:
            ukjente.add(modell)
        else:
            beløp[modell] = kostnad(t, pris)
    for gruppe, intervaller in konfliktpriser.items():
        l, h = beløp.get(gruppe, (0, 0))
        beløp[gruppe] = (l + sum(a for a, b in intervaller), h + sum(b for a, b in intervaller))
    # Nedre grense for nye inn-tokens: sikre meldinger + laveste alternativ ved konflikt. Brukes mot budsjett:
    # er selv nedre grense over budsjettet, er overskridelsen bevist også når data mangler.
    r["nye_inn_min"] = sum(t["input"] + t["cache_creation"] for t in r["per_modell"].values()) + \
        sum(min(u[0] + u[1] for _, u in valg) for valg in konfliktvalg)
    # Legg til visningstall etter prising, slik at de aldri prises en gang til.
    for gruppe, bruk in konflikttall:
        _legg_til(r["per_modell"].setdefault(gruppe, _tom()), _fra_bruk(bruk))
    r["beløp"] = beløp
    r["ukjente_modeller"] = sorted(ukjente)
    r["estimert_usd"] = {"lav": sum(l for l, h in beløp.values()), "høy": sum(h for l, h in beløp.values())}
    r["fullstendig"] = not ukjente and not r["datatap"]
    if ukjente:
        r["advarsler"].append("ingen pris for: " + ", ".join(sorted(ukjente)))
    if any(t["cache_ukjent"] for t in r["per_modell"].values()):
        r["advarsler"].append("cache-varighet ukjent for deler av cache creation: intervall 5 min–1 t")
    sum_t = _tom()
    for t in r["per_modell"].values():
        for k in sum_t:
            sum_t[k] += t[k]
    r["tokens"] = sum_t | {"nye_inn": sum_t["input"] + sum_t["cache_creation"],
                           "behandlet": sum(sum_t[k] for k in FELT)}
    return r


def samle(rader):
    per_modell, ukjente = {}, set()
    for r in rader:
        for m, t in r["per_modell"].items():
            a = per_modell.setdefault(m, _tom())
            for k in a:
                a[k] += t[k]
        ukjente |= set(r["ukjente_modeller"])
    pm = {}
    for m, t in per_modell.items():
        deler = [r["beløp"][m] for r in rader if m in r["beløp"]]
        pm[m] = {"tokens": t, "estimert_usd": None if not deler else
                 {"lav": sum(l for l, h in deler), "høy": sum(h for l, h in deler)}}
    kjent = {"lav": sum(r["estimert_usd"]["lav"] for r in rader), "høy": sum(r["estimert_usd"]["høy"] for r in rader)}
    rap = [r["rapportert_usd"] for r in rader if r["rapportert_usd"] is not None]
    sum_t = _tom()
    for r in rader:
        for k in sum_t:
            sum_t[k] += r["tokens"][k]
    fullstendig = all(r["fullstendig"] for r in rader)
    return {"oppdrag": len(rader), "runder": sum(r["runder"] for r in rader),
            "tokens": sum_t | {"nye_inn": sum_t["input"] + sum_t["cache_creation"], "behandlet": sum(sum_t[k] for k in FELT)},
            "rapportert_usd": sum(rap) if rap else None, "rapportert_antall": len(rap),
            "kjent_delsum_usd": kjent, "ukjente_modeller": sorted(ukjente), "fullstendig": fullstendig,
            "total_usd": kjent if fullstendig else None}, pm


# ---------- utdata ----------

def _tall(v, des=2):
    return f"{v:,.{des}f}".replace(",", " ").replace(".", ",")


def _usd(x):
    return "–" if x is None else _tall(x)


def _intervall(e, faktor=1.0, des=2):
    if e is None:
        return "–"
    l, h = e["lav"] * faktor, e["høy"] * faktor
    f = lambda v: _tall(v, des)
    return f(l) if abs(h - l) < 0.005 else f"{f(l)}–{f(h)}"


def overskredet(estimat, grense, fullstendig):
    """En kjent delsum kan bevise at grensen er passert."""
    if estimat["lav"] > grense:
        return True
    if fullstendig and estimat["høy"] <= grense:
        return False
    return None


def finn_okt(okt, prosjekter):
    """Finn filene til en Claude Code-økt: hovedøkt <prosjekt>/<okt>.jsonl og underagenter
    <prosjekt>/<okt>/subagents/agent-*.jsonl. Returnerer (hoved, [underagenter]); kaster ValueError hvis
    økten ikke finnes eller finnes i flere prosjekter."""
    treff = glob.glob(os.path.join(prosjekter, "*", f"{okt}.jsonl"))
    if not treff:
        raise ValueError(f"fant ingen økt {okt} under {prosjekter}")
    if len(treff) > 1:
        raise ValueError(f"økten {okt} finnes i flere prosjektmapper: " + ", ".join(treff))
    hoved = treff[0]
    under = sorted(glob.glob(os.path.join(hoved[:-len(".jsonl")], "subagents", "agent-*.jsonl")))
    return hoved, under


def _tidsrom(fil):
    første = siste = None
    with open(fil, encoding="utf-8", errors="replace") as f:
        for linje in f:
            try:
                ts = json.loads(linje).get("timestamp")
            except (json.JSONDecodeError, AttributeError):
                continue
            if ts:
                første = første or ts
                siste = ts
    return første, siste


def usikre_kandidater(hoved, under, prosjekter):
    """Andre økter (hovedfiler) hvis tidsrom overlapper hovedøkten. De KAN være isolerte kjøringer startet
    fra økten (f.eks. `claude -p`), men tilknytningen er ikke dokumentert: de listes, telles ikke."""
    fra, til = _tidsrom(hoved)
    if not fra:
        return []
    ut = []
    kjente = {os.path.realpath(hoved)} | {os.path.realpath(u) for u in under}
    for f in glob.glob(os.path.join(prosjekter, "*", "*.jsonl")):
        if os.path.realpath(f) in kjente:
            continue
        a, b = _tidsrom(f)
        if a and b and a <= til and b >= fra:
            ut.append(f)
    return sorted(ut)


def main(argv=None):
    a = argparse.ArgumentParser(description="Tokenbruk og kostnad for agentoppdrag (se docstring).")
    a.add_argument("filer", nargs="*")
    a.add_argument("--session", "--okt", dest="okt", help="Claude Code-øktens ID: finn hovedøkt og underagenter automatisk")
    a.add_argument("--prosjekter", default=os.path.expanduser("~/.claude/projects"),
                   help="mappen med Claude Codes prosjekttranskripsjoner (standard ~/.claude/projects)")
    a.add_argument("--tilknyttet", action="append", default=[], metavar="FIL",
                   help="isolert kjøring (f.eks. JSON fra claude -p) som dokumentert hører til økten")
    a.add_argument("--uten-kandidater", action="store_true", help="ikke let etter usikre kandidater (raskere)")
    a.add_argument("--budsjett", action="append", default=[], metavar="NAVN=TOKENS",
                   help="budsjett for nye inn-tokens per agent (delstreng av filnavnet)")
    a.add_argument("--budsjett-agent", action="append", default=[], metavar="NAVN=USD")
    a.add_argument("--budsjett-usd", type=float, help="samlet budsjett i USD (estimert listepris, høy verdi)")
    a.add_argument("--priser", help="prisfil (standard: nyeste i scripts/priser/)")
    a.add_argument("--valuta", help="vis også i denne valutaen (krever --kurs)")
    a.add_argument("--kurs", type=float, help="antall enheter av --valuta per USD")
    a.add_argument("--kurs-kilde", help="kilde for kursen (ellers merket «manuell»)")
    a.add_argument("--kurs-dato", help="dato for kursen")
    a.add_argument("--format", choices=["markdown", "json", "tekst"], default="markdown")
    a.add_argument("--fra", help="bare meldinger med timestamp >= denne (ISO 8601, UTC, f.eks. 2026-12-18T00:54:33Z)")
    a.add_argument("--til", help="bare meldinger med timestamp < denne (ISO 8601, UTC)")
    x = a.parse_args(argv)
    roller, kandidater = {}, []
    if x.okt:
        try:
            hoved, under = finn_okt(x.okt, x.prosjekter)
        except ValueError as e:
            a.error(str(e))
        roller[os.path.realpath(hoved)] = "hovedagent"
        for u in under:
            roller[os.path.realpath(u)] = "underagent"
        x.filer = [hoved] + under + x.filer
        if not x.uten_kandidater:
            kandidater = usikre_kandidater(hoved, under, x.prosjekter)
    for t in x.tilknyttet:
        roller[os.path.realpath(t)] = "isolert (oppgitt)"
    x.filer = x.filer + x.tilknyttet
    if not x.filer:
        a.error("oppgi filer eller --session")
    if x.valuta and x.kurs is None:
        a.error("--valuta krever --kurs (ingen kurs hentes fra nett)")
    if x.kurs is not None and (not math.isfinite(x.kurs) or x.kurs <= 0):
        a.error("--kurs må være et positivt tall")
    if x.budsjett_usd is not None and x.budsjett_usd < 0:
        a.error("--budsjett-usd kan ikke være negativt")
    try:
        budsjett = dict((k, int(v)) for k, v in (b.split("=", 1) for b in x.budsjett))
        budsjett_agent = dict((k, float(v)) for k, v in (b.split("=", 1) for b in x.budsjett_agent))
    except ValueError:
        a.error("budsjett må skrives NAVN=TALL")
    priser = last_priser(x.priser or standard_prisfil())

    sett_stier, sette_id, rader = set(), {}, []
    for f in x.filer:
        ekte = os.path.realpath(f)
        if ekte in sett_stier:
            print(f"advarsel: {f} er oppgitt to ganger og telles én gang", file=sys.stderr)
            continue
        sett_stier.add(ekte)
        if not os.path.exists(f):
            a.error(f"finnes ikke: {f}")
        r = les(f, sette_id, x.fra, x.til)
        r["rolle"] = roller.get(ekte, "oppgitt fil")
        rader.append(r)
    for r in rader:
        beregn(r, priser)
        nye = r["tokens"]["nye_inn"]
        b = next((v for k, v in budsjett.items() if k in r["navn"]), None)
        r["budsjett_tokens"] = None
        if b is not None:
            nedre = r.get("nye_inn_min", nye)
            status = "kan ikke avgjøres" if r["datatap"] else "ok"
            if nedre > b:
                status = f"over ({nedre - b:+})" + (" minst" if r["datatap"] else "")
            elif nye > b and not r["datatap"]:
                status = f"over ({nye - b:+})"
            r["budsjett_tokens"] = {"grense": b, "status": status}
        bu = next((v for k, v in budsjett_agent.items() if k in r["navn"]), None)
        r["budsjett_usd"] = None if bu is None else {"grense": bu, "overskredet": overskredet(r["estimert_usd"], bu, r["fullstendig"])}
    sum_, per_modell = samle(rader)

    def grupper(nøkkel):
        g = {}
        for r in rader:
            k = nøkkel(r)
            e = g.setdefault(k, {"oppdrag": 0, "runder": 0, "nye_inn": 0, "cache_read": 0, "output": 0,
                                 "estimert_usd": {"lav": 0.0, "høy": 0.0}, "fullstendig": True})
            e["oppdrag"] += 1; e["runder"] += r["runder"]
            for t in ("nye_inn", "cache_read", "output"):
                e[t] += r["tokens"][t]
            for t in ("lav", "høy"):
                e["estimert_usd"][t] += r["estimert_usd"][t]
            e["fullstendig"] = e["fullstendig"] and r["fullstendig"]
        return g
    per_rolle = grupper(lambda r: r["rolle"])
    per_agenttype = grupper(lambda r: r["agenttype"] or ("hovedagent" if r["rolle"] == "hovedagent" else "(ukjent agenttype)"))
    kand = []
    for k in kandidater:
        if os.path.realpath(k) in sett_stier:
            continue
        kr = beregn(les(k), priser)
        kand.append({"fil": k, "estimert_usd": kr["estimert_usd"], "runder": kr["runder"], "fullstendig": kr["fullstendig"]})
    valuta = None
    if x.valuta:
        valuta = {"kode": x.valuta.upper(), "kurs": x.kurs, "kilde": x.kurs_kilde or "manuell", "dato": x.kurs_dato}
        for e in ("kjent_delsum_usd", "total_usd"):
            v = sum_[e]
            sum_[e.replace("_usd", "_valuta")] = None if v is None else {k: v[k] * x.kurs for k in v}
    budsjett_sum = None
    if x.budsjett_usd is not None:
        kjent = sum_["kjent_delsum_usd"]
        hel = sum_["fullstendig"]
        grense = x.budsjett_usd
        eksakt = hel and kjent["lav"] == kjent["høy"]
        budsjett_sum = {"grense_usd": grense, "brukt_usd_høy": kjent["høy"] if hel else None,
                        "avvik_usd": kjent["høy"] - grense if eksakt else None,
                        "overskredet": overskredet(kjent, grense, hel), "ufullstendig": not hel}
    prisgrunnlag = {k: priser.get(k) for k in ("versjon", "fil", "kontrollert", "kilde", "valuta")}

    if x.format == "json":
        ut = {"prisgrunnlag": prisgrunnlag, "valuta": valuta, "budsjett": budsjett_sum, "sum": sum_,
              "per_modell": per_modell, "per_rolle": per_rolle, "per_agenttype": per_agenttype,
              "usikre_kandidater": kand,
              "filer": [{k: r[k] for k in ("fil", "navn", "agenttype", "beskrivelse", "format", "runder", "tokens", "rapportert_usd", "estimert_usd",
                                         "ukjente_modeller", "fullstendig", "datatap", "advarsler", "budsjett_tokens", "budsjett_usd", "rolle")}
                        | {"modeller": sorted(r["per_modell"])} for r in rader]}
        json.dump(ut, sys.stdout, ensure_ascii=False, indent=1); print(); return 0

    v = valuta
    if x.format == "markdown":
        print("| Fil | Modell | Runder | input | cache_creation | cache_read | output | nye_inn | listepris USD | budsjett |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for r in rader:
            t = r["tokens"]
            pris = (f"{r['rapportert_usd']:.3f}" if r["rapportert_usd"] is not None
                    else ("≈" + _intervall(r["estimert_usd"]).replace(",", ".") if r["fullstendig"] else "ukjent"))
            b = r["budsjett_tokens"]["status"] if r["budsjett_tokens"] else "–"
            navn = r["navn"] + (f" ({r['agenttype']}: {r['beskrivelse']})" if r["beskrivelse"] else "")
            print(f"| {navn} | {','.join(sorted(r['per_modell']))} | {r['runder']} | {t['input']} | {t['cache_creation']} | "
                  f"{t['cache_read']} | {t['output']} | {t['nye_inn']} | {pris} | {b} |")
        print()
        print("**Sum**")
        print()
        print("| | Verdi |")
        print("|---|---|")
    else:
        print("Sum")
    t = sum_["tokens"]
    mangler = []
    if sum_["ukjente_modeller"]:
        mangler.append("ingen pris for " + ", ".join(sum_["ukjente_modeller"]))
    if any(r["datatap"] for r in rader):
        mangler.append("manglende eller skadede data")
    linjer = [("Oppdrag (filer)", sum_["oppdrag"]), ("Modellrunder", sum_["runder"]),
              ("Input / cache creation / cache read / output", f"{t['input']} / {t['cache_creation']} (5 min {t['cache_5m']}, 1 t {t['cache_1h']}, ukjent {t['cache_ukjent']}) / {t['cache_read']} / {t['output']}"),
              ("Nye inn-tokens", t["nye_inn"]), ("Behandlet tokenmengde", t["behandlet"]),
              ("Rapportert av Claude Code (USD)", f"{_usd(sum_['rapportert_usd'])} ({sum_['rapportert_antall']} av {sum_['oppdrag']} filer)"),
              ("Estimert API-listepris, kjent delsum (USD)", _intervall(sum_["kjent_delsum_usd"])),
              ("Fullstendig totalsum (USD)", _intervall(sum_["total_usd"]) if sum_["fullstendig"] else
               "ufullstendig: " + ", ".join(mangler))]
    if v:
        linjer.append((f"Estimert i {v['kode']} (kurs {_tall(v['kurs'], 4)}, {v['kilde']}{', ' + v['dato'] if v['dato'] else ''})",
                       _intervall(sum_["kjent_delsum_usd"], v["kurs"]) + ("" if sum_["fullstendig"] else " (ufullstendig)")))
    if budsjett_sum:
        status = {True: "OVERSKREDET", False: "innenfor", None: "kan ikke avgjøres"}
        linjer.append(("Budsjett (USD)", f"{_tall(budsjett_sum['grense_usd'])}, "
                       + status[budsjett_sum["overskredet"]]
                       + (" (ufullstendig sum)" if budsjett_sum["ufullstendig"] else "")))
    linjer.append(("Prisgrunnlag", f"{prisgrunnlag['versjon']} (kontrollert {prisgrunnlag['kontrollert']}, {prisgrunnlag['kilde']})"))
    linjer.append(("Abonnementsbelastning", "ikke kjent (verktøyet beregner API-listepris, ikke kvote eller faktura)"))
    for k, val in linjer:
        print(f"| {k} | {val} |" if x.format == "markdown" else f"  {k}: {val}")
    if per_modell:
        print()
        if x.format == "markdown":
            print("| Modell | Nye inn | Cache read | Output | Estimert USD |")
            print("|---|---|---|---|---|")
        for m, d in sorted(per_modell.items()):
            tt = d["tokens"]
            e = _intervall(d["estimert_usd"]) if d["estimert_usd"] else "ingen pris"
            print(f"| {m} | {tt['input'] + tt['cache_creation']} | {tt['cache_read']} | {tt['output']} | {e} |"
                  if x.format == "markdown" else f"  {m}: nye inn {tt['input'] + tt['cache_creation']}, cache read {tt['cache_read']}, output {tt['output']}, {e} USD")
    if len(per_rolle) > 1 or x.okt:
        for tittel, g in (("Rolle", per_rolle), ("Agenttype", per_agenttype)):
            print()
            if x.format == "markdown":
                print(f"| {tittel} | Oppdrag | Runder | Nye inn | Cache read | Output | Estimert USD |")
                print("|---|---|---|---|---|---|---|")
            for k, e in sorted(g.items(), key=lambda kv: -kv[1]["estimert_usd"]["høy"]):
                est = _intervall(e["estimert_usd"]) + ("" if e["fullstendig"] else " (ufullstendig)")
                print(f"| {k} | {e['oppdrag']} | {e['runder']} | {e['nye_inn']} | {e['cache_read']} | {e['output']} | {est} |"
                      if x.format == "markdown" else f"  {tittel.lower()} {k}: {e['oppdrag']} oppdrag, {e['runder']} runder, {est} USD")
    if kand:
        print()
        print("Usikker tilknytning (andre økter med overlappende tidsrom; ikke med i summen):")
        for k in kand:
            print(f"- {os.path.basename(os.path.dirname(k['fil']))}/{os.path.basename(k['fil'])}: {k['runder']} runder, "
                  f"{_intervall(k['estimert_usd'])} USD" + ("" if k["fullstendig"] else " (ufullstendig)"))
    adv = [(r["navn"], w) for r in rader for w in r["advarsler"]]
    if adv:
        print()
        print("Datakvalitet:")
        for n, w in adv:
            print(f"- {n}: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
