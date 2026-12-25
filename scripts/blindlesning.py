#!/usr/bin/env python3
"""Isolerte, uavhengige blindlesninger av samme innførsel (paleograf) med lekkasjekontroll og sammenligning.

  blindlesning.py forbered --bilde FIL [--utsnitt x0,y0,x1,y1] [--antall N] [--ut MAPPE] [--forventet-fil FIL]
                            N er 2 når --antall utelates.
  blindlesning.py kontroller MAPPE [--isolasjon auto|streng|standard]
  blindlesning.py les MAPPE [--modell claude-opus-5-6] [--maks-usd 1.0] [--maks-runder 8] [--isolasjon auto|streng|standard]
                            [--claude-bin claude] [--kjor]
  blindlesning.py sammenlign MAPPE [--format markdown|json]

Struktur (MAPPE = --ut):
  MAPPE/lesning-1/ ... lesning-N/   hver leser ser bare sin egen mappe (cwd):
      bilde.jpg (helside, innførselen markert med ramme), bilde-utsnitt.jpg, bilde-utsnitt-2x.jpg,
      bilde-kontrast.jpg, instruks.txt (standardinstruksen ordrett fra references/transcription.md),
      systemprompt.md (paleografens agentdefinisjon uten frontmatter og uten stier),
      transcription.md (lokal kopi; research-protocol.md utelates med vilje)
  MAPPE/.fasit-<tilfeldig>/   manifest.json (kilde, SHA-256, utsnitt, tid), forventet.txt (bare til lekkasjekontroll),
                  svar-N.json (rå `claude -p --output-format json`), kjoring-N.json, bruk.json

`les` er tørrkjøring uten --kjor. Med --kjor startes `claude -p` (betalt modellkall) sekvensielt, én per leser, med
cwd = lesemappen, etter at `kontroller` har bestått. Instruksen sendes på stdin (--tools er variadisk og ville
ellers ha slukt en posisjonsargument). Kostnad og tokens hentes med agentbruk.py (ingen egen prislogikk).

Isolasjonsnivåer (fakta fra Claude Code-dokumentasjonen, kontrollert desember 2026):
  streng    `--bare`: hopper over hooks, skills, kommandoer, underagenter, MCP, auto memory og CLAUDE.md.
            Krever ANTHROPIC_API_KEY (API-fakturering; abonnementsinnlogging brukes ikke). `.claude/agents` lastes
            ikke, så instruksene gis med --system-prompt-file.
  standard  `claude -p` uten --bare laster ~/.claude/CLAUDE.md, auto memory, skills, hooks og MCP som en
            interaktiv økt. Dempes med --append-system-prompt-file, --disable-slash-commands, --strict-mcp-config,
            --tools Read, men brukerens CLAUDE.md, auto memory og hooks lastes fortsatt.

Blindhetsgrader og begrensninger:
  B0  Forventet lesning kjent: en forventet term finnes i filnavn, instruks, systemprompt, metadata eller
      brukerens kontekst, eller leseren melder selv «blind: nei». Lesningen er en kontrollesning, ikke blind.
  B1  Nøytral instruks, men eksisterende prosjektkontekst: lesemappen ligger i et git-repo eller under
      AGENTS.md/.codex eller CLAUDE.md/.claude (f.eks. paleograf via Agent-verktøyet i prosjektmappa). Git-status, filnavn og
      prosjektinstrukser kan avsløre forventede navn uten at kontrollen ser det. `forbered` lager aldri slike mapper.
  B2  Isolert arbeidsmappe utenfor git, men global brukerkontekst (standard isolasjon): brukerens CLAUDE.md,
      auto memory, hooks fra plugins, MCP-instrukser og øktens brukeropplysninger (f.eks. e-post) lastes.
      Kontrollen sjekker CLAUDE.md, memory og skill-tekster mot hele termer, men ser ikke hooks, MCP-instrukser
      eller brukeropplysninger. Er et forventet etternavn det samme som brukerens, er lesningen i praksis B0 for
      det navnet. Også streng isolasjon uten forventede termer gir B2 (lekkasje ikke kontrollert).
  B3  Isolert kjøring uten prosjekt- og brukerkontekst (`--bare`, krever ANTHROPIC_API_KEY), og forventede termer
      er oppgitt og ikke funnet. Gjenstående risiko: bildet selv (stempel, påskrift, filnavn i arkivets vannmerke),
      modellens egen kunnskap om kjente kilder, og at kontrollen er statisk.
  Leserens egen «blind: nei» setter alltid graden til B0 i sammenligningen.

Begrensninger (les dette):
  * Kontrollen er statisk. Den ser etter forventede termer i det verktøyet selv har lagt i lesemappene og i
    brukerens CLAUDE.md/memory/skills-tekster. Den kan ikke se hva som faktisk ble lastet i en kjøring.
  * Observert i en tidligere isolert kjøring (transkripsjon under ~/.claude/projects/, mappe uten git og uten
    CLAUDE.md oppover, standard isolasjon): lastet var brukerens globale CLAUDE.md (hele innholdet),
    en SessionStart-hook fra et installert plugin (tekst injisert i konteksten), MCP-instruksjoner fra
    tilkoblede tjenester (flere KB), brukerens e-postadresse (session_context), dato og modellidentitet. IKKE lastet:
    git-status, prosjekt-CLAUDE.md, skill-liste og agentliste. Altså ga isolasjonen en ren filkontekst, men
    brukerprofilen lekker alltid under «standard». Bruk «streng» eller hold brukerprofilen fri for slektsdata.
  * Hooks fra plugins og brukerinnstillinger kan ikke slås av med de dokumenterte flaggene under «standard».
  * Read-verktøyet er ikke sandkasset til cwd i vår kontroll; .fasit/ ligger i samme overmappe og kan i
    prinsippet leses hvis en leser gjetter stien. Lesemappenes stier inneholder ikke «.fasit», og systemprompten
    nevner den ikke, men dette er ikke en teknisk sperre.
  * Delstrengkontrollen (≥4 tegn) brukes på stier, filnavn, bildemetadata og ukjente filer i lesemappene.
    Verktøyets egne faste tekster (instruks, systemprompt, referansekopier) og brukerens CLAUDE.md, memory og
    skills sjekkes mot hele termer, fordi delstrenger der gir falske treff i vanlige ord («jeld» i «gjelder»).
  * En blindlesning med modell er aldri en uavhengig kilde: N lesninger av samme innførsel er én historisk kilde.
  * Sammenligningen er ordnivå (difflib) på diplomatisk del av svaret; den finner seksjonen med en enkel
    overskriftsheuristikk («diplomatisk» … «normalis»/«oversett»), ellers brukes hele svaret.
"""
import argparse, datetime, difflib, glob, hashlib, json, os, re, shutil, shlex, subprocess, sys, tempfile, unicodedata

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PALEOGRAF_MODELL = "claude-opus-5-6"
BILDEFILER = ["bilde.jpg", "bilde-utsnitt.jpg", "bilde-utsnitt-2x.jpg", "bilde-kontrast.jpg"]
REFERANSER = ["transcription.md"]   # research-protocol.md utelates: genealogiske eksempler og hypoteser kan påvirke lesningen
VERKTOYTEKSTER = set(REFERANSER) | {"instruks.txt", "systemprompt.md"}
FASIT = ".fasit"   # prefiks; den faktiske mappen får en tilfeldig endelse (.fasit-<hex>) som ikke kan gjettes


# Blindhetsgrader (verktøyets vurdering; leserens egen «blind: nei» gir alltid B0):
GRADER = {
    "B0": "forventet lesning kjent (lekkasje funnet eller leseren melder «blind: nei»)",
    "B1": "nøytral instruks, men med eksisterende prosjektkontekst (git-repo eller CLAUDE.md/.claude)",
    "B2": "isolert arbeidsmappe, men med global brukerkontekst (standard isolasjon), eller uten lekkasjekontroll",
    "B3": "isolert kjøring uten prosjekt- og brukerkontekst (streng, --bare), kontrollert for lekkasje",
    "ikke vurdert": "kontrollen kunne ikke gjennomføres (se feil)",
}


def blindhetsgrad(lekkasje, prosjektkontekst, feil, niva, har_termer):
    """B0–B3 etter reglene i GRADER. Lekkasje går foran alt; deretter prosjektkontekst; deretter isolasjonsnivå.
    B3 krever streng isolasjon OG forventede termer å kontrollere mot (ellers er lekkasje ikke kontrollert)."""
    if lekkasje:
        return "B0"
    if prosjektkontekst:
        return "B1"
    if feil:
        return "ikke vurdert"
    if niva == "streng" and har_termer:
        return "B3"
    return "B2"


def _ny_fasit(ut):
    import secrets
    eksisterende = sorted(glob.glob(os.path.join(ut, FASIT + "-*")))
    return eksisterende[0] if eksisterende else os.path.join(ut, f"{FASIT}-{secrets.token_hex(8)}")


# ---------------------------------------------------------------- hjelpere
def _ok_magick():
    return shutil.which("magick") is not None


def _magick(*args):
    r = subprocess.run(["magick", *map(str, args)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"magick feilet: {' '.join(map(str, args))}: {r.stderr.strip()}")
    return r.stdout


def sha256(sti):
    h = hashlib.sha256()
    with open(sti, "rb") as f:
        for blokk in iter(lambda: f.read(1 << 20), b""):
            h.update(blokk)
    return h.hexdigest()


def _konfigmappe():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


_TRANS = str.maketrans({"ø": "o", "æ": "ae", "ð": "d", "þ": "th", "œ": "oe", "ł": "l"})


def norm(s):
    s = unicodedata.normalize("NFKD", s.casefold())
    s = "".join(c for c in s if not unicodedata.combining(c)).translate(_TRANS)
    return re.sub(r"\s+", " ", re.sub(r"[^0-9a-z]+", " ", s)).strip()


def _les_termer(sti):
    ut = []
    for linje in _lesfil(sti).splitlines():
        linje = linje.strip()
        if linje and not linje.startswith("#"):
            ut.append(linje)
    return ut


def _finn_oppover(start):
    """(git_rot, claude_md_mappe): første mappe oppover med .git, og første med CLAUDE.md/.claude."""
    p = os.path.realpath(start)
    hjem = os.path.realpath(os.path.expanduser("~"))
    git = cl = None
    while True:
        if git is None and os.path.exists(os.path.join(p, ".git")):
            git = p
        if cl is None:
            har = os.path.exists(os.path.join(p, "CLAUDE.md")) or os.path.exists(os.path.join(p, "CLAUDE.local.md"))
            har = har or any(os.path.exists(os.path.join(p, f)) for f in ("AGENTS.md", "AGENTS.override.md"))
            if p != hjem and any(os.path.isdir(os.path.join(p, f)) for f in (".claude", ".codex")):
                har = True            # ~/.claude er brukerkonfigurasjon, ikke prosjektkonfigurasjon
            if har:
                cl = p
        ny = os.path.dirname(p)
        if ny == p:
            return git, cl
        p = ny


def _lesfil(sti):
    with open(sti, encoding="utf-8") as f:
        return f.read()


def _skriv(sti, tekst, mode="w"):
    with open(sti, mode, encoding="utf-8") as f:
        f.write(tekst)


def _skrivjson(sti, d):
    _skriv(sti, json.dumps(d, ensure_ascii=False, indent=1))


def _lesjson(sti):
    with open(sti, encoding="utf-8") as f:
        return json.load(f)


def _fasit(mappe):
    return _ny_fasit(mappe)


def _manifest(mappe):
    sti = os.path.join(_fasit(mappe), "manifest.json")
    if not os.path.exists(sti):
        raise SystemExit(f"feil: {sti} finnes ikke (kjør `forbered` først)")
    return _lesjson(sti)


def _termer(mappe):
    sti = os.path.join(_fasit(mappe), "forventet.txt")
    return _les_termer(sti) if os.path.exists(sti) else []


# ---------------------------------------------------------------- standardinstruks og systemprompt
def standardinstruks(skilldir=ROT):
    tekst = _lesfil(os.path.join(skilldir, "references", "transcription.md"))
    del_ = tekst.split("Bruk denne instruksen ordrett:", 1)
    if len(del_) < 2:
        raise SystemExit("feil: fant ikke «Bruk denne instruksen ordrett:» i transcription.md")
    linjer = []
    for l in del_[1].splitlines():
        m = re.match(r"\s*>\s?(.*)$", l)
        if m:
            linjer.append(m.group(1).rstrip())
        elif linjer:
            break
    if not linjer:
        raise SystemExit("feil: fant ingen sitert instruks i transcription.md")
    return "\n".join(linjer) + "\n"


def systemprompt(skilldir=ROT):
    tekst = _lesfil(os.path.join(skilldir, "agents", "paleographer.md"))
    if tekst.startswith("---"):
        tekst = tekst.split("---", 2)[2]
    tekst = tekst.replace("{{SKILL_DIR}}/references/", "").replace("{{SKILL_DIR}}", ".").strip() + "\n"
    tekst += ("\n## Arbeidsmappen\n\nDu har bare verktøyet Read. Arbeidsmappen inneholder: bilde.jpg (hele siden, innførselen "
              "markert med ramme), bilde-utsnitt.jpg, bilde-utsnitt-2x.jpg (forstørret), bilde-kontrast.jpg, "
              "og transcription.md. research-protocol.md er utelatt med vilje; hopp over henvisninger til den. Det finnes ingen oppdragspakke. Les ingenting utenfor "
              "arbeidsmappen. Begynn svaret med «blind: ja» eller «blind: nei» og skriv først den diplomatiske "
              "transkripsjonen under overskriften «Diplomatisk transkripsjon» i en kodeblokk (```), med linjeskift som i "
              "originalen og kommentarer utenfor blokken, deretter «Normalisert» og «Norsk».\n")
    if ROT in tekst or os.path.expanduser("~") in tekst:
        raise SystemExit("feil: systemprompten inneholder stier")
    return tekst


# ---------------------------------------------------------------- forbered
def forurenset_sti(sti):
    deler = os.path.realpath(sti).lower().split(os.sep)
    return any(n in ("scratchpad", ".claude", "oppdrag") or
               n.startswith(("claude-", "slekt-", "-users-", "-home-")) for n in deler)


def forbered(bilde, utsnitt=None, antall=2, ut=None, forventet=None):
    if not _ok_magick():
        raise SystemExit("feil: ImageMagick (magick) mangler")
    bilde = os.path.abspath(bilde)
    if not os.path.isfile(bilde):
        raise SystemExit(f"feil: finner ikke {bilde}")
    if antall < 1:
        raise SystemExit("feil: --antall må være ≥ 1")
    try:
        termer = _les_termer(forventet) if forventet else []
    except (OSError, UnicodeError):
        raise SystemExit("feil: kan ikke lese --forventet-fil som UTF-8") from None
    if ut and forurenset_sti(ut):
        raise SystemExit("feil: prosjektspor i --ut. Bruk en nøytral midlertidig mappe.")
    if ut:
        ut = os.path.abspath(ut)
        if os.path.exists(ut) and os.listdir(ut):
            raise SystemExit(f"feil: {ut} er ikke tom")
    else:
        ut = os.path.realpath(tempfile.mkdtemp(prefix="blind-"))
    git, cl = _finn_oppover(ut if os.path.exists(ut) else os.path.dirname(ut) or ".")
    if git or cl:
        if not os.path.exists(ut):
            pass
        raise SystemExit(f"feil: {ut} ligger " + (f"inne i git-repoet {git}" if git else f"under en mappe med AGENTS.md/.codex eller CLAUDE.md/.claude ({cl})")
                         + "; bruk en mappe utenfor (standard: midlertidig katalog)")
    fasit = _ny_fasit(ut)
    os.makedirs(fasit, exist_ok=True)

    bredde, høyde = map(int, _magick("identify", "-format", "%w %h", bilde + "[0]").split())
    if utsnitt:
        try:
            x0, y0, x1, y1 = [int(v) for v in utsnitt.split(",")]
        except ValueError:
            raise SystemExit("feil: --utsnitt må være x0,y0,x1,y1 (heltall)")
        if not (0 <= x0 < x1 <= bredde and 0 <= y0 < y1 <= høyde):
            raise SystemExit(f"feil: utsnittet ligger utenfor bildet ({bredde}x{høyde})")
    else:
        x0, y0, x1, y1 = 0, 0, bredde, høyde
    w, h = x1 - x0, y1 - y0

    lag = os.path.join(fasit, "arbeid")      # felles generering, kopieres så til hver leser
    os.makedirs(lag)
    base = [bilde + "[0]", "-auto-orient"]
    if utsnitt:
        tykk = max(3, bredde // 300)
        _magick(*base, "-fill", "none", "-stroke", "red", "-strokewidth", tykk, "-draw",
                f"rectangle {x0},{y0} {x1 - 1},{y1 - 1}", "-strip", "-quality", 92, os.path.join(lag, "bilde.jpg"))
    else:
        _magick(*base, "-strip", "-quality", 92, os.path.join(lag, "bilde.jpg"))
    _magick(*base, "-crop", f"{w}x{h}+{x0}+{y0}", "+repage", "-strip", "-quality", 92, os.path.join(lag, "bilde-utsnitt.jpg"))
    _magick(os.path.join(lag, "bilde-utsnitt.jpg"), "-filter", "Lanczos", "-resize", "200%", "-strip", "-quality", 92,
            os.path.join(lag, "bilde-utsnitt-2x.jpg"))
    _magick(os.path.join(lag, "bilde-utsnitt.jpg"), "-normalize", "-strip", "-quality", 92, os.path.join(lag, "bilde-kontrast.jpg"))

    instr, sp = standardinstruks(), systemprompt()
    lesere = {}
    for n in range(1, antall + 1):
        navn = f"lesning-{n}"
        d = os.path.join(ut, navn)
        os.makedirs(d)
        for f in BILDEFILER:
            shutil.copyfile(os.path.join(lag, f), os.path.join(d, f))
        for r in REFERANSER:
            shutil.copyfile(os.path.join(ROT, "references", r), os.path.join(d, r))
        _skriv(os.path.join(d, "instruks.txt"), instr)
        _skriv(os.path.join(d, "systemprompt.md"), sp)
        lesere[navn] = sorted(os.listdir(d))
    shutil.rmtree(lag)

    _skriv(os.path.join(fasit, "forventet.txt"), "\n".join(termer) + ("\n" if termer else ""))
    manifest = {"verktoy": "blindlesning.py", "kilde": bilde, "sha256": sha256(bilde), "originalstorrelse": [bredde, høyde],
                "utsnitt": [x0, y0, x1, y1] if utsnitt else None,
                "opprettet": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "antall": antall, "ut": ut, "forventede_termer": len(termer), "lesere": lesere,
                "merknad": "Originalen er ikke endret. Lesemappene har pikseldata uten metadata (magick -strip)."}
    _skrivjson(os.path.join(fasit, "manifest.json"), manifest)
    return ut, manifest


# ---------------------------------------------------------------- kontroller
def _lekkasjer(termer, hay_tekst, delstrenger=True):
    """Liste (term, funnet, type) for tekst. type: hel | delstreng."""
    hay = norm(hay_tekst)

    ut = []
    for t in termer:
        n = norm(t)
        if not n:
            continue
        if re.search(rf"(?<![0-9a-z]){re.escape(n)}(?![0-9a-z])", hay) or (len(n.replace(" ", "")) >= 4 and re.search(r"(?<![0-9a-z])" + r" *".join(n.replace(" ", "")) + r"(?![0-9a-z])", hay)):
            ut.append((t, n, "hel"))
            continue
        ord_ = n.split()
        if len(ord_) == 1 and len(n) < 4:
            continue                    # for kort til delstrengkontroll og ikke funnet som helt ord
        if not delstrenger:
            continue
        beste = ""
        for o in ord_:
            if len(o) < 4:
                continue
            for lengde in range(len(o), 3, -1):
                if any(o[i:i + lengde] in hay for i in range(len(o) - lengde + 1)):
                    if lengde > len(beste):
                        beste = next(o[i:i + lengde] for i in range(len(o) - lengde + 1) if o[i:i + lengde] in hay)
                    break
        if beste:
            ut.append((t, beste, "delstreng"))
    return ut


def _identify(sti):
    """Tekstlige metadata fra `magick identify -verbose`: Properties- og Profiles-blokkene (uten date:, jpeg:, signature,
    som er maskingenerert og gir falske treff på tall), pluss Format og Comment. Resten (statistikk, histogram) hoppes over."""
    r = subprocess.run(["magick", "identify", "-verbose", sti], capture_output=True, text=True)
    ut, i_blokk = [], False
    for l in r.stdout.splitlines():
        if re.match(r"^  (Properties|Profiles):", l):
            i_blokk = True
            continue
        if re.match(r"^  \S", l) or not l.startswith(" "):
            i_blokk = False
        if i_blokk and not re.match(r"^\s+(date:|jpeg:|png:|signature|exif:thumbnail|tiff:)", l, re.I):
            ut.append(l.strip())
    return "\n".join(ut)


def kontroll(mappe, isolasjon="auto"):
    mappe = os.path.abspath(mappe)
    m = _manifest(mappe)
    termer = _termer(mappe)
    funn, advarsler, feil = [], [], []
    if forurenset_sti(mappe):
        funn.append({"leser": "alle", "sted": "prosjektsti", "term": "[skjult]",
                     "funnet": "[skjult]", "type": "prosjektspor"})
    if not termer:
        advarsler.append("ingen forventede termer er registrert; lekkasje av navn/steder/datoer kan ikke kontrolleres")
    img_ok = _ok_magick()
    if not img_ok:
        advarsler.append("magick mangler; metadata i bilder er ikke kontrollert")
    for navn in sorted(m["lesere"]):
        d = os.path.join(mappe, navn)
        if not os.path.isdir(d):
            feil.append(f"{navn}: mappen mangler")
            continue
        # (a1) sti til lesemappen (cwd er synlig for leseren)
        for t, f, typ in _lekkasjer(termer, os.path.realpath(d).replace(os.sep, " ")):
            funn.append({"leser": navn, "sted": "sti til lesemappen", "term": t, "funnet": f, "type": typ})
        for rot, dirs, filer in os.walk(d):
            for nm in dirs + filer:
                full = os.path.join(rot, nm)
                rel = os.path.relpath(full, d)
                if os.path.islink(full):
                    feil.append(f"{navn}/{rel}: symlenke (ikke tillatt)")
                for t, f, typ in _lekkasjer(termer, rel):
                    funn.append({"leser": navn, "sted": f"filnavn {rel}", "term": t, "funnet": f, "type": typ})
            for nm in filer:
                full = os.path.join(rot, nm)
                rel = os.path.relpath(full, d)
                if nm.lower().endswith((".jpg", ".jpeg", ".png", ".tif", ".tiff")):
                    if img_ok:
                        tekst = _identify(full)
                        for t, f, typ in _lekkasjer(termer, tekst):
                            funn.append({"leser": navn, "sted": f"metadata i {rel}", "term": t, "funnet": f, "type": typ})
                        if re.search(r"^\s*(exif:|comment:|xmp|iptc|icc:description|label:)", tekst, re.M | re.I):
                            advarsler.append(f"{navn}/{rel}: har EXIF/kommentar/XMP/ICC-egenskaper (forventet strippet)")
                    continue
                try:
                    tekst = _lesfil(full)
                except (UnicodeDecodeError, OSError):
                    advarsler.append(f"{navn}/{rel}: kunne ikke leses som tekst")
                    continue
                if ROT in tekst or os.path.expanduser("~") in tekst:
                    funn.append({"leser": navn, "sted": f"sti i {rel}", "term": "(sti)", "funnet": "sti til skill/hjem", "type": "hel"})
                # Verktøyets egne faste tekster (instruks, systemprompt, referansekopier) sjekkes mot hele termer:
                # delstrenger på 4 tegn gir falske treff i vanlige ord («jeld» i «gjelder»). Andre filer i
                # lesemappen, stier, filnavn og metadata sjekkes også for delstrenger.
                egen = nm in VERKTOYTEKSTER
                for t, f, typ in _lekkasjer(termer, tekst, delstrenger=not egen):
                    funn.append({"leser": navn, "sted": f"tekst i {rel}" + (" (verktøytekst, hele termer)" if egen else ""),
                                 "term": t, "funnet": f, "type": typ})
    # (b) git / CLAUDE.md oppover
    git, cl = _finn_oppover(mappe)
    miljo = []
    if git:
        miljo.append(f"mappen ligger i git-repo ({git})")
    if cl:
        miljo.append(f"CLAUDE.md eller .claude oppover ({cl})")
    # (c) brukerens globale kontekst (lastes uten --bare)
    kfg = _konfigmappe()
    kontekst = []
    cm = os.path.join(kfg, "CLAUDE.md")
    if os.path.isfile(cm):
        tekst = _lesfil(cm)
        tr = _lekkasjer(termer, tekst, delstrenger=False)   # store tekster: bare hele termer
        kontekst.append({"hva": "brukerens CLAUDE.md", "lastes_uten_bare": True, "treff": [t for t, _, _ in tr]})
    mem = []
    for m_ in m["lesere"]:
        slug = re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(os.path.join(mappe, m_)))
        md = os.path.join(kfg, "projects", slug, "memory")
        if os.path.isdir(md):
            tekst = " ".join(_lesfil(os.path.join(md, f))
                             for f in os.listdir(md) if f.endswith(".md"))
            mem.append({"hva": f"auto memory for {m_}", "lastes_uten_bare": True,
                        "treff": [t for t, _, _ in _lekkasjer(termer, tekst, delstrenger=False)]})
    kontekst += mem
    sk = os.path.join(kfg, "skills")
    if os.path.isdir(sk) and os.listdir(sk):
        tekst = ""
        for s in os.listdir(sk):
            p = os.path.join(sk, s, "SKILL.md")
            if os.path.isfile(p):
                tekst += _lesfil(p)[:3000]
        kontekst.append({"hva": f"brukerens skills ({len(os.listdir(sk))})", "lastes_uten_bare": True,
                         "treff": [t for t, _, _ in _lekkasjer(termer, tekst, delstrenger=False)]})
    inn = os.path.join(kfg, "settings.json")
    if os.path.isfile(inn):
        try:
            s = _lesjson(inn)
            if s.get("hooks") or s.get("enabledPlugins"):
                kontekst.append({"hva": "hooks/plugins i brukerinnstillinger (kan injisere tekst; innhold ikke kontrollert)",
                                 "lastes_uten_bare": True, "treff": []})
        except (json.JSONDecodeError, OSError):
            pass
    nokkel = bool(os.environ.get("ANTHROPIC_API_KEY"))
    niva = isolasjon if isolasjon in ("streng", "standard") else ("streng" if nokkel else "standard")
    if niva == "streng" and not nokkel:
        feil.append("isolasjon «streng» krever ANTHROPIC_API_KEY (--bare bruker ikke abonnementsinnlogging)")
    kontekst_treff = [k for k in kontekst if k["treff"]] if niva == "standard" else []
    ukontrollert = [k for k in kontekst] if niva == "standard" else []
    ok = not funn and not miljo and not feil and not kontekst_treff
    blindhet = blindhetsgrad(funn or kontekst_treff, miljo, feil, niva, bool(termer))
    return {"mappe": mappe, "ok": ok, "isolasjon": niva, "api_nokkel": nokkel, "lekkasjer": funn, "miljo": miljo,
            "kontekst": kontekst, "feil": feil, "advarsler": advarsler, "blindhetsgrad": blindhet,
            "blindhetsgrad_tekst": GRADER.get(blindhet, blindhet)}


def skriv_kontroll(k):
    print(f"Kontroll av {k['mappe']}")
    print(f"Isolasjonsnivå: {k['isolasjon']}" + (" (--bare + ANTHROPIC_API_KEY)" if k["isolasjon"] == "streng" else
          "  (laster brukerens CLAUDE.md, auto memory, skills og hooks; API-nøkkel " + ("finnes" if k["api_nokkel"] else "mangler") + ")"))
    for f in k["lekkasjer"]:
        print(f"LEKKASJE [{f['type']}] {f['leser']}: {f['sted']}: forventet «{f['term']}», funnet «{f['funnet']}»")
    for t in k["miljo"]:
        print(f"MILJØ: {t}")
    for t in k["feil"]:
        print(f"FEIL: {t}")
    for c in k["kontekst"]:
        tr = f"; TREFF på forventede termer: {', '.join(c['treff'])}" if c["treff"] else ""
        print(f"ADVARSEL: {c['hva']} lastes uten --bare{tr}")
    for t in k["advarsler"]:
        print(f"ADVARSEL: {t}")
    print(f"Blindhetsgrad (verktøyets vurdering): {k['blindhetsgrad']} – {k['blindhetsgrad_tekst']}")
    print("Resultat: " + ("OK, ingen lekkasje funnet" if k["ok"] else "IKKE OK"))


# ---------------------------------------------------------------- les
def bygg_kommando(claude_bin, niva, modell, maks_usd, maks_runder):
    k = [claude_bin, "-p"]
    if niva == "streng":
        k += ["--bare", "--system-prompt-file", "systemprompt.md"]
    else:
        k += ["--append-system-prompt-file", "systemprompt.md", "--disable-slash-commands", "--strict-mcp-config"]
    k += ["--tools", "Read", "--no-session-persistence", "--max-budget-usd", f"{maks_usd:g}", "--max-turns", str(maks_runder),
          "--output-format", "json", "--model", modell]
    return k


def agentbruk(filer):
    r = subprocess.run([sys.executable, os.path.join(ROT, "scripts", "agentbruk.py"), "--format", "json", *filer],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None, r.stderr.strip()
    return json.loads(r.stdout), ""


def les_codex(mappe, kjor=False):
    """Les i midlertidige mapper uten å tilordne en Claude-spesifikk blindhetsgrad."""
    mappe = os.path.abspath(mappe)
    sjekk = kontroll(mappe, "standard")
    if not sjekk["ok"]:
        skriv_kontroll(sjekk)
        return 1
    for navn in sorted(_manifest(mappe)["lesere"]):
        d = os.path.join(mappe, navn)
        if not re.fullmatch(r"lesning-[1-9][0-9]*", navn) or os.path.islink(d):
            raise SystemExit("Ugyldig lesemappe")
        nr = navn.split("-")[1]
        svar = os.path.join(_fasit(mappe), f"svar-{nr}.json")
        logg = os.path.join(_fasit(mappe), f"kjoring-{nr}.json")
        if os.path.lexists(svar) or os.path.lexists(logg):
            print(navn, "har tidligere resultat. Beholder dette.")
            continue
        cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check",
               "--sandbox", "read-only", "--ignore-user-config", "--json",
               "--output-last-message", "svar.txt"]
        for bilde in BILDEFILER:
            cmd.extend(["--image", bilde])
        cmd.append("-")
        print(navn, shlex.join(cmd))
        if not kjor:
            continue
        with tempfile.TemporaryDirectory(prefix="les-") as cwd:
            if any(_finn_oppover(cwd)) or _lekkasjer(_termer(mappe), os.path.realpath(cwd)):
                raise SystemExit("Midlertidig mappe er ikke nøytral")
            for f in (*BILDEFILER, *REFERANSER, "instruks.txt", "systemprompt.md"):
                kilde = os.path.join(d, f)
                if os.path.islink(kilde):
                    raise SystemExit("Uventet lenke")
                shutil.copyfile(kilde, os.path.join(cwd, f))
            prompt = "\n".join(_lesfil(os.path.join(cwd, f)) for f in ("systemprompt.md", "instruks.txt"))
            env = {k: v for k, v in os.environ.items() if k not in
                   ("PWD", "OLDPWD", "INIT_CWD", "CLAUDE_PROJECT_DIR", "CODEX_THREAD_ID")}
            try:
                p = subprocess.run(cmd, input=prompt, text=True, cwd=cwd, env=env,
                                   capture_output=True, timeout=1800)
                if p.returncode:
                    print("Codex feilet. Kontroller CLI-versjon og innlogging.", file=sys.stderr)
                    return 1
                tekst = _lesfil(os.path.join(cwd, "svar.txt"))
                if not tekst.strip():
                    return 1
                bruk = []
                for linje in p.stdout.splitlines():
                    event = json.loads(linje)
                    if event.get("type") == "turn.completed":
                        bruk.append(event.get("usage"))
            except (OSError, ValueError, subprocess.TimeoutExpired) as e:
                print("Codex stoppet", type(e).__name__, file=sys.stderr)
                return 1
        _skrivjson(logg, {"leser": navn, "motor": "codex", "bruk": bruk,
                          "isolasjon": "ikke vurdert", "returkode": 0})
        _skrivjson(svar, {"result": tekst})
    if not kjor:
        print("Tørrkjøring. --kjor sender bilder til Codex og kan bruke kvote.")
    return 0


def les(mappe, modell=PALEOGRAF_MODELL, maks_usd=1.0, maks_runder=8, isolasjon="auto", claude_bin="claude", kjor=False):
    mappe = os.path.abspath(mappe)
    k = kontroll(mappe, isolasjon)
    m = _manifest(mappe)
    kommando = bygg_kommando(claude_bin, k["isolasjon"], modell, maks_usd, maks_runder)
    n = len(m["lesere"])
    print(f"Isolasjon: {k['isolasjon']}; modell: {modell}; {n} lesninger; maks {maks_usd:g} USD og {maks_runder} runder per lesning")
    print(f"Øvre kostnadsgrense: {n * maks_usd:g} USD. "
          "Prompten sendes på stdin fra instruks.txt.")
    if k["isolasjon"] == "streng":
        print("Merk: --bare bruker ANTHROPIC_API_KEY (API-fakturering), ikke abonnementsinnlogging.")
    for navn in sorted(m["lesere"], key=lambda s: int(s.split("-")[1])):
        print(f"\n[{navn}] cd {shlex.quote(os.path.join(mappe, navn))} && {shlex.join(kommando)} < instruks.txt")
    if not k["ok"]:
        print()
        skriv_kontroll(k)
        print("\nNekter å kjøre: kontrollen er ikke bestått." if kjor else "\n(Tørrkjøring) Kontrollen er ikke bestått; --kjor ville bli nektet.")
        return 1
    if k["isolasjon"] == "streng" and not k["api_nokkel"]:
        print("feil: streng isolasjon krever ANTHROPIC_API_KEY", file=sys.stderr)
        return 1
    if not kjor:
        print("\n(Tørrkjøring: ingen modellkall. Bruk --kjor for å kjøre.)")
        return 0
    svar = []
    for navn in sorted(m["lesere"], key=lambda s: int(s.split("-")[1])):
        d = os.path.join(mappe, navn)
        nr = navn.split("-")[1]
        start = datetime.datetime.now(datetime.timezone.utc)
        if not re.fullmatch(r"lesning-[1-9][0-9]*", navn) or os.path.islink(d):
            raise SystemExit("feil: ugyldig lesemappe")
        # Ny arbeidsmappe per leser. Verken fasit, øktsti eller andre svar følger med.
        with tempfile.TemporaryDirectory(prefix="les-", dir="/tmp" if os.name == "posix" else None) as rot:
            if any(_finn_oppover(rot)) or _lekkasjer(_termer(mappe), os.path.realpath(rot)):
                raise SystemExit("feil: midlertidig lesesti er ikke nøytral")
            cwd = os.path.join(rot, navn)
            os.mkdir(cwd)
            for f in (*BILDEFILER, *REFERANSER, "instruks.txt", "systemprompt.md"):
                shutil.copyfile(os.path.join(d, f), os.path.join(cwd, f))
            env = os.environ.copy()
            for felt in ("OLDPWD", "CLAUDE_PROJECT_DIR", "INIT_CWD"):
                env.pop(felt, None)
            env["PWD"] = cwd
            p = subprocess.run(kommando, cwd=cwd, env=env, input=_lesfil(os.path.join(cwd, "instruks.txt")),
                               capture_output=True, text=True, timeout=1800)
        sti = os.path.join(_fasit(mappe), f"svar-{nr}.json")
        _skriv(sti, p.stdout)
        _skriv(os.path.join(_fasit(mappe), f"stderr-{nr}.txt"), p.stderr)
        _skrivjson(os.path.join(_fasit(mappe), f"kjoring-{nr}.json"),
                   {"leser": navn, "kommando": kommando, "isolasjon": k["isolasjon"], "modell": modell, "start": start.isoformat(),
                    "returkode": p.returncode, "blindhetsgrad_ved_start": k["blindhetsgrad"]})
        print(f"{navn}: returkode {p.returncode}, svar lagret i {sti}")
        if p.returncode != 0:
            print(f"stopper: {navn} feilet ({p.stderr.strip()[:200]})", file=sys.stderr)
            return 1
        svar.append(sti)
    bruk, feil = agentbruk(svar)
    if bruk is None:
        print(f"advarsel: agentbruk.py feilet: {feil}", file=sys.stderr)
    else:
        _skrivjson(os.path.join(_fasit(mappe), "bruk.json"), bruk)
        rap = [f["rapportert_usd"] for f in bruk["filer"]]
        rapportert = f"{sum(rap):.3f} USD" if all(r is not None for r in rap) else "ukjent"
        print(f"Kostnad rapportert av Claude Code er {rapportert}. {_listepristekst(_listepris(bruk))}")
    return 0


def _listepris(bruk):
    return bruk["sum"]["kjent_delsum_usd"] if bruk["sum"]["fullstendig"] else None


def _listepristekst(estimat):
    if estimat is None:
        return "Listeprisestimatet er ukjent fordi pris- eller bruksdata mangler."
    return f"Anslått listepris er {estimat['lav']:.3f}–{estimat['høy']:.3f} USD."


# ---------------------------------------------------------------- sammenlign
def _svar(mappe, nr):
    sti = os.path.join(_fasit(mappe), f"svar-{nr}.json")
    if not os.path.exists(sti):
        return None
    try:
        d = _lesjson(sti)
    except json.JSONDecodeError:
        return {"feil": "svaret er ikke gyldig JSON", "tekst": ""}
    if not isinstance(d, dict):
        return {"feil": "uventet svarformat", "tekst": ""}
    return {"tekst": d.get("result") or "", "feil": "claude rapporterte feil" if d.get("is_error") else None}


def diplomatisk(tekst):
    linjer = tekst.splitlines()
    start = next((i for i, l in enumerate(linjer) if re.search(r"diplomatisk", l, re.I) and len(l) < 80), None)
    if start is None:
        return linjer
    slutt = next((i for i in range(start + 1, len(linjer))
                  if re.search(r"normalis|oversett|norsk$", linjer[i], re.I) and len(linjer[i]) < 80), len(linjer))
    seksjon = linjer[start + 1:slutt]
    # Foretrekk transkripsjonen i kodeblokk (```) eller `backticks`: kommentarer og bokstavsammenligninger
    # som leseren skriver i samme seksjon, skal ikke inngå i ordnivå-sammenligningen.
    blokk, inne = [], False
    for l in seksjon:
        if l.strip().startswith("```"):
            inne = not inne
            continue
        if inne and l.strip():
            blokk.append(l)
    if blokk:
        return blokk
    # Inline-kode: bare spennene i første avsnitt som har kode (senere kommentarer kan sitere ord i backticks).
    kode, avsnitt_har_kode = [], False
    for l in seksjon:
        if not l.strip():
            if avsnitt_har_kode:
                break
            continue
        # Et navn eller et kort stedsnavn kan stå alene på en transkribert linje.
        hel = re.fullmatch(r"`([^`]+)`", l.strip())
        spenn = ([hel.group(1)] if hel else
                 [ordlyd for ordlyd in re.findall(r"`([^`]+)`", l) if len(ordlyd.split()) >= 3])
        if spenn:
            kode += spenn
            avsnitt_har_kode = True
        elif avsnitt_har_kode:
            break
    if kode:
        return [d for k in kode for d in k.split(" | ")]
    return [l for l in seksjon if l.strip() and not re.fullmatch(r"[-=_*\s]+", l)]


def tokens(linjer):
    ut = []
    for l in linjer:
        for t in l.split():
            t = t.strip("*_`>#|")
            if t:
                ut.append(t)
    return ut


def kategorier(t):
    k = []
    if re.search(r"\d", t):
        k.append("dato/tall")
    if re.search(r"\w[.:]", t):
        k.append("forkortelse")
    if t[:1].isalpha() and t[:1].isupper():
        k.append("navn")
    return k


def er_usikker(t):
    return "[?]" in t or "[…]" in t or "[...]" in t or ("/" in t and len(t) > 1)


def blindhet_erklaring(tekst):
    mm = re.search(r"blind:\s*\**\s*(ja|nei)", tekst, re.I)
    return mm.group(1).lower() if mm else "ikke oppgitt"


def _rapportgrad(meta, egen, kontroll):
    """En etterkontroll kan avdekke lekkasje, aldri bevise bedre isolasjon."""
    start = meta.get("blindhetsgrad_ved_start")
    if egen == "nei" or kontroll["lekkasjer"] or start == "B0":
        return "B0"
    if start not in ("B1", "B2", "B3"):
        return "ikke vurdert"
    if meta.get("isolasjon") == "standard" and any(k["treff"] for k in kontroll["kontekst"]):
        return "B0"
    if kontroll["miljo"]:
        return "B1"
    if start == "B3" and meta.get("isolasjon") != "streng":
        return "ikke vurdert"
    return start


def sammenlign_data(mappe):
    mappe = os.path.abspath(mappe)
    m = _manifest(mappe)
    k = kontroll(mappe)
    lesere = []
    for navn in sorted(m["lesere"], key=lambda s: int(s.split("-")[1])):
        nr = navn.split("-")[1]
        s = _svar(mappe, nr)
        kj = os.path.join(_fasit(mappe), f"kjoring-{nr}.json")
        meta = _lesjson(kj) if os.path.exists(kj) else {}
        if s is None:
            lesere.append({"leser": navn, "svar": False})
            continue
        dip = diplomatisk(s["tekst"])
        tk = tokens(dip)
        egen = blindhet_erklaring(s["tekst"])
        lesere.append({"leser": navn, "svar": True, "feil": s["feil"], "original": s["tekst"], "diplomatisk_linjer": dip,
                       "tokens": tk, "usikre_ord": [t for t in tk if er_usikker(t)],
                       "egen_blindhet": egen, "isolasjon_brukt": meta.get("isolasjon"),
                       "blindhetsgrad_ved_start": meta.get("blindhetsgrad_ved_start"),
                       "blindhetsgrad_verktoy": _rapportgrad(meta, egen, k),
                       "modell": meta.get("modell"), "motor": meta.get("motor"), "bruk": meta.get("bruk")})
    par = []
    med = [l for l in lesere if l.get("svar") and l.get("tokens")]
    for i in range(len(med)):
        for j in range(i + 1, len(med)):
            a, b = med[i]["tokens"], med[j]["tokens"]
            sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
            like = sum(bl.size for bl in sm.get_matching_blocks())
            avvik = []
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == "equal":
                    continue
                x, y = a[i1:i2], b[j1:j2]
                kat = sorted({c for t in x + y for c in kategorier(t)})
                avvik.append({"type": {"replace": "ulik lesning", "delete": "bare " + med[i]["leser"], "insert": "bare " + med[j]["leser"]}[tag],
                              med[i]["leser"]: " ".join(x), med[j]["leser"]: " ".join(y), "kategorier": kat,
                              "etter": " ".join(a[max(0, i1 - 2):i1])})
            par.append({"a": med[i]["leser"], "b": med[j]["leser"], "like_ord": like, "ord_a": len(a), "ord_b": len(b),
                        "avvik": avvik, "linjer_a": len(med[i]["diplomatisk_linjer"]), "linjer_b": len(med[j]["diplomatisk_linjer"])})
    bruk, feil = (None, "")
    svarfiler = [os.path.join(_fasit(mappe), f"svar-{l['leser'].split('-')[1]}.json") for l in lesere
                 if l.get("svar") and l.get("motor") != "codex"]
    if svarfiler:
        bruk, feil = agentbruk(svarfiler)
    kost = {}
    if bruk:
        for f in bruk["filer"]:
            nr = re.search(r"svar-(\d+)", f["fil"])
            if nr:
                kost[f"lesning-{nr.group(1)}"] = {"rapportert_usd": f["rapportert_usd"], "tokens": f["tokens"], "modeller": f.get("modeller")}
    grader = [l["blindhetsgrad_verktoy"] for l in lesere if l.get("svar")]
    grad = min(grader) if grader and "ikke vurdert" not in grader else "ikke vurdert"
    return {"mappe": mappe, "manifest": {k_: m[k_] for k_ in ("kilde", "sha256", "utsnitt", "opprettet", "antall")},
            "kontroll": {k_: k[k_] for k_ in ("ok", "isolasjon", "lekkasjer", "miljo", "advarsler")} |
                        {"blindhetsgrad": grad},
            "lesere": lesere, "par": par, "kostnad_per_lesning": kost,
            "kostnad_sum_usd": ({"rapportert": (sum(c["rapportert_usd"] for c in kost.values()) if kost and all(c["rapportert_usd"] is not None for c in kost.values()) else None),
                                 "listepris_estimat": _listepris(bruk)} if bruk else None), "kostnadsfeil": feil or None}


def markdown(d):
    L = []
    n = sum(1 for l in d["lesere"] if l.get("svar"))
    L.append("# Blindlesning: sammenligning\n")
    L.append(f"{n} lesninger av samme innførsel er **én historisk kilde**, ikke {n} uavhengige kilder. Uenighet presenteres som "
             "uenighet; ingen lesning er fasit, og det velges ikke etter flertall.\n")
    mf = d["manifest"]
    L.append(f"- Original: `{mf['kilde']}`\n- SHA-256: `{mf['sha256']}`\n- Utsnitt (x0,y0,x1,y1): {mf['utsnitt'] or 'hele bildet'}\n- Forberedt: {mf['opprettet']}")
    kk = d["kontroll"]
    L.append(f"- Laveste dokumenterte grad blant svarene: **{kk['blindhetsgrad']}**")
    if kk["lekkasjer"] or kk["miljo"]:
        L.append("\n## Oppdagede lekkasjer\n")
        for f in kk["lekkasjer"]:
            L.append(f"- [{f['type']}] {f['leser']}: {f['sted']} (forventet «{f['term']}», funnet «{f['funnet']}»)")
        for t in kk["miljo"]:
            L.append(f"- {t}")
    else:
        L.append("- Ingen treff i lesemappene. Se hver lesning for vurdering av kontekst og blindhet.")
    for a in kk["advarsler"]:
        L.append(f"- Advarsel: {a}")
    L.append("\n## Lesninger (original transkripsjon, uendret)\n")
    for l in d["lesere"]:
        L.append(f"### {l['leser']}\n")
        if not l.get("svar"):
            L.append("_Ingen svar lagret._\n")
            continue
        L.append(f"- Leserens egen blindhetserklæring: **blind: {l['egen_blindhet']}**; verktøyets blindhetsgrad: **{l['blindhetsgrad_verktoy']}**"
                 f"; isolasjon brukt: {l['isolasjon_brukt'] or 'ukjent'}; modell: {l['modell'] or 'ukjent'}")
        if l["feil"]:
            L.append(f"- Feil: {l['feil']}")
        if l.get("motor") == "codex":
            L.append("- Codex rapporterte følgende bruk " + json.dumps(l.get("bruk")))
        c = d["kostnad_per_lesning"].get(l["leser"])
        if c:
            L.append(f"- Kostnad: {c['rapportert_usd'] if c['rapportert_usd'] is not None else 'ukjent'} USD (agentbruk.py)")
        L.append(f"- Usikre ord ([?], […], «/»): {', '.join(l['usikre_ord']) or 'ingen'}")
        L.append("\n````text\n" + l["original"].rstrip() + "\n````\n")
    L.append("## Ordnivå-sammenligning (diplomatisk del)\n")
    if not d["par"]:
        L.append("_Færre enn to lesninger med diplomatisk tekst._\n")
    for p in d["par"]:
        L.append(f"### {p['a']} mot {p['b']}\n")
        L.append(f"- Like ord i samme rekkefølge: {p['like_ord']} (av {p['ord_a']} og {p['ord_b']}); linjer: {p['linjer_a']} og {p['linjer_b']}"
                 + ("  **(ulikt antall linjer)**" if p["linjer_a"] != p["linjer_b"] else ""))
        if not p["avvik"]:
            L.append("- Ingen avvik på ordnivå.")
        for a in p["avvik"]:
            x = a[p["a"]] or "–"
            y = a[p["b"]] or "–"
            kat = f" [{', '.join(a['kategorier'])}]" if a["kategorier"] else ""
            L.append(f"- {a['type']}{kat} etter «{a['etter'] or '(start)'}»: {p['a']}: «{x}» / {p['b']}: «{y}»")
        L.append("")
    L.append("## Kostnad\n")
    if d["kostnad_sum_usd"]:
        s = d["kostnad_sum_usd"]
        rap = "ukjent" if s["rapportert"] is None else f"{s['rapportert']:.3f} USD"
        L.append(f"Samlet kostnad rapportert av Claude Code er {rap}. {_listepristekst(s['listepris_estimat'])}")
    else:
        L.append(f"Ingen kostnad tilgjengelig{(' (' + d['kostnadsfeil'] + ')') if d['kostnadsfeil'] else ''}.")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- CLI
def main(argv=None):
    a = argparse.ArgumentParser(description="Isolerte blindlesninger (se docstring).")
    s = a.add_subparsers(dest="kmd", required=True)
    f = s.add_parser("forbered")
    f.add_argument("--bilde", required=True)
    f.add_argument("--utsnitt")
    f.add_argument("--antall", type=int, default=2, help="antall lesere (standard %(default)s)")
    f.add_argument("--ut")
    f.add_argument("--forventet-fil")
    k = s.add_parser("kontroller")
    k.add_argument("mappe")
    k.add_argument("--isolasjon", choices=["auto", "streng", "standard"], default="auto")
    k.add_argument("--format", choices=["tekst", "json"], default="tekst")
    cx = s.add_parser("codex")
    cx.add_argument("mappe")
    cx.add_argument("--kjor", action="store_true")
    r = s.add_parser("les")
    r.add_argument("mappe")
    r.add_argument("--modell", default=PALEOGRAF_MODELL, help="Claude-modell (standard %(default)s)")
    r.add_argument("--maks-usd", type=float, default=1.0)
    r.add_argument("--maks-runder", type=int, default=8)
    r.add_argument("--isolasjon", choices=["auto", "streng", "standard"], default="auto")
    r.add_argument("--claude-bin", default="claude")
    r.add_argument("--kjor", action="store_true")
    c = s.add_parser("sammenlign")
    c.add_argument("mappe")
    c.add_argument("--format", choices=["markdown", "json"], default="markdown")
    x = a.parse_args(argv)
    if x.kmd == "forbered":
        ut, m = forbered(x.bilde, x.utsnitt, x.antall, x.ut, x.forventet_fil)
        print(f"Forberedt {m['antall']} lesemapper i {ut}\nSHA-256 (original): {m['sha256']}\nManifest: {os.path.join(_fasit(ut), 'manifest.json')}")
        for n, filer in m["lesere"].items():
            print(f"  {n}/: {', '.join(filer)}")
        print(f"Forventede termer lagret i fasit: {m['forventede_termer']} (brukes bare til lekkasjekontroll)")
        return 0
    if x.kmd == "kontroller":
        res = kontroll(x.mappe, x.isolasjon)
        if x.format == "json":
            json.dump(res, sys.stdout, ensure_ascii=False, indent=1); print()
        else:
            skriv_kontroll(res)
        return 0 if res["ok"] else 1
    if x.kmd == "codex":
        return les_codex(x.mappe, x.kjor)
    if x.kmd == "les":
        return les(x.mappe, x.modell, x.maks_usd, x.maks_runder, x.isolasjon, x.claude_bin, x.kjor)
    d = sammenlign_data(x.mappe)
    if x.format == "json":
        json.dump(d, sys.stdout, ensure_ascii=False, indent=1); print()
    else:
        sys.stdout.write(markdown(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
