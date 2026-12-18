#!/usr/bin/env python3
"""Permanente ID-er for hendelser og kilder (versjon 2), uten å endre dataformatet.

Hendelser lagres som tupler (dato, tekst, kilde, url, S/B/T[, "EVT-…"]) i en liste per person.
Rekkefølge, tekst og dato kan endres ved redigering, så de kan ikke brukes som identitet.
ID-registeret (JSON) ligger ved siden av dataene:

  {"versjon": 2, "neste_hendelse": 249, "neste_kilde": 174,
   "hendelser": {"EVT-000001": {"nr": 2, "dato": "...", "kilde": "...", "url": "...", "tekst": "..."}},
   "kilder":    {"SRC-000001": {"nøkkel": "https://..."}},
   "pensjonert": ["EVT-000017"],
   "logg": [{"id": "EVT-000005", "type": "sterk", "fra": {...}, "til": {...}}]}

Regler (versjon 2)
- En ID tildeles én gang og endres aldri. Pensjonerte ID-er gjenbrukes aldri.
- En hendelse kan bære ID-en selv som 6. element i tupelen. Den er da autoritativ.
- Ellers kobles hendelsen til registeret slik:
  1. eksakt: samme person, dato, kilde, url og tekst (identiske dubletter kobles i ID-rekkefølge
     og rapporteres)
  2. sterk: samme person, kilde og url, og enten samme tekst (datoen er rettet) eller samme dato
     og en tekstendring i klasse A (se klassifiser()). Bare når kandidaten er entydig begge veier.
       A  sikker språklig rettelse: store/små bokstaver, dobbeltskrivning, tegnsetting, mellomrom,
          typografi, [?], og rene stavevarianter av ord med små bokstaver (likhet >= 0,75; ikke
          tall, navn eller ord i de sensitive listene). Hansen -> Hanssen og døpt -> døbt er A.
       B  mulig samme hendelse, manuell vurdering: ufarlig småord satt inn/fjernet, endret
          ordrekkefølge, omformulering, endret ord først i setningen. Gir «svak» (uavklart).
       C  ny eller endret påstand: nye/fjernede/endrede navn (stor forbokstav midt i setningen),
          tall, årstall, alder, slektskapsord, sivilstand, usikkerhetsmarkører, negasjon,
          bevisstyrke-ord, byttet ord (likhet < 0,75). Gir «endret» (alltid uavklart; anbefaling:
          ny ID). «Far var Ole Hansen» -> «Far var Ole Johan Hansen» og «Oppført» -> «Ikke oppført»
          er C.
     Begrensninger: klassifiseringen er ordbasert. Et nytt yrke, sted eller navn med liten
     forbokstav som bare settes inn blir B, ikke C. Et navn først i en setning regnes ikke som
     navn (endring der gir B, aldri A, med mindre navneformen er lik). Tekster med ord i andre
     språk enn norsk dekkes bare av negasjonslisten.
  3. alt annet (samme dato men annen tekst, flytting til annen person, endret kilde eller url,
     splitting, sammenslåing, flere mulige kandidater) kobles ALDRI automatisk. Det rapporteres
     som «uavklart» med forslag, og må avgjøres eksplisitt med `koblinger` eller `pensjoner`.
- En forsvunnet ID uten noen kandidat pensjoneres (hendelsen er slettet), med mindre den kobles
  eksplisitt (en innførsel som er lest på nytt og skrevet helt om). En forsvunnet ID med en mulig
  kandidat er uavklart; `koble()` kaster da TvetydigKobling.
- Kilde-ID: nøkkelen er url hvis den finnes, ellers kildeteksten (normalisert). Det er en
  kildehenvisning, ikke et dokument. Se references/kildemodell.md.

Versjon 1 (lik dato eller tekstlikhet ≥ 60 % var nok) kunne gi en slettet hendelses ID til en
helt annen påstand med samme person, dato og kilde. Versjon 2 leser versjon 1-registre uendret.

Bruk som modul:
  reg = last(sti); r = analyser(reg, personer)       # ren, endrer ingenting
  par = anvend(reg, r, koblinger={"EVT-…": "h:abcd1234"}, pensjoner=["EVT-…"])
  lagre(reg, sti)
  # eller kort: par = koble(reg, personer)  (kaster TvetydigKobling ved uavklarte)
  par -> liste av (event_id, source_id, nr, hendelsestuple)

--streng / streng=True: ingen automatisk «sterk» kobling (anbefalt når navn og påstander er viktige).

Kommandolinje (tørrkjøring er standard):
  hendelses_id.py DATA.py REGISTER.json [--variabel P] [--skriv] [--rapport UT.md]
                  [--koble EVT-000001=h:abcd1234] [--pensjoner EVT-000002] [--streng]
Avslutningskode: 0 alt koblet, 1 tørrkjøring med uavklarte/feil, 2 avbrutt skriving.
"""
import json, os, re, sys, difflib, hashlib, argparse

STERK = 0.85      # tekstlikhet for automatisk kobling når dato, kilde og url er like
FORSLAG = 0.5     # under dette foreslås ikke kandidaten
VERSJON = 2


class TvetydigKobling(Exception):
    pass


def tom():
    return {"versjon": VERSJON, "neste_hendelse": 1, "neste_kilde": 1, "hendelser": {}, "kilder": {},
            "pensjonert": [], "logg": []}


def last(sti):
    if not os.path.exists(sti):
        return tom()
    with open(sti, encoding="utf-8") as f:
        reg = json.load(f)
    reg.setdefault("pensjonert", []); reg.setdefault("logg", [])
    return reg


def lagre(reg, sti):
    reg = dict(reg)
    reg["versjon"] = VERSJON
    reg["hendelser"] = dict(sorted(reg["hendelser"].items()))
    reg["kilder"] = dict(sorted(reg["kilder"].items()))
    reg["pensjonert"] = sorted(set(reg["pensjonert"]))
    reg.setdefault("logg", [])
    rek = ["versjon", "neste_hendelse", "neste_kilde", "hendelser", "kilder", "pensjonert", "logg"]
    tekst = json.dumps({k: reg[k] for k in rek}, ensure_ascii=False, indent=1) + "\n"
    if os.path.exists(sti) and open(sti, encoding="utf-8").read() == tekst:
        return False
    with open(sti, "w", encoding="utf-8") as f:
        f.write(tekst)
    return True


def kildenøkkel(kilde, url):
    if url:
        return url.strip()
    return re.sub(r"\s+", " ", kilde or "").strip().lower()


def avtrykk(nr, h):
    return {"nr": nr, "dato": h[0], "kilde": h[2], "url": h[3] or "", "tekst": h[1]}


def hash_for(nr, h):
    a = avtrykk(nr, h)
    s = "\x1f".join(str(a[k]) for k in ("nr", "dato", "kilde", "url", "tekst"))
    return "h:" + hashlib.sha1(s.encode("utf-8")).hexdigest()[:8]


def _nøkkel(a):
    return json.dumps(a, sort_keys=True, ensure_ascii=False)


def _likhet(a, b):
    return difflib.SequenceMatcher(None, a or "", b or "").ratio()


NEGASJON = {"ikke", "ikkje", "ingen", "intet", "ikkeno", "uten", "aldri", "ej", "icke", "inte", "not", "no", "never", "nicht", "kein", "keine"}
_ORD = re.compile(r"[\wÆØÅæøåÄÖäöÜüß]+", re.UNICODE)


def _navnform(ord_):
    """Navn sammenlignes uten store/små bokstaver og dobbeltskrivning (Hansen = Hanssen; diakritiske
    tegn regnes som forskjell). Alle andre forskjeller (Christian/Christiana,
    Karen/Karin, Ola/Ole) er et annet navn. Likhetsprosent brukes ikke: den skiller ikke omstaving
    fra et annet, nesten likt navn."""
    return re.sub(r"(.)\1+", r"\1", ord_.lower())


# --- Klassifisering av tekstendringer (A/B/C) -------------------------------------------------
# Alle ord sammenlignes med små bokstaver. Lister er bevisst konservative: et ord i en liste
# gjør enhver endring som berører det til klasse C. Ord som ikke står i en liste, og som ikke er
# tall eller navn (stor forbokstav midt i setningen), er «ufarlige» og gir bare klasse B når de
# settes inn eller fjernes. Begrensning: et nytt yrke, sted eller navn skrevet med liten
# forbokstav som bare settes inn (f.eks. «og bonde»), blir B, ikke C.
USIKKERHET = {"trolig", "mulig", "muligens", "sannsynlig", "sannsynligvis", "angivelig", "kanskje",
              "antatt", "visstnok", "formodentlig", "usikker", "usikkert", "antakelig", "antagelig"}
SIVILSTAND = {"gift", "ugift", "enke", "enkemann", "ungkar", "pike", "enkling", "skilt", "forlovet",
              "ungkarl", "jomfru", "separert", "samboer", "gifta", "enka"}
BEVISSTYRKE = {"dokumentert", "bekreftet", "avkreftet", "svekket", "sikker", "sikkert", "bekrefter", "avkrefter"}
_SLEKT_ROT = ("far", "mor", "sønn", "sønner", "datter", "døtre", "bror", "brødre", "søster", "søstre",
              "mann", "hustru", "kone", "barn", "foreldre", "svoger", "svigerinne", "fetter", "kusine",
              "onkel", "tante", "nevø", "niese", "søsken", "gutt", "pike", "ektefelle", "enke")
SLEKTSKAP = {"farfar", "farmor", "morfar", "mormor", "besteforeldre", "oldefar", "oldemor", "bestefar",
             "bestemor", "barnebarn", "søskenbarn", "stefar", "stemor", "svigerfar", "svigermor"}
_SLEKT_RE = re.compile(r"^(?:sviger|ste|halv|bonus|fe|mo|far|mor|olde)?(?:" + "|".join(_SLEKT_ROT) + r")(?:s|en|et|a|er|ene)?$")
# Begivenhetsord som kan stå først i en tekst og stavevarianter av hverandre (døpt/døbt).
HENDELSESORD = {"døpt", "døbt", "født", "død", "konfirmert", "begravet", "begravd", "oppført", "bosatt",
                "viet", "vigd", "innskrevet", "nevnt", "registrert", "fadder", "dåp", "bodde"}
_SLUTT = re.compile(r"[.!?]$")
GRENSE_STAVING = 0.75   # lavere ordlikhet = byttet ord (ikke stavevariant)


def _sensitiv(w):
    """Begrunnelse hvis ordet (små bokstaver) er i en sensitiv liste, ellers None."""
    if w in NEGASJON:
        return "negasjon"
    if w in USIKKERHET:
        return "usikkerhetsmarkør"
    if w in BEVISSTYRKE:
        return "bevisstyrke-ord"
    if w in SIVILSTAND:
        return "sivilstand"
    if w in SLEKTSKAP or _SLEKT_RE.match(w):
        return "slektskapsord"
    return None


def _tokens(tekst):
    """Liste av (ord, original, setningsstart). Setningsstart: første ord, eller ord etter . ! ?
    bak et ord på minst tre tegn (forkortelser som «f.» og initialer gir ikke setningsstart)."""
    ut, forrige, slutt_forrige = [], "", True
    pos = 0
    for m in _ORD.finditer(tekst or ""):
        mellom = tekst[pos:m.start()]
        start = not ut or (len(forrige) >= 3 and bool(_SLUTT.search(re.sub(r"[\s»«\"')\]]+$", "", mellom))))
        ut.append((m.group().lower(), m.group(), start))
        forrige, pos = m.group(), m.end()
    return ut


def _farlig(tok, rolle):
    """Begrunnelse (klasse C) hvis et endret ord (sett inn/fjernet/byttet) rører en påstand."""
    lav, orig, start = tok
    if any(c.isdigit() for c in lav):
        return f"{rolle} tall/dato «{orig}»"
    if orig[:1].isupper() and not start:
        return f"{rolle} navn «{orig}»"
    s = _sensitiv(lav)
    if s:
        return f"{rolle} {s} «{orig}»"
    return None


def klassifiser(a, b):
    """Klassifiser endringen a → b: (klasse, begrunnelse).
    A = sikker språklig rettelse (store/små bokstaver, dobbeltskrivning, tegnsetting, mellomrom,
        typografi, [?]-markering, ren stavevariant av vanlig ord med små bokstaver).
    B = mulig samme hendelse, krever manuell vurdering (ufarlig småord satt inn/fjernet, endret
        ordrekkefølge, omformulering uten sensitive endringer, endret ord først i setningen).
    C = ny eller endret påstand (navn, sted, tall, slektskap, sivilstand, usikkerhet, negasjon,
        bevisstyrke, byttet ord som ikke er stavevariant)."""
    ta, tb = _tokens(a), _tokens(b)
    wa, wb = [t[0] for t in ta], [t[0] for t in tb]
    if (set(wa) & NEGASJON) != (set(wb) & NEGASJON):
        return "C", "negasjon lagt til eller fjernet"
    if wa == wb:
        return "A", "bare store/små bokstaver, tegnsetting, mellomrom, typografi eller [?]"
    if sorted(wa) == sorted(wb):
        return "B", "endret ordrekkefølge (samme ord)"
    c, b_grunner, a_grunner = [], [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        gamle, nye = ta[i1:i2], tb[j1:j2]
        if op == "replace" and len(gamle) == len(nye):
            for x, y in zip(gamle, nye):
                f = _farlig(x, "endret") if _sensitiv(x[0]) or any(ch.isdigit() for ch in x[0]) else None
                f = f or (_farlig(y, "endret til") if _sensitiv(y[0]) or any(ch.isdigit() for ch in y[0]) else None)
                if f:
                    c.append(f); continue
                navn = (x[1][:1].isupper() and not x[2]) or (y[1][:1].isupper() and not y[2])
                lik = _likhet(x[0], y[0])
                if navn:
                    if _navnform(x[0]) != _navnform(y[0]):
                        c.append(f"navn endret «{x[1]}» → «{y[1]}»")
                    else:
                        a_grunner.append(f"navneform «{x[1]}» → «{y[1]}»")
                elif x[2] or y[2]:                      # ord først i setningen kan være et navn
                    if _navnform(x[0]) == _navnform(y[0]) or (x[0] in HENDELSESORD and y[0] in HENDELSESORD and lik >= GRENSE_STAVING):
                        a_grunner.append(f"stavevariant «{x[1]}» → «{y[1]}»")
                    else:
                        b_grunner.append(f"ord først i setning endret «{x[1]}» → «{y[1]}» (kan være navn)")
                elif lik < GRENSE_STAVING:
                    c.append(f"ord byttet «{x[1]}» → «{y[1]}» (likhet {lik:.2f})")
                else:
                    a_grunner.append(f"stavevariant «{x[1]}» → «{y[1]}»")
            continue
        for t in gamle:
            f = _farlig(t, "fjernet")
            if f: c.append(f)
        for t in nye:
            f = _farlig(t, "innsatt")
            if f: c.append(f)
        b_grunner.append({"insert": "ufarlig ord satt inn", "delete": "ufarlig ord fjernet",
                              "replace": "omformulering"}[op] + ": «" + " ".join(t[1] for t in gamle) + "» → «"
                             + " ".join(t[1] for t in nye) + "»")
    if c:
        return "C", "; ".join(c)
    if b_grunner:
        return "B", "; ".join(b_grunner)
    return "A", "; ".join(a_grunner) or "språklig rettelse"


def tekstretting(a, b):
    """Bakoverkompatibel: sant bare når klassifiser(a, b) gir klasse A (sikker språklig rettelse).
    B (mulig samme hendelse) og C (endret påstand) gir usant."""
    return klassifiser(a, b)[0] == "A"


def _ny(reg, felt, prefiks):
    n = reg[felt]
    reg[felt] = n + 1
    return f"{prefiks}-{n:06d}"


def _eksplisitt(h):
    return h[5] if len(h) > 5 and isinstance(h[5], str) and h[5].startswith("EVT-") else None


def _vurder(v, nr, h):
    """Forholdet mellom et lagret avtrykk v og en hendelse: (type, poeng) eller (None, 0)."""
    samme_kilde = v["kilde"] == h[2] and (v.get("url") or "") == (h[3] or "")
    lik = _likhet(v["tekst"], h[1])
    if v["nr"] == nr and samme_kilde:
        if v["tekst"] == h[1]:
            return "sterk", 2.0            # bare datoen er rettet
        kl = klassifiser(v["tekst"], h[1])[0]
        if kl == "C":
            return "endret", lik           # ny eller endret påstand: alltid uavklart, anbefal ny ID
        if v["dato"] == h[0] and lik >= STERK and kl == "A":
            return "sterk", 1.0 + lik      # sikker språklig rettelse (klasse A)
        if v["dato"] == h[0] or lik >= FORSLAG:
            return "svak", lik             # klasse B, eller A uten nok likhet / med endret dato
        return None, 0
    if v["nr"] != nr and samme_kilde and v["tekst"] == h[1] and v["dato"] == h[0]:
        return "flyttet", 1.0              # til en annen person
    delvis = v["kilde"] == h[2] or (bool(v.get("url")) and v.get("url") == (h[3] or ""))
    if v["nr"] == nr and delvis and (lik >= STERK or v["dato"] == h[0] and lik >= FORSLAG):
        return "kildeendring", lik         # kildehenvisning eller url er endret
    return None, 0


def analyser(reg, personer, streng=False):
    """Ren analyse (endrer ikke reg). streng=True: ingen automatisk «sterk» kobling; alt som ikke er
    eksakt eller eksplisitt blir uavklart og må avgjøres med koblinger (ingen heuristikk i det hele tatt)."""
    alle = [(p["nr"], h) for p in personer for h in p["hendelser"]]
    hendelser = reg["hendelser"]
    pensjonert = set(reg.get("pensjonert", []))
    tildelt, feil, dubletter, brukt = {}, [], [], set()
    for i, (nr, h) in enumerate(alle):           # 0: eksplisitte ID-er i dataene
        eid = _eksplisitt(h)
        if not eid:
            continue
        if eid in pensjonert:
            feil.append(f"{eid} er pensjonert og kan ikke brukes igjen")
        elif eid in brukt:
            feil.append(f"{eid} er brukt på flere hendelser")
        else:
            tildelt[i] = (eid, "eksplisitt"); brukt.add(eid)
    per_avtrykk = {}                              # 1: eksakte avtrykk, lavest ID først
    for eid in sorted(hendelser):
        if eid not in brukt:
            per_avtrykk.setdefault(_nøkkel(hendelser[eid]), []).append(eid)
    teller = {}
    for i, (nr, h) in enumerate(alle):
        k = _nøkkel(avtrykk(nr, h))
        teller.setdefault(k, []).append(i)
        if i in tildelt:
            continue
        kø = per_avtrykk.get(k)
        if kø:
            eid = kø.pop(0); tildelt[i] = (eid, "eksakt"); brukt.add(eid)
    for ii in teller.values():
        if len(ii) > 1:
            dubletter.append({"hash": hash_for(*alle[ii[0]]), "antall": len(ii)})
    forsvunne = [eid for eid in sorted(hendelser) if eid not in brukt]   # 2: kandidater
    nye = [i for i in range(len(alle)) if i not in tildelt]
    kand, omvendt = {}, {}
    for eid in forsvunne:
        for i in nye:
            t, p = _vurder(hendelser[eid], *alle[i])
            if t:
                kand.setdefault(eid, []).append((t, p, i))
                omvendt.setdefault(i, []).append((t, p, eid))
    sterk = {eid: ks[0][2] for eid, ks in kand.items()
             if not streng and len(ks) == 1 and ks[0][0] == "sterk" and len(omvendt[ks[0][2]]) == 1}
    uavklart = {eid: sorted(ks, key=lambda x: (-x[1], x[2])) for eid, ks in kand.items() if eid not in sterk}
    return {"alle": alle, "tildelt": tildelt, "sterk": sterk, "uavklart": uavklart,
            "nye": [i for i in nye if i not in sterk.values()],
            "pensjoneres": [eid for eid in forsvunne if eid not in kand],
            "dubletter": dubletter, "feil": feil}


def anvend(reg, r, koblinger=None, pensjoner=None):
    """Oppdater registeret etter analysen. koblinger {EVT: "h:…"} bekrefter uavklarte koblinger,
    pensjoner [EVT] pensjonerer dem. Uten avgjørelse kastes TvetydigKobling (registeret uendret)."""
    koblinger, pensjoner = dict(koblinger or {}), set(pensjoner or [])
    if r["feil"]:
        raise TvetydigKobling("; ".join(r["feil"]))
    alle = r["alle"]
    hashes = {}
    for i in range(len(alle)):
        hashes.setdefault(hash_for(*alle[i]), i)
    tildelt = {i: eid for i, (eid, _) in r["tildelt"].items()}
    logg = []
    for eid, i in sorted(r["sterk"].items()):
        tildelt[i] = eid
        logg.append({"id": eid, "type": "sterk", "fra": reg["hendelser"][eid], "til": avtrykk(*alle[i])})
    rest = []
    ukjent = set(koblinger) - set(r["uavklart"]) - set(r["pensjoneres"])
    if ukjent:
        raise TvetydigKobling("kan bare koble forsvunne ID-er: " + ", ".join(sorted(ukjent)))
    for eid in sorted(set(r["uavklart"]) | (set(koblinger) & set(r["pensjoneres"]))):
        if eid in koblinger:
            i = hashes.get(koblinger[eid])
            if i is None or i in tildelt:
                raise TvetydigKobling(f"{eid}: {koblinger[eid]} finnes ikke eller er allerede koblet")
            tildelt[i] = eid
            logg.append({"id": eid, "type": "bekreftet", "fra": reg["hendelser"][eid], "til": avtrykk(*alle[i])})
        elif eid in pensjoner:
            logg.append({"id": eid, "type": "pensjonert", "fra": reg["hendelser"][eid]})
        elif eid in r["uavklart"]:
            rest.append(eid)
    if rest:
        raise TvetydigKobling("uavklarte ID-er: " + ", ".join(rest)
                              + ". Kjør tørrkjøring og avgjør med koblinger/--koble eller pensjoner/--pensjoner")
    reg["logg"].extend(logg)
    kilde_id = {v["nøkkel"]: k for k, v in reg["kilder"].items()}
    brukt, resultat = set(), []
    for i, (nr, h) in enumerate(alle):
        eid = tildelt.get(i) or _ny(reg, "neste_hendelse", "EVT")
        reg["hendelser"][eid] = avtrykk(nr, h)
        brukt.add(eid)
        nøkkel = kildenøkkel(h[2], h[3])
        sid = kilde_id.get(nøkkel)
        if not sid:
            sid = _ny(reg, "neste_kilde", "SRC")
            reg["kilder"][sid] = {"nøkkel": nøkkel}
            kilde_id[nøkkel] = sid
        resultat.append((eid, sid, nr, h))
    for eid in list(reg["hendelser"]):
        if eid not in brukt:
            reg["pensjonert"].append(eid)
            del reg["hendelser"][eid]
    return resultat


def koble(reg, personer, koblinger=None, pensjoner=None, streng=False):
    """Analyser og anvend i ett. Kaster TvetydigKobling hvis noe må avgjøres manuelt."""
    return anvend(reg, analyser(reg, personer, streng), koblinger, pensjoner)


def rapport(reg, r):
    """Kontrollrapport (markdown) for en analyse."""
    alle, ut = r["alle"], []
    typer = [t for _, t in r["tildelt"].values()]
    ut.append("# Kontrollrapport for hendelses-ID-er\n")
    for navn, verdi in [("Hendelser i dataene", len(alle)), ("ID-er i registeret", len(reg["hendelser"])),
                        ("Pensjonerte ID-er", len(reg.get("pensjonert", []))),
                        ("Eksplisitte ID-er i dataene", typer.count("eksplisitt")), ("Eksakte treff", typer.count("eksakt")),
                        ("Sterke koblinger (automatisk)", len(r["sterk"])), ("Uavklarte", len(r["uavklart"])),
                        ("Pensjoneres (slettet, ingen kandidat)", len(r["pensjoneres"])), ("Nye hendelser", len(r["nye"])),
                        ("Identiske dubletter", len(r["dubletter"])), ("Feil", len(r["feil"]))]:
        ut.append(f"- {navn}: {verdi}")
    ut += [f"- FEIL: {f}" for f in r["feil"]]
    if r["dubletter"]:
        ut.append("\n## Identiske hendelser\n")
        ut += [f"- {d['hash']}: {d['antall']} like" for d in r["dubletter"]]
    if r["sterk"]:
        ut.append("\n## Sterke koblinger\n")
        for eid, i in sorted(r["sterk"].items()):
            v = reg["hendelser"][eid]; nr, h = alle[i]
            ut.append(f"- {eid} (nr {nr}): «{v['dato']} | {v['tekst'][:70]}» → «{h[0]} | {h[1][:70]}»")
    if r["uavklart"]:
        ut.append("\n## Uavklarte (må avgjøres)\n")
        for eid, ks in sorted(r["uavklart"].items()):
            v = reg["hendelser"][eid]
            ut.append(f"- {eid} (nr {v['nr']}, {v['dato']}, «{v['tekst'][:70]}»):")
            for t, p, i in ks:
                nr, h = alle[i]
                ut.append(f"  - {t} {p:.2f}: --koble {eid}={hash_for(nr, h)}  (nr {nr}, {h[0]}, «{h[1][:70]}»)")
                if t in ("svak", "endret", "sterk") and v["nr"] == nr:
                    kl, grunn = klassifiser(v["tekst"], h[1])
                    ut.append(f"    - klasse {kl}: {grunn}")
                    if t == "endret":
                        ut.append(f"    - anbefaling: endret påstand, gi hendelsen ny ID (--pensjoner {eid}); ikke koble")
            ut.append(f"  - eller: --pensjoner {eid}")
    if r["pensjoneres"]:
        ut.append("\n## Pensjoneres\n")
        for eid in r["pensjoneres"]:
            v = reg["hendelser"][eid]
            ut.append(f"- {eid} (nr {v['nr']}, {v['dato']}, «{v['tekst'][:70]}»)")
    if r["nye"]:
        ut.append("\n## Nye hendelser\n")
        for i in r["nye"]:
            nr, h = alle[i]
            ut.append(f"- {hash_for(nr, h)} (nr {nr}, {h[0]}, «{h[1][:70]}»)")
    return "\n".join(ut) + "\n"


def _main(argv=None):
    import runpy, io, contextlib, copy
    a = argparse.ArgumentParser(description="Tørrkjøring og migrering av hendelses-ID-er")
    a.add_argument("data"); a.add_argument("register")
    a.add_argument("--variabel", default="P")
    a.add_argument("--skriv", action="store_true", help="oppdater registeret (ellers bare tørrkjøring)")
    a.add_argument("--streng", action="store_true", help="ingen automatiske koblinger utover eksakte treff og eksplisitte ID-er")
    a.add_argument("--rapport")
    a.add_argument("--koble", action="append", default=[], metavar="EVT=h:hash")
    a.add_argument("--pensjoner", action="append", default=[], metavar="EVT")
    x = a.parse_args(argv)
    data = os.path.abspath(x.data)
    cwd = os.getcwd(); os.chdir(os.path.dirname(data))
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            P = runpy.run_path(data)[x.variabel]
    finally:
        os.chdir(cwd)
    reg = last(x.register)
    før = set(reg["hendelser"])
    r = analyser(reg, P, x.streng)
    tekst = rapport(reg, r)
    if x.rapport:
        with open(x.rapport, "w", encoding="utf-8") as f:
            f.write(tekst)
    print(tekst)
    if not x.skriv:
        print("Tørrkjøring: registeret er ikke endret.")
        return 1 if (r["uavklart"] or r["feil"]) else 0
    ny = copy.deepcopy(reg)
    try:
        anvend(ny, r, dict(k.split("=", 1) for k in x.koble), x.pensjoner)
    except TvetydigKobling as e:
        print("Avbrutt:", e); return 2
    tapt = før - set(ny["hendelser"]) - set(ny["pensjonert"])
    if tapt:
        print("Avbrutt: ID-er ville forsvinne uten pensjonering:", sorted(tapt)); return 2
    print("Registeret oppdatert." if lagre(ny, x.register) else "Registeret var allerede oppdatert.")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
