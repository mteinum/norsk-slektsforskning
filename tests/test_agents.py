"""Tester for spesialistagentene (agents/*.md), installasjonsverktøyet og kildecachen."""
import os, re, sys, json, shutil, tempfile, subprocess, unittest, importlib.util

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AG = os.path.join(ROT, "agents")
INST = os.path.join(ROT, "scripts", "installer-agenter.py")

FORVENTET = {"norwegian-archivist", "swedish-archivist", "finnish-archivist", "war-historian", "newspaper-researcher",
             "paleographer", "family-reconstructor", "genealogist", "historical-geographer", "photo-historian",
             "evidence-reviewer", "book-editor", "data-auditor"}
MODELLER = {"sonnet", "opus", "haiku", "fable", "inherit"}
VERKTØY = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "NotebookEdit", "WebFetch", "WebSearch",
           "TodoWrite", "Skill", "ToolSearch", "Monitor", "TaskStop", "SendMessage", "LSP"}
FELT = {"name", "description", "tools", "disallowedTools", "model", "permissionMode", "maxTurns",
        "skills", "mcpServers", "hooks", "memory", "background", "isolation", "color", "effort",
        "initialPrompt", "omitClaudeMd", "autoCompactWindow", "experimental"}
FARGER = {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"}


def frontmatter(tekst):
    """Minimal YAML-frontmatter for flate felt (nøkkel: verdi). Feiler ved ugyldig syntaks."""
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", tekst, re.S)
    if not m:
        raise ValueError("mangler frontmatter")
    felt = {}
    for linje in m.group(1).splitlines():
        if not linje.strip():
            continue
        k, sep, v = linje.partition(": ")
        if not sep or not re.fullmatch(r"[A-Za-z]+", k):
            raise ValueError(f"ugyldig linje: {linje!r}")
        v = v.strip()
        if v.startswith('"'):
            if not v.endswith('"') or len(v) < 2:
                raise ValueError(f"uavsluttet streng: {k}")
            v = v[1:-1].replace('\\"', '"')
        elif ": " in v or v.startswith(("'", "[", "{", "&", "*", "!", "|", ">")):
            raise ValueError(f"verdien til {k} må stå i anførselstegn")
        felt[k] = v
    return felt, m.group(2)


def agenter():
    return {f[:-3]: open(os.path.join(AG, f), encoding="utf-8").read() for f in sorted(os.listdir(AG)) if f.endswith(".md")}


class Definisjoner(unittest.TestCase):
    def test_alle_forventede_finnes_og_navn_unike(self):
        a = agenter()
        self.assertEqual(set(a), FORVENTET)
        navn = [frontmatter(t)[0]["name"] for t in a.values()]
        self.assertEqual(len(navn), len(set(navn)))
        for fil, t in a.items():
            self.assertEqual(frontmatter(t)[0]["name"], fil, "filnavn og name skal være like")

    def test_frontmatter_gyldig(self):
        for navn, t in agenter().items():
            felt, body = frontmatter(t)
            self.assertLessEqual(set(felt), FELT, navn)
            if navn == "paleographer":
                self.assertEqual(felt["model"], "claude-opus-5-6")
            else:
                self.assertIn(felt["model"], MODELLER, navn)
            if "color" in felt:
                self.assertIn(felt["color"], FARGER, navn)
            self.assertRegex(felt["name"], r"^[a-z][a-z-]+$")
            self.assertGreater(len(body), 500, navn)

    def test_verktoy_gyldige_og_nodvendige(self):
        for navn, t in agenter().items():
            tools = {x.strip() for x in frontmatter(t)[0]["tools"].split(",")}
            self.assertLessEqual(tools, VERKTØY, navn)
            self.assertIn("Read", tools, navn)
            self.assertNotIn("Agent", tools, f"{navn} skal ikke starte nye agenter")

    def test_mcp_er_sperret(self):
        for navn, t in agenter().items():
            self.assertEqual(frontmatter(t)[0].get("disallowedTools"), "mcp__*", navn)

    def test_evidence_reviewer_kan_ikke_skrive(self):
        tools = {x.strip() for x in frontmatter(agenter()["evidence-reviewer"])[0]["tools"].split(",")}
        self.assertFalse(tools & {"Write", "Edit", "NotebookEdit", "Bash"})

    def test_paleograf_har_bare_read(self):
        tools = {x.strip() for x in frontmatter(agenter()["paleographer"])[0]["tools"].split(",")}
        self.assertEqual(tools, {"Read"})

    def test_budsjett_og_hypotesestatus(self):
        for navn, t in agenter().items():
            self.assertIn("## Budsjett", t, navn)
        rev = agenter()["evidence-reviewer"]
        for ord_ in ("utilstrekkelig dokumentert", "svekket", "avkreftet", "argumentene **for**"):
            self.assertIn(ord_, rev)

    def test_bare_hovedagenten_styrer_nettleseren(self):
        for navn, t in agenter().items():
            self.assertNotIn("chrome-js.sh", t, navn)
            self.assertNotIn("felles nettleserøkt", t, navn)

    def test_book_editor_uten_motstrid(self):
        t = agenter()["book-editor"]
        self.assertNotIn("Endre aldri autoritative prosjektfiler (persondata, ID-register, bevisvurderinger, historietekst", t)

    def test_beskrivelser_konsistente(self):
        for navn, t in agenter().items():
            d = frontmatter(t)[0]["description"]
            self.assertGreater(len(d), 120, navn)
            self.assertLess(len(d), 600, navn)
            self.assertIn("Bruk", d, f"{navn}: beskrivelsen skal si når agenten brukes")

    def test_obligatoriske_seksjoner(self):
        for navn, t in agenter().items():
            for s in ("## Bruk meg til", "## Ikke bruk meg til", "## Arbeidsmetode", "## Referanser for oppdraget",
                      "## Felles regler", "## Ferdig når", "research-protocol.md"):
                self.assertIn(s, t, f"{navn}: mangler {s}")

    def test_refererte_filer_finnes(self):
        for navn, t in agenter().items():
            for rel in re.findall(r"\{\{SKILL_DIR\}\}/([\w./-]+)", t):
                self.assertTrue(os.path.exists(os.path.join(ROT, rel)), f"{navn}: {rel} finnes ikke")

    def test_ingen_hemmeligheter_eller_sesjonsdata(self):
        mønstre = [r"sk-ant-", r"(?i)bearer\s+[a-z0-9]", r"(?i)cookie", r"/private/tmp/", r"@gmail\.com",
                   r"(?i)passord\s*[:=]", r"(?i)api[_-]?key", r"TAB=\d+", r"/Users/"]
        for navn, t in agenter().items():
            for m in mønstre:
                self.assertIsNone(re.search(m, t), f"{navn}: {m}")


class Installasjon(unittest.TestCase):
    def setUp(self):
        self.p = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.p, ignore_errors=True)

    def kjør(self, *a):
        return subprocess.run([sys.executable, INST, *a, "--prosjekt", self.p, "--skill-dir", "/skill"],
                              capture_output=True, text=True)

    def test_plan_endrer_ingenting(self):
        r = self.kjør("plan")
        self.assertEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(os.path.join(self.p, ".claude")))

    def test_install_og_idempotens(self):
        self.assertEqual(self.kjør("install").returncode, 0)
        mappe = os.path.join(self.p, ".claude", "agents")
        self.assertEqual({f[:-3] for f in os.listdir(mappe) if f.endswith(".md")}, FORVENTET)
        t = open(os.path.join(mappe, "genealogist.md")).read()
        self.assertIn("/skill/references/research-protocol.md", t)
        self.assertNotIn("{{SKILL_DIR}}", t)
        før = {f: open(os.path.join(mappe, f)).read() for f in os.listdir(mappe)}
        r = self.kjør("install")
        self.assertEqual(r.returncode, 0)
        self.assertTrue(all("uendret" in l for l in r.stdout.strip().splitlines()))
        self.assertEqual(før, {f: open(os.path.join(mappe, f)).read() for f in os.listdir(mappe)})

    def test_finsk_arkivar_installeres_med_kildeguide(self):
        self.assertEqual(self.kjør("install").returncode, 0)
        sti = os.path.join(self.p, ".claude", "agents", "finnish-archivist.md")
        with open(sti, encoding="utf-8") as f:
            felt, tekst = frontmatter(f.read())
        self.assertEqual(felt["model"], "sonnet")
        self.assertIn("/skill/references/finnish-archives.md", tekst)
        self.assertIn("/skill/references/research-protocol.md", tekst)
        self.assertNotIn("{{SKILL_DIR}}", tekst)

    def test_lokal_endring_bevares(self):
        self.kjør("install")
        sti = os.path.join(self.p, ".claude", "agents", "book-editor.md")
        open(sti, "a").write("\nLokal tilpasning.\n")
        # simuler ny kildeversjon ved å endre skill-dir (gir annen tekst)
        r = subprocess.run([sys.executable, INST, "install", "--prosjekt", self.p, "--skill-dir", "/annen"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("Lokal tilpasning.", open(sti).read())
        self.assertTrue(os.path.exists(sti + ".ny"))
        self.assertIn("konflikt: lokalt endret", r.stdout)
        # uendrede filer ble oppdatert
        self.assertIn("/annen/references", open(os.path.join(self.p, ".claude", "agents", "genealogist.md")).read())

    def test_fremmed_fil_roeres_ikke(self):
        mappe = os.path.join(self.p, ".claude", "agents"); os.makedirs(mappe)
        open(os.path.join(mappe, "paleographer.md"), "w").write("---\nname: paleographer\ndescription: egen\n---\nEgen.\n")
        r = self.kjør("install")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(open(os.path.join(mappe, "paleographer.md")).read().splitlines()[-1], "Egen.")

    def test_godta_etter_manuell_fletting(self):
        self.kjør("install")
        sti = os.path.join(self.p, ".claude", "agents", "book-editor.md")
        open(sti, "a").write("\nLokal.\n")
        annen = lambda *a: subprocess.run([sys.executable, INST, *a, "--prosjekt", self.p, "--skill-dir", "/annen"], capture_output=True, text=True)
        self.assertEqual(annen("install").returncode, 1)            # konflikt, .ny laget
        open(sti, "w").write(open(sti + ".ny").read() + "\nLokal.\n")   # manuell fletting
        self.assertEqual(annen("godta", "book-editor").returncode, 0)
        self.assertFalse(os.path.exists(sti + ".ny"))
        r = annen("install")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("lokal tilpasning beholdt", r.stdout)
        self.assertIn("Lokal.", open(sti).read())

    def test_kontroller_finner_manglende_stier(self):
        self.kjør("install")
        r = subprocess.run([sys.executable, INST, "kontroller", "--prosjekt", self.p], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("finnes ikke på denne maskinen", r.stdout)
        p2 = tempfile.mkdtemp()
        subprocess.run([sys.executable, INST, "install", "--prosjekt", p2, "--skill-dir", ROT], capture_output=True)
        r = subprocess.run([sys.executable, INST, "kontroller", "--prosjekt", p2], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        shutil.rmtree(p2)

    def test_force_lager_backup(self):
        self.kjør("install")
        sti = os.path.join(self.p, ".claude", "agents", "book-editor.md")
        open(sti, "a").write("x")
        subprocess.run([sys.executable, INST, "install", "--prosjekt", self.p, "--skill-dir", "/annen", "--force"], capture_output=True)
        self.assertTrue(os.path.exists(sti + ".bak"))
        self.assertTrue(open(sti + ".bak").read().endswith("x"))


class Kildecache(unittest.TestCase):
    def test_legg_finn_kontroller(self):
        spec = importlib.util.spec_from_file_location("kc", os.path.join(ROT, "scripts", "kildecache.py"))
        kc = importlib.util.module_from_spec(spec); spec.loader.exec_module(kc)
        d = tempfile.mkdtemp(); f = os.path.join(d, "a.jpg"); open(f, "wb").write(b"bilde")
        c = os.path.join(d, "cache")
        self.assertIsNone(kc.finn(c, "9999/1"))
        kc.legg(c, f, "9999/1", arkiv="Eksempelarkiv", referanse="Kirkebok Eksempelbygd")
        self.assertTrue(kc.finn(c, "9999/1"))
        self.assertEqual(kc.kontroller(c), [])
        open(f, "wb").write(b"annet")
        with self.assertRaises(ValueError):
            kc.legg(c, f, "9999/1")


if __name__ == "__main__":
    unittest.main()
