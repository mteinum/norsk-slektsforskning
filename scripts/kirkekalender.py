#!/usr/bin/env python3
"""Kirkekalender: oversetter kirkelige betegnelser i norske og dansk-norske kirkebøker til datoer.

Deterministisk, bare standardbiblioteket. Reglene og kildene er dokumentert i
references/kirkekalender.md. Hver regel har en ID og kilde-ID-er (se KILDER).

Bruk:
  kirkekalender.py ÅR "BETEGNELSE"            f.eks. 1791 "3. Sønd: efter Paaske"
  kirkekalender.py --aar ÅR --hele-aaret
  kirkekalender.py --dato ÅÅÅÅ-MM-DD           hvilke kirkelige betegnelser gjelder datoen
  Valg: --json, --kirkeaar (årstallet er kirkeåret, som begynner 1. søndag i advent året før),
        --aarstype ukjent (vis begge tolkninger), --regelsett NO_DK

Utdata skiller mellom tre slags grunnlag:
  «utledet fra kirkelig betegnelse»  datoen er beregnet; den står ikke ordrett i kilden
  «usikker historisk tolkning»       regelen for året er uavklart, eller betegnelsen krever kontekst
  «eksplisitt dato i kilden»         (bare --dato) datoen er oppgitt; betegnelsene er beregnet

Datoer før 1. mars 1700 oppgis i juliansk kalender, slik kirkebøkene førte dem.
Ukjent betegnelse gir feil (kode 1); tvetydig betegnelse gir alternativer og kode 2;
en betegnelse som ikke finnes det året (f.eks. 27. s. e. trinitatis) gir kode 3.

Regelsett er adskilt per land/periode: NO_DK (Danmark-Norge og Norge). SE er reservert, men
ikke implementert (svensk kalender 1700–1712 og 1753, svensk påske 1740–1844 avviker).
"""
import argparse
import json
import re
import sys
import unicodedata

KONTROLLDATO = "2026-12-18"

GRUNNLAG_UTLEDET = "utledet fra kirkelig betegnelse"
GRUNNLAG_USIKKER = "usikker historisk tolkning"
GRUNNLAG_EKSPLISITT = "eksplisitt dato i kilden"
MERKNAD = ("Datoen er UTLEDET fra en kirkelig betegnelse og står ikke ordrett i kilden. "
           "Oppgi betegnelsen slik den står, og den beregnede datoen som tolkning.")

UKEDAGER = ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"]
MAANEDER = ["januar", "februar", "mars", "april", "mai", "juni", "juli", "august",
            "september", "oktober", "november", "desember"]

# ---------------------------------------------------------------------------------------------
# Kilder (detaljer og hva de belegger: references/kirkekalender.md)
# ---------------------------------------------------------------------------------------------
KILDER = {
    "KU-SOLTOFT": ("Søltoft, «Teknisk rapport om dato- og tidsberegninger», Datalogisk Institutt, Københavns Universitet, "
                   "teknisk rapport 05/02 (2005), s. 12–13 og 53",
                   "https://di.ku.dk/forskning/Publikationer/tekniske_rapporter/tekniske-rapporter-2005/05-02.pdf"),
    "LEX-GREG": ("Taisbak, «den gregorianske kalender», Lex – Danmarks Nationalleksikon",
                 "https://lex.dk/den_gregorianske_kalender"),
    "VANGENT-ANOM": ("van Gent, «Anomalous Easter dates in the 18th/19th Century», Universiteit Utrecht",
                     "https://webspace.science.uu.nl/~gent0113/easter/easter_text3b.htm"),
    "VANGENT-FEST": ("van Gent, «Christian Feast Days Dependent on Easter Sunday», Universiteit Utrecht",
                     "https://webspace.science.uu.nl/~gent0113/easter/easter_text2b.htm"),
    "WP-EASTER": ("«Date of Easter», Wikipedia (viser til Ginzel 1914, bd. 3, s. 274–275)",
                  "https://en.wikipedia.org/wiki/Date_of_Easter"),
    "ING-PAASKE": ("Fabricius, «Derfor falder påsken ikke altid som den skal», Ingeniøren 2008/2019",
                   "https://ing.dk/artikel/derfor-falder-paasken-ikke-altid-som-den-skal"),
    "DAWP-1770": ("«Helligdagsreformen af 1770», da.wikipedia (forordningen 26.10.1770, Schou V s. 115)",
                  "https://da.wikipedia.org/wiki/Helligdagsreformen_af_1770"),
    "SNL-MARIMESSE": ("Dybdahl, «Marimesse om våren», Store norske leksikon",
                      "https://snl.no/Marimesse_om_v%C3%A5ren"),
    "NHL-BEDEDAGER": ("«Bededager», Norsk historisk leksikon (lokalhistoriewiki.no)",
                      "https://lokalhistoriewiki.no/wiki/Leksikon:Bededager"),
    "NOWP-BEDEDAG": ("«Store bededag», no.wikipedia", "https://no.wikipedia.org/wiki/Store_bededag"),
    "SNL-HELLIGDAG": ("«helligdag», Store norske leksikon", "https://snl.no/helligdag"),
    "SNL-ALLEHELGEN": ("«allehelgensdag», Store norske leksikon", "https://snl.no/allehelgensdag"),
    "SNL-KIRKEAAR": ("Thomassen, «kirkeår», Store norske leksikon", "https://snl.no/kirke%C3%A5r"),
    "NHL-TRINITATIS": ("«Trinitatis», Norsk historisk leksikon (lokalhistoriewiki.no)",
                       "https://lokalhistoriewiki.no/wiki/Leksikon:Trinitatis"),
    "CAMBRIDGE-PAASKE": ("Casebooks Project, «Dates and holy days» (påskedager, gammel stil), Cambridge UL",
                         "https://casebooks.lib.cam.ac.uk/using-the-casebooks/dates-and-holy-days"),
    "CENSUS-PAASKE": ("U.S. Census Bureau, «Easter dates» 1600–2099 (gregoriansk)",
                      "https://www.census.gov/data/software/x13as/genhol/easter-dates-frequency.html"),
}


class KirkekalenderFeil(Exception):
    """Ukjent betegnelse eller ugyldig inndata. Ingen dato beregnes."""
    kode = 1


class Tvetydig(KirkekalenderFeil):
    """Betegnelsen kan bety flere ting; alternativene følger med."""
    kode = 2

    def __init__(self, melding, alternativer):
        super().__init__(melding)
        self.alternativer = alternativer


class FinnesIkke(KirkekalenderFeil):
    """Betegnelsen er gjenkjent, men dagen finnes ikke det året."""
    kode = 3


# ---------------------------------------------------------------------------------------------
# Kalenderaritmetikk (juliansk dagnummer, JDN)
# ---------------------------------------------------------------------------------------------
def jdn_gregoriansk(a, m, d):
    x = (14 - m) // 12
    y = a + 4800 - x
    mm = m + 12 * x - 3
    return d + (153 * mm + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def jdn_juliansk(a, m, d):
    x = (14 - m) // 12
    y = a + 4800 - x
    mm = m + 12 * x - 3
    return d + (153 * mm + 2) // 5 + 365 * y + y // 4 - 32083


def fra_jdn_gregoriansk(j):
    a = j + 32044
    b = (4 * a + 3) // 146097
    c = a - 146097 * b // 4
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    return 100 * b + d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1


def fra_jdn_juliansk(j):
    c = j + 32082
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    return d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1


def ukedag(j):
    return j % 7  # 0 = mandag … 6 = søndag


def paaske_gregoriansk(a):
    """Gregoriansk computus (anonym gregoriansk algoritme). Gir (måned, dag) i gregoriansk kalender."""
    g, b, c = a % 19, a // 100, a % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    h = (19 * g + b - d - (b - f + 1) // 3 + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (g + 11 * h + 22 * l) // 451
    return (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1


def paaske_juliansk(a):
    """Juliansk (dionysisk) computus. Gir (måned, dag) i juliansk kalender."""
    d = (19 * (a % 19) + 15) % 30
    e = (2 * (a % 4) + 4 * (a % 7) - d + 34) % 7
    return (d + e + 114) // 31, (d + e + 114) % 31 + 1


# ---------------------------------------------------------------------------------------------
# Regelsett
# ---------------------------------------------------------------------------------------------
class Regelsett:
    kode = "?"
    navn = "?"
    min_aar, maks_aar = 1537, 2199

    def sivil_dato(self, j):
        raise NotImplementedError

    def jdn_sivil(self, a, m, d):
        raise NotImplementedError

    def paaske(self, aar):
        raise NotImplementedError


class NO_DK(Regelsett):
    """Danmark-Norge til 1814 og Norge etter 1814.

    Hver regel er versjonert med gyldighetsperiode og kilde-ID-er. Endres en regel, legges det
    til en ny versjon; den gamle slettes ikke (kilder og tester viser til ID-ene).
    """
    kode = "NO_DK"
    navn = "Danmark-Norge / Norge"
    KALENDERSKIFTE = (1700, 2, 18)  # juliansk; neste dag er 1. mars 1700 (gregoriansk)

    REGLER = {
        "NO_DK.kalender.v1": dict(
            tekst="Juliansk kalender til og med søndag 18.02.1700; neste dag var mandag 01.03.1700 "
                  "(gregoriansk). Datoer før 01.03.1700 oppgis i juliansk kalender.",
            kilder=["LEX-GREG", "VANGENT-ANOM"], sikkerhet="sikker"),
        "NO_DK.paaske.juliansk.v1": dict(
            tekst="Før 1700: juliansk (dionysisk) påskeberegning.",
            kilder=["CAMBRIDGE-PAASKE", "ING-PAASKE"], sikkerhet="sikker"),
        "NO_DK.paaske.forbedret.v1": dict(
            tekst="1700–1775: den protestantiske «forbedrede kalender» (astronomisk påske, Weigel). "
                  "Ga samme påskedag som den gregorianske i kongeriket utenom 1744 (i 1724 bare i "
                  "hertugdømmene). 1700: astronomisk "
                  "påske (4.4.) falt på jødisk påske og ble flyttet til 11.4. (= gregoriansk).",
            kilder=["VANGENT-ANOM", "WP-EASTER", "ING-PAASKE"], sikkerhet="sikker"),
        "NO_DK.paaske.1724.v2": dict(
            tekst="1724: kongeriket Danmark-Norge holdt påske samtidig med katolikkene, 16. april; hertugdømmene "
                  "(Slesvig-Holstein) holdt den én uke tidligere, 9. april (Søltoft; samme dato for kongeriket hos "
                  "Ingeniøren). van Gents «Danmark 9. april» gjelder trolig hertugdømmene. Ikke kontrollert mot en "
                  "samtidig norsk kirkebok eller almanakk.",
            kilder=["KU-SOLTOFT", "ING-PAASKE", "VANGENT-ANOM"], sikkerhet="sannsynlig"),
        "NO_DK.paaske.1744.v1": dict(
            tekst="1744: påskedag 29. mars i hele monarkiet (gregoriansk ville vært 5. april).",
            kilder=["KU-SOLTOFT", "VANGENT-ANOM", "ING-PAASKE"], sikkerhet="sikker"),
        "NO_DK.paaske.gregoriansk.v1": dict(
            tekst="Fra 1776: gregoriansk påskeberegning (Danmark og de protestantiske tyske statene "
                  "gikk over i 1776; Danmark avvek ikke i de senere avviksårene 1802–1845).",
            kilder=["WP-EASTER", "VANGENT-ANOM", "CENSUS-PAASKE"], sikkerhet="sikker"),
        "NO_DK.paaskefest.v1": dict(
            tekst="Bevegelige dager regnes fra påskedag (septuagesima −63, sexagesima −56, fastelavn "
                  "−49, invocavit −42, reminiscere −35, oculi −28, laetare −21, judica −14, palmesøndag "
                  "−7, skjærtorsdag −3, langfredag −2, quasimodogeniti +7, misericordia +14, jubilate +21, "
                  "cantate +28, rogate +35, Kristi himmelfart +39, exaudi +42, pinsedag +49, "
                  "trinitatis +56).",
            kilder=["VANGENT-FEST"], sikkerhet="sikker"),
        "NO_DK.trinitatis.v1": dict(
            tekst="Søndagene etter trinitatis nummereres fra trinitatis (+7 dager per søndag) fram til "
                  "1. søndag i advent. Antallet varierer fra 22 til 27 etter påskedagen; en søndag som "
                  "faller på eller etter 1. s. i advent, finnes ikke det året.",
            kilder=["VANGENT-FEST", "NHL-TRINITATIS"], sikkerhet="sikker"),
        "NO_DK.advent.v1": dict(
            tekst="1. søndag i advent er søndagen nærmest 30. november (27.11.–3.12.). Kirkeåret "
                  "begynner 1. søndag i advent.",
            kilder=["SNL-HELLIGDAG", "VANGENT-FEST", "SNL-KIRKEAAR"], sikkerhet="sikker"),
        "NO_DK.epifani.v1": dict(
            tekst="Søndager etter helligtrekonger: første søndag etter 6. januar og videre hver uke "
                  "fram til septuagesima. «Søndag etter nyttår» er en søndag 2.–5. januar; den finnes "
                  "ikke alle år.",
            kilder=["VANGENT-FEST"], sikkerhet="sannsynlig"),
        "NO_DK.fast.v1": dict(
            tekst="Faste dager: juledag 25.12., 2. juledag 26.12., 3. juledag 27.12., nyttårsdag 1.1., "
                  "helligtrekongersdag 6.1., kyndelsmesse 2.2., Maria budskapsdag 25.3., sankthansdag "
                  "24.6., Maria besøkelsesdag 2.7., mikkelsdag 29.9., allehelgensdag 1.11.",
            kilder=["DAWP-1770", "SNL-MARIMESSE", "SNL-ALLEHELGEN"], sikkerhet="sikker"),
        "NO_DK.helligdager1770.v1": dict(
            tekst="Forordning 26.10.1770 (gjeldende fra 1. søndag i advent 1770): avskaffet 3. juledag, "
                  "3. påskedag, 3. pinsedag, helligtrekongersdag, kyndelsmesse (Maria renselsesdag), "
                  "sankthansdag, Maria besøkelsesdag, mikkelsdag og allehelgensdag (tekstene flyttet "
                  "til første søndag etter 1. november). Maria budskapsdag flyttet til 5. søndag i "
                  "fasten. SNL oppgir virkning fra 1.1.1771 for Maria budskapsdag i Norge.",
            kilder=["DAWP-1770", "SNL-MARIMESSE"], sikkerhet="sikker"),
        "NO_DK.mariabudskap.moderne.v1": dict(
            tekst="I dag: søndagen 22.–28. mars; er den palmesøndag eller påskedag, brukes 5. søndag i "
                  "fasten. Året regelen ble innført i Norge, er ikke funnet.",
            kilder=["SNL-MARIMESSE"], sikkerhet="usikker"),
        "NO_DK.allehelgen.moderne.v1": dict(
            tekst="I dag: første søndag i november (1.–7.11.). Året regelen ble innført i Norge, er "
                  "ikke funnet.",
            kilder=["SNL-ALLEHELGEN"], sikkerhet="usikker"),
        "NO_DK.bededag.1686.v1": dict(
            tekst="Forordning 27.03.1686: én årlig bots- og bededag i stedet for ekstraordinære "
                  "bededager. I 1686 lagt til fjerde fredag etter trinitatis (25. juni).",
            kilder=["NHL-BEDEDAGER"], sikkerhet="sikker"),
        "NO_DK.bededag.paaske.v1": dict(
            tekst="1687–1915: store bededag fjerde fredag etter påske (påskedag + 26 dager).",
            kilder=["NHL-BEDEDAGER", "NOWP-BEDEDAG"], sikkerhet="sikker"),
        "NO_DK.bededag.1916.v1": dict(
            tekst="1916–1950: fredag før allehelgensdag (kongelig resolusjon 1916). Hvilken "
                  "allehelgensdag (første søndag etter/i november) er ikke kontrollert i lovteksten.",
            kilder=["NHL-BEDEDAGER", "NOWP-BEDEDAG"], sikkerhet="usikker"),
        "NO_DK.bededag.1951.v1": dict(
            tekst="Fra 1951: bots- og bededag siste søndag i oktober (= søndag før allehelgensdag). "
                  "SNL: bots- og bededag avskaffet som egen helligdag i 1950.",
            kilder=["NHL-BEDEDAGER", "NOWP-BEDEDAG", "SNL-HELLIGDAG"], sikkerhet="sikker"),
        "NO_DK.kirkeaar.v1": dict(
            tekst="Mange kirkebøker er ført etter kirkeår (fra 1. søndag i advent). En betegnelse fra "
                  "advent eller jul under årstallet N kan da høre til kalenderåret N−1.",
            kilder=["SNL-KIRKEAAR"], sikkerhet="sannsynlig"),
    }

    REFORM_1770_JDN = None  # settes i __init__ (1. søndag i advent 1770)

    def __init__(self):
        self.REFORM_1770_JDN = self._advent1_jdn(1770)

    # --- sivil kalender ---
    def jdn_sivil(self, a, m, d):
        if not (1 <= m <= 12 and 1 <= d <= 31):
            raise KirkekalenderFeil(f"Ugyldig dato: {a:04d}-{m:02d}-{d:02d}")
        if (a, m, d) <= self.KALENDERSKIFTE:
            j, tilbake = jdn_juliansk(a, m, d), fra_jdn_juliansk(jdn_juliansk(a, m, d))
        elif a == 1700 and m == 2:
            raise KirkekalenderFeil("Datoen 19.–29. februar 1700 fantes ikke i Danmark-Norge "
                                    "(18. februar ble fulgt av 1. mars).")
        else:
            j, tilbake = jdn_gregoriansk(a, m, d), fra_jdn_gregoriansk(jdn_gregoriansk(a, m, d))
        if tilbake != (a, m, d):
            raise KirkekalenderFeil(f"Ugyldig dato: {a:04d}-{m:02d}-{d:02d}")
        return j

    def sivil_dato(self, j):
        if j <= jdn_juliansk(*self.KALENDERSKIFTE):
            a, m, d = fra_jdn_juliansk(j)
            kal = "juliansk"
        else:
            a, m, d = fra_jdn_gregoriansk(j)
            kal = "gregoriansk"
        return {"jdn": j, "aar": a, "mnd": m, "dag": d, "kalender": kal}

    def kalender_for_aar(self, aar):
        if aar < 1700:
            return "juliansk"
        if aar == 1700:
            return "juliansk til 18.02.1700, gregoriansk fra 01.03.1700"
        return "gregoriansk"

    # --- påske ---
    def paaske(self, aar):
        """Gir dict med jdn, regel-ID, usikker og eventuell alternativ_jdn."""
        if aar < 1700:
            m, d = paaske_juliansk(aar)
            return dict(jdn=jdn_juliansk(aar, m, d), regel="NO_DK.paaske.juliansk.v1",
                        usikker=False, alternativ_jdn=None)
        m, d = paaske_gregoriansk(aar)
        greg = jdn_gregoriansk(aar, m, d)
        if aar >= 1776:
            return dict(jdn=greg, regel="NO_DK.paaske.gregoriansk.v1", usikker=False, alternativ_jdn=None)
        if aar == 1724:                          # kongeriket fulgte katolikkene (= gregoriansk)
            return dict(jdn=greg, regel="NO_DK.paaske.1724.v2", usikker=False, alternativ_jdn=None)
        if aar == 1744:
            return dict(jdn=jdn_gregoriansk(1744, 3, 29), regel="NO_DK.paaske.1744.v1",
                        usikker=False, alternativ_jdn=None)
        return dict(jdn=greg, regel="NO_DK.paaske.forbedret.v1", usikker=False, alternativ_jdn=None)

    def _advent1_jdn(self, aar):
        j = self.jdn_sivil(aar, 12, 3)
        return j - (ukedag(j) - 6) % 7

    # --- dagene ---
    def dager(self, aar):
        """Alle kirkelige betegnelser i kalenderåret `aar`.

        Gir en liste av dict: nokkel, navn, jdn (eller None), regler, status, usikkerhet,
        alternativer (liste av (jdn, forklaring)). status: entydig | usikker | avskaffet.
        """
        if not (self.min_aar <= aar <= self.maks_aar):
            raise KirkekalenderFeil(f"Året {aar} er utenfor området {self.min_aar}–{self.maks_aar} "
                                    f"for regelsettet {self.kode}.")
        P = self.paaske(aar)
        pj = P["jdn"]
        ut = []
        advent1 = self._advent1_jdn(aar)
        reform = self.REFORM_1770_JDN

        def legg(nokkel, navn, j, regler, status="entydig", usikkerhet=None, alternativer=None,
                 paaskeavh=False):
            d = dict(nokkel=nokkel, navn=navn, jdn=j, regler=list(regler), status=status,
                     usikkerhet=list(usikkerhet or []), alternativer=list(alternativer or []))
            if paaskeavh:
                d["regler"].insert(0, P["regel"])
                if P["usikker"] and j is not None:
                    d["status"] = "usikker"
                    d["usikkerhet"].append("Påskedagen dette året er uavklart (se regel %s)." % P["regel"])
                    d["alternativer"].append((j - pj + P["alternativ_jdn"],
                                              "hvis påsken fulgte den gregorianske beregningen"))
            ut.append(d)

        def avskaffet(nokkel, navn, j, regler):
            """Dag avskaffet ved forordningen 1770; før reformen vanlig dag, etter: krever kontekst."""
            if j < reform:
                legg(nokkel, navn, j, regler + ["NO_DK.helligdager1770.v1"])
            else:
                legg(nokkel, navn, None, regler + ["NO_DK.helligdager1770.v1"], status="avskaffet",
                     usikkerhet=["Dagen ble avskaffet som helligdag ved forordningen 26.10.1770 "
                                 "(fra 1. søndag i advent 1770). Brukt senere kan betegnelsen være et "
                                 "dagnavn for den tradisjonelle datoen, men det må avgjøres ut fra "
                                 "konteksten i kilden."],
                     alternativer=[(j, "tradisjonell kalenderdato (ikke helligdag etter 1770)")])
                if j < self.jdn_sivil(1771, 1, 1):
                    ut[-1]["usikkerhet"].append(
                        "Forordningen gjaldt fra 1. søndag i advent 1770, men SNL oppgir virkning fra "
                        "1.1.1771. Om dagen ble holdt i desember 1770, er ikke avklart.")

        R = "NO_DK.paaskefest.v1"
        F = "NO_DK.fast.v1"
        # Jul og nyttår (kalenderåret)
        legg("nyttaarsdag", "nyttårsdag", self.jdn_sivil(aar, 1, 1), [F])
        for dag in range(2, 6):
            j = self.jdn_sivil(aar, 1, dag)
            if ukedag(j) == 6:
                legg("sondag_etter_nyttaar", "søndag etter nyttår", j, ["NO_DK.epifani.v1"])
        h3k = self.jdn_sivil(aar, 1, 6)
        avskaffet("helligtrekongersdag", "helligtrekongersdag", h3k, [F])
        septuag = pj - 63
        s = h3k + 1 + (6 - ukedag(h3k + 1)) % 7
        n = 1
        while s < septuag:
            legg(f"s_e_helligtrekonger_{n}", f"{n}. søndag etter helligtrekonger", s, ["NO_DK.epifani.v1"])
            s += 7
            n += 1
        avskaffet("kyndelsmesse", "kyndelsmesse (Maria renselsesdag)", self.jdn_sivil(aar, 2, 2), [F])

        for nokkel, navn, off in [
            ("septuagesima", "septuagesima", -63), ("sexagesima", "sexagesima", -56),
            ("fastelavn", "fastelavnssøndag (quinquagesima, esto mihi)", -49),
            ("fasten_1", "1. søndag i fasten (invocavit)", -42),
            ("fasten_2", "2. søndag i fasten (reminiscere)", -35),
            ("fasten_3", "3. søndag i fasten (oculi)", -28),
            ("fasten_4", "4. søndag i fasten (laetare)", -21),
            ("fasten_5", "5. søndag i fasten (judica)", -14),
            ("palmesondag", "palmesøndag", -7), ("skjaertorsdag", "skjærtorsdag", -3),
            ("langfredag", "langfredag", -2), ("paaskedag", "påskedag", 0),
            ("paaskedag_2", "2. påskedag", 1),
        ]:
            legg(nokkel, navn, pj + off, [R], paaskeavh=True)
        if pj + 2 < reform:
            legg("paaskedag_3", "3. påskedag", pj + 2, [R, "NO_DK.helligdager1770.v1"], paaskeavh=True)
        else:
            avskaffet("paaskedag_3", "3. påskedag", pj + 2, [R])
        for i, (latin, off) in enumerate([("quasimodogeniti", 7), ("misericordia domini", 14),
                                          ("jubilate", 21), ("cantate", 28), ("rogate", 35)], start=1):
            legg(f"s_e_paaske_{i}", f"{i}. søndag etter påske ({latin})", pj + off, [R], paaskeavh=True)
        legg("kristi_himmelfart", "Kristi himmelfartsdag", pj + 39, [R], paaskeavh=True)
        legg("s_e_himmelfart", "søndag etter Kristi himmelfart (exaudi; 6. søndag etter påske)", pj + 42,
             [R], paaskeavh=True)
        legg("pinsedag", "pinsedag", pj + 49, [R], paaskeavh=True)
        legg("pinsedag_2", "2. pinsedag", pj + 50, [R], paaskeavh=True)
        if pj + 51 < reform:
            legg("pinsedag_3", "3. pinsedag", pj + 51, [R, "NO_DK.helligdager1770.v1"], paaskeavh=True)
        else:
            avskaffet("pinsedag_3", "3. pinsedag", pj + 51, [R])
        legg("trinitatis", "trinitatis (treenighetssøndag)", pj + 56, [R], paaskeavh=True)
        n = 1
        while pj + 56 + 7 * n < advent1:
            legg(f"s_e_trinitatis_{n}", f"{n}. søndag etter trinitatis", pj + 56 + 7 * n,
                 [R, "NO_DK.trinitatis.v1"], paaskeavh=True)
            n += 1

        # Store bededag / bots- og bededag
        if aar == 1686:
            legg("store_bededag", "store bededag (bots- og bededag)", self.jdn_sivil(1686, 6, 25),
                 ["NO_DK.bededag.1686.v1"])
        elif 1687 <= aar <= 1915:
            legg("store_bededag", "store bededag (bots- og bededag)", pj + 26, ["NO_DK.bededag.paaske.v1"],
                 paaskeavh=True)
        elif 1916 <= aar <= 1950:
            ah = self._allehelgen_soendag(aar)
            legg("store_bededag", "bots- og bededag", ah - 2, ["NO_DK.bededag.1916.v1"], status="usikker",
                 usikkerhet=["Regelen 1916–1950 («fredag før allehelgensdag») er ikke kontrollert i "
                             "lovteksten; beregnet som fredagen før første søndag i november."])
        elif aar >= 1951:
            j = self.jdn_sivil(aar, 10, 31)
            legg("store_bededag", "bots- og bededag", j - (ukedag(j) - 6) % 7, ["NO_DK.bededag.1951.v1"])

        # Maria budskapsdag
        mb = self.jdn_sivil(aar, 3, 25)
        if mb < reform:
            us, alt = [], []
            if pj - 7 <= mb <= pj + 1:
                us.append("25. mars faller i den stille uke eller påskehelgen dette året. Regelen for "
                          "flytting før 1770 er ikke kontrollert.")
            legg("maria_budskapsdag", "Maria budskapsdag (Maria bebudelsesdag)", mb, [F],
                 status="usikker" if us else "entydig", usikkerhet=us, alternativer=alt)
        else:
            us, alt = [], []
            if aar >= 1900:
                moderne = self._maria_moderne(aar, pj)
                if moderne != pj - 14:
                    us.append("Senere norsk regel (søndagen 22.–28. mars) gjelder fra et år som ikke er "
                              "funnet; for 1900-tallet må regelen kontrolleres.")
                    alt.append((moderne, "senere norsk regel: søndagen 22.–28. mars"))
            legg("maria_budskapsdag", "Maria budskapsdag (flyttet til 5. søndag i fasten)", pj - 14,
                 [R, "NO_DK.helligdager1770.v1"] + (["NO_DK.mariabudskap.moderne.v1"] if us else []),
                 status="usikker" if us else "entydig", usikkerhet=us, alternativer=alt, paaskeavh=True)

        avskaffet("sankthansdag", "sankthansdag (Johannes døperens dag)", self.jdn_sivil(aar, 6, 24), [F])
        avskaffet("maria_besokelsesdag", "Maria besøkelsesdag", self.jdn_sivil(aar, 7, 2), [F])
        avskaffet("mikkelsdag", "mikkelsdag (Mikaelsmesse)", self.jdn_sivil(aar, 9, 29), [F])

        # Allehelgensdag
        nov1 = self.jdn_sivil(aar, 11, 1)
        if nov1 < reform:
            legg("allehelgensdag", "allehelgensdag", nov1, [F])
        else:
            j = nov1 + 1 + (6 - ukedag(nov1 + 1)) % 7  # første søndag etter 1. november
            us, alt = [], []
            if ukedag(nov1) == 6:
                us.append("1. november er en søndag. Forordningen 1770 sier «første søndag etter "
                          "1. november»; om 1. november selv regnes med, er ikke avklart.")
                alt.append((nov1, "hvis 1. november (søndag) regnes med; senere norsk regel"))
            legg("allehelgensdag", "allehelgensdag (tekstene flyttet til første søndag etter 1. november)", j,
                 [F, "NO_DK.helligdager1770.v1"] + (["NO_DK.allehelgen.moderne.v1"] if us else []),
                 status="usikker" if us else "entydig", usikkerhet=us, alternativer=alt)

        # Advent og jul
        for n in range(1, 5):
            legg(f"advent_{n}", f"{n}. søndag i advent", advent1 + 7 * (n - 1), ["NO_DK.advent.v1"])
        legg("juledag", "juledag (1. juledag)", self.jdn_sivil(aar, 12, 25), [F])
        legg("juledag_2", "2. juledag", self.jdn_sivil(aar, 12, 26), [F])
        j27 = self.jdn_sivil(aar, 12, 27)
        if j27 < reform:
            legg("juledag_3", "3. juledag", j27, [F, "NO_DK.helligdager1770.v1"])
        else:
            avskaffet("juledag_3", "3. juledag", j27, [F])

        ut.sort(key=lambda d: (d["jdn"] if d["jdn"] is not None else d["alternativer"][0][0]))
        return ut

    def _allehelgen_soendag(self, aar):
        nov1 = self.jdn_sivil(aar, 11, 1)
        return nov1 + (6 - ukedag(nov1)) % 7  # første søndag i november

    def _maria_moderne(self, aar, pj):
        j = self.jdn_sivil(aar, 3, 28)
        s = j - (ukedag(j) - 6) % 7
        return pj - 14 if s in (pj - 7, pj) else s


class SE(Regelsett):
    """Reservert for svenske kirkebøker. Ikke implementert – svensk kalender (1700–1712, 1753) og
    svensk påske (1740–1844) avviker fra NO_DK og skal ha egne, kildebelagte regler."""
    kode = "SE"
    navn = "Sverige (ikke implementert)"

    def dager(self, aar):
        raise KirkekalenderFeil("Regelsettet SE er ikke implementert ennå.")


REGELSETT = {"NO_DK": NO_DK, "SE": SE}


def hent_regelsett(kode="NO_DK"):
    if kode not in REGELSETT:
        raise KirkekalenderFeil(f"Ukjent regelsett: {kode}")
    return REGELSETT[kode]()


# ---------------------------------------------------------------------------------------------
# Tolking av historiske skrivemåter
# ---------------------------------------------------------------------------------------------
ORDTALL = {"forste": 1, "fyrste": 1, "fiorste": 1, "anden": 2, "annen": 2, "andre": 2, "tredie": 3,
           "tredje": 3, "fjerde": 4, "fierde": 4, "femte": 5, "sjette": 6, "siette": 6, "syvende": 7,
           "sjuende": 7, "ottende": 8, "aattende": 8, "niende": 9, "tiende": 10}
ROMERTALL = {"i": 1, "v": 5, "x": 10}


def _tall(tok):
    tok = tok.strip()
    m = re.fullmatch(r"(\d{1,2})(?:ste|den|dje|die|tte|nde|ne|de|te|e)?", tok)
    if m:
        return int(m.group(1))
    if tok in ORDTALL:
        return ORDTALL[tok]
    if re.fullmatch(r"[ivx]{1,6}", tok):
        verdi, forrige = 0, 0
        for ch in reversed(tok):
            v = ROMERTALL[ch]
            verdi = verdi - v if v < forrige else verdi + v
            forrige = max(forrige, v)
        return verdi
    return None


def normaliser(tekst):
    t = tekst.lower()
    for a, b in [("æ", "ae"), ("ø", "o"), ("ö", "o"), ("å", "aa"), ("ä", "ae"), ("ü", "u"),
                 ("ſ", "s"), ("w", "v")]:
        t = t.replace(a, b)
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"(\d)\s*\.", r"\1 ", t)          # 3. -> 3
    t = re.sub(r"[^a-z0-9]+", " ", t)
    t = re.sub(r"\b(jul|jule|juli|paaske|paske|pinse|pindse|pintse|pintze|nyt?t?aars?|himmelfarts?)\s+dag",
               r"\1dag", t)
    t = re.sub(r"\bhellig\s*(?:tre|3)\s*kongers?", "helligtrekonger", t)
    t = re.sub(r"\bh\s*3\s*k(onger)?\b", "helligtrekonger", t)
    t = re.sub(r"\bstore\s+bede", "storebede", t)
    t = re.sub(r"\bbots\s+og\s+bededag", "bededag", t)
    t = re.sub(r"\bsanct?\s*hans|\bsankt\s*hans|\bst\s+hans", "sankthans", t)
    return re.sub(r"\s+", " ", t).strip()


ORD = r"(\d{1,2}(?:ste|den|dje|die|tte|nde|ne|de|te|e)?|[ivx]{1,6}|" + "|".join(ORDTALL) + r")"
# I norsk ordstilling («n. søndag …») godtas ikke en enslig «i» som romertall: «døbt i Søndag …».
ORD_NO = r"(\d{1,2}(?:ste|den|dje|die|tte|nde|ne|de|te|e)?|[ivx]{2,6}|v|x|" + "|".join(ORDTALL) + r")"
SON = r"(?:sondagen|sondag|sondags|sond|son|s|dominica|domin|dom|dnca|dca)"
SON_LAT = r"(?:dominica|domin|dom|dnca|dca)"
ETTER = r"(?:efter|etter|eft|ef|e|p|post|after)"
ANKER = {
    "paaske": r"(?:paaske\w*|paske\w*|pasch\w*|pasc|pask|resurr\w*)",
    "trinitatis": r"(?:trinitatis|trinit\w*|trin|trefoldighed\w*|trefoldighet\w*|treenighet\w*)",
    "helligtrekonger": r"(?:helligtrekonger\w*|epiph\w*|epif\w*|epiphanias)",
    "advent": r"(?:advent\w*|adv)",
    "fasten": r"(?:fasten|faste|quadrages\w*)",
}

# Navngitte dager. Rekkefølgen er viktig (lengste/mest spesifikke først).
NAVN = [
    (r"\bstorebede\w*|\bbededag\w*|\bbede\s+dag\w*", "store_bededag"),
    (r"\bseptuag\w*", "septuagesima"),
    (r"\bsexag\w*", "sexagesima"),
    (r"\bquinquag\w*|\besto\s+mihi|\bfastelavn\w*", "fastelavn"),
    (r"\binvoca[vb]it\w*", "fasten_1"),
    (r"\breminisc\w*", "fasten_2"),
    (r"\boculi\b", "fasten_3"),
    (r"\b(?:laetare|latare|letare)\b", "fasten_4"),
    (r"\b[ij]udica\b", "fasten_5"),
    (r"\bpalm\w*", "palmesondag"),
    (r"\bsk[ij]?aertorsdag\w*|\bskjertorsdag\w*|\bskiertorsdag\w*|\bgr[oa]e?n\s*torsdag\w*|\bcoena\s+domini",
     "skjaertorsdag"),
    (r"\blangfredag\w*|\bparasceve", "langfredag"),
    (r"\bquasi\s*modo\w*", "s_e_paaske_1"),
    (r"\bmisericordi\w*(?:\s+domini)?", "s_e_paaske_2"),
    (r"\bjubilate\b", "s_e_paaske_3"),
    (r"\bcantate\b", "s_e_paaske_4"),
    (r"\brogate\b|\bvocem\s+jucunditatis", "s_e_paaske_5"),
    (r"\bexaudi\b", "s_e_himmelfart"),
    (r"\b(?:" + SON + r")\s+(?:" + ETTER + r")\s+(?:kristi|christi|chr|kr)?\s*himmelfart\w*", "s_e_himmelfart"),
    (r"\b(?:kristi|christi|chr|kr)?\s*himmelfart\w*|\bascensio\w*", "kristi_himmelfart"),
    (r"\b(?:" + SON + r")\s+(?:" + ETTER + r")\s+nyt?t?aar\w*|\b(?:" + SON + r")\s+(?:" + ETTER
     + r")\s+nyaar\w*", "sondag_etter_nyttaar"),
    (r"\bnyt?t?aarsdag\w*|\bnytaar\b|\bcircumcis\w*", "nyttaarsdag"),
    (r"\bhelligtrekonger\s*dag\w*|\bhelligtrekonger$|\bepiphan\w*\s+domini|\bfest\w*\s+epiph\w*",
     "helligtrekongersdag"),
    (r"\bkyndel\w*|\bmaria\w*\s+rens\w*|\bmariae?\s+renselse\w*|\bpurificat\w*", "kyndelsmesse"),
    (r"\bmaria\w*\s+(?:budskap|bebudelse|bebudelses)\w*|\bmarie\s+bebud\w*|\bannunciat\w*|\bvaarfrue\w*",
     "maria_budskapsdag"),
    (r"\bmaria\w*\s+besog\w*|\bmarie\s+besog\w*|\bvisitat\w*", "maria_besokelsesdag"),
    (r"\bsankthans\w*|\bjohann\w*\s+dop\w*\s+dag|\bnativitat\w*\s+johann\w*", "sankthansdag"),
    (r"\bmikkels\w*|\bmichael\w*|\bmichel\w*|\bmikaels\w*", "mikkelsdag"),
    (r"\ballehelgen\w*|\balle\s+helgen\w*|\bomnium\s+sanct\w*", "allehelgensdag"),
    (r"\btrinitatis\s*(?:sondag|son)?\w*|\btrefoldighed\w*\s+(?:sondag|fest)|\btreenighetssondag",
     "trinitatis"),
    (r"\bjuledag\w*", "juledag"),
    (r"\bpaa?skedag\w*|\bpaa?ske\s*sondag", "paaskedag"),
    (r"\bpin[dt]?z?sedag\w*|\bpin[dt]?z?se\s*sondag", "pinsedag"),
]


def _rel_mønstre():
    """Mønstre for «n. søndag etter/i X» (norsk og latinsk ordstilling)."""
    m = []
    for anker, uttr in ANKER.items():
        if anker in ("advent", "fasten"):
            rel = r"(?:i|in|udi)\s+(?:den\s+)?"
        else:
            rel = r"(?:" + ETTER + r")\s+(?:den\s+|det\s+)?"
        m.append((anker, re.compile(r"\b" + ORD_NO + r"\s+" + SON + r"\s+" + rel + uttr + r"\b")))
        m.append((anker, re.compile(r"\b" + SON_LAT + r"\s+" + ORD + r"\s+(?:" + rel + r")?" + uttr + r"\b")))
    return m


REL = _rel_mønstre()
HØYTID_ORD = re.compile(r"\b" + ORD_NO + r"\s+(juledag|paa?skedag|pin[dt]?z?sedag)\w*")
LØS_SØNDAG = re.compile(r"\b" + ORD_NO + r"\s+" + SON + r"\b(?!\s+(?:" + ETTER + r"|i|in)\b)")


def _treff(t, tekst):
    # Sett sammensatte betegnelser før enkeltord slik at «2. juledag»
    # ikke også gir treff på «juledag».
    for f in HØYTID_ORD.finditer(t):
        n, dag = _tall(f.group(1)), f.group(2)
        grunn = "juledag" if dag.startswith("jul") else "paaskedag" if dag.startswith("pa") else "pinsedag"
        if n is not None and 1 <= n <= 3:
            yield f, grunn if n == 1 else f"{grunn}_{n}"
        elif n is not None:
            raise FinnesIkke(f"«{tekst}»: det finnes ingen {n}. {grunn.replace('aa', 'å')}.")
    for anker, mønster in REL:
        for f in mønster.finditer(t):
            n = _tall(f.group(1))
            if n is not None and n >= 1:
                yield f, _rel_nokkel(anker, n, tekst)
    for mønster, nokkel in NAVN:
        for f in re.finditer(mønster, t):
            yield f, nokkel


def tolk(tekst, dato_for=None):
    """Finn alle ulike betegnelser. Flere navn på samme dag teller én gang."""
    t = normaliser(tekst)
    opptatt = set()
    dager = {}
    for f, nokkel in _treff(t, tekst):
        span = range(*f.span())
        if opptatt.isdisjoint(span):
            opptatt.update(span)
            dager.setdefault(nokkel, f.group().strip())
    if len(dager) > 1:
        alternativer = []
        for nokkel, navn in dager.items():
            dato = dato_for(nokkel) if dato_for else None
            alternativer.append(f"{navn} ({dato})" if dato else navn)
        raise Tvetydig(f"«{tekst}»: flere kirkelige betegnelser. Velg én.", alternativer)
    if dager:
        return next(iter(dager.items()))
    f = LØS_SØNDAG.search(t)
    if f and _tall(f.group(1)):
        n = _tall(f.group(1))
        alt = [f"{n}. søndag i advent", f"{n}. søndag etter helligtrekonger", f"{n}. søndag i fasten",
               f"{n}. søndag etter påske", f"{n}. søndag etter trinitatis"]
        raise Tvetydig(f"«{tekst}»: søndagen mangler referanse (advent, helligtrekonger, fasten, påske, "
                       f"trinitatis). Oppgi hele betegnelsen.", alt)
    raise KirkekalenderFeil(f"Ukjent kirkelig betegnelse: «{tekst}». Ingen dato er beregnet.")


def _rel_nokkel(anker, n, tekst):
    grenser = {"advent": 4, "fasten": 5, "paaske": 6, "helligtrekonger": 6, "trinitatis": 27}
    if n > grenser[anker]:
        visning = {"paaske": "påske", "helligtrekonger": "helligtrekonger", "trinitatis": "trinitatis",
                   "advent": "advent", "fasten": "fasten"}[anker]
        raise FinnesIkke(f"«{tekst}»: det finnes ikke en {n}. søndag "
                         f"{'i' if anker in ('advent', 'fasten') else 'etter'} {visning} i noe år.")
    if anker == "paaske":
        return "s_e_himmelfart" if n == 6 else f"s_e_paaske_{n}"
    if anker == "fasten":
        return f"fasten_{n}"
    if anker == "advent":
        return f"advent_{n}"
    return f"s_e_{anker}_{n}"


# ---------------------------------------------------------------------------------------------
# Oppslag
# ---------------------------------------------------------------------------------------------
KIRKEAAR_FORSKJØVET = {"advent_1", "advent_2", "advent_3", "advent_4", "juledag", "juledag_2", "juledag_3"}


def _dato_ut(rs, j):
    d = rs.sivil_dato(j)
    ut = {"dato": f"{d['aar']:04d}-{d['mnd']:02d}-{d['dag']:02d}", "ukedag": UKEDAGER[ukedag(j)],
          "kalender": d["kalender"]}
    if d["kalender"] == "juliansk":
        g = fra_jdn_gregoriansk(j)
        ut["gregoriansk_ekvivalent"] = f"{g[0]:04d}-{g[1]:02d}-{g[2]:02d}"
    return ut


def _kilder_for(rs, regler):
    ider = []
    for r in regler:
        for k in rs.REGLER[r]["kilder"]:
            if k not in ider:
                ider.append(k)
    return [{"id": k, "tittel": KILDER[k][0], "url": KILDER[k][1], "kontrollert": KONTROLLDATO} for k in ider]


def _finn(rs, aar, nokkel):
    for d in rs.dager(aar):
        if d["nokkel"] == nokkel:
            return d
    return None


def _ikke_funnet(rs, aar, nokkel, tekst):
    if nokkel.startswith("s_e_trinitatis_"):
        antall = sum(1 for d in rs.dager(aar) if d["nokkel"].startswith("s_e_trinitatis_"))
        raise FinnesIkke(f"«{tekst}»: {aar} har bare {antall} søndager etter trinitatis "
                         f"(1. søndag i advent kommer før).")
    if nokkel.startswith("s_e_helligtrekonger_"):
        antall = sum(1 for d in rs.dager(aar) if d["nokkel"].startswith("s_e_helligtrekonger_"))
        raise FinnesIkke(f"«{tekst}»: {aar} har bare {antall} søndager etter helligtrekonger "
                         f"(septuagesima kommer før).")
    if nokkel == "sondag_etter_nyttaar":
        raise FinnesIkke(f"«{tekst}»: {aar} har ingen søndag mellom 2. og 5. januar.")
    if nokkel == "store_bededag":
        raise FinnesIkke(f"«{tekst}»: den årlige store bededag ble innført ved forordning 27.03.1686. "
                         f"Før det ble det holdt ukentlige og ekstraordinære bededager (se "
                         f"NO_DK.bededag.1686.v1); de kan ikke beregnes.")
    raise FinnesIkke(f"«{tekst}»: finnes ikke i {aar}.")


def oppslag(aar, tekst, regelsett="NO_DK", aarstype="kalenderaar"):
    """Gir dato for en kirkelig betegnelse. aarstype: kalenderaar | kirkeaar | ukjent."""
    rs = hent_regelsett(regelsett)
    def dato_for(nøkkel):
        år = aar - 1 if aarstype == "kirkeaar" and nøkkel in KIRKEAAR_FORSKJØVET else aar
        if aarstype == "ukjent" and nøkkel in KIRKEAAR_FORSKJØVET:
            return None
        dag = _finn(rs, år, nøkkel)
        if dag and dag["jdn"] is not None:
            return _dato_ut(rs, dag["jdn"])["dato"]
        return None

    nokkel, treff = tolk(tekst, dato_for)
    brukt_aar = aar - 1 if (aarstype == "kirkeaar" and nokkel in KIRKEAAR_FORSKJØVET) else aar
    d = _finn(rs, brukt_aar, nokkel)
    if d is None:
        _ikke_funnet(rs, brukt_aar, nokkel, tekst)
    P = rs.paaske(brukt_aar)
    regler = list(d["regler"])
    if "NO_DK.kalender.v1" not in regler:
        regler.insert(0, "NO_DK.kalender.v1")
    usikkerhet = list(d["usikkerhet"])
    alternativer = [dict(**_dato_ut(rs, j), forklaring=f) for j, f in d["alternativer"]]
    merknader = []
    if nokkel in KIRKEAAR_FORSKJØVET:
        regler.append("NO_DK.kirkeaar.v1")
        annet = _finn(rs, aar - 1 if brukt_aar == aar else aar, nokkel)
        if annet and annet["jdn"] is not None:
            forkl = ("hvis årstallet er kirkeåret (protokollen ført fra 1. søndag i advent)"
                     if brukt_aar == aar else "hvis årstallet er kalenderåret")
            if aarstype == "ukjent":
                usikkerhet.append("Det er ikke oppgitt om årstallet er kalenderår eller kirkeår.")
                alternativer.append(dict(**_dato_ut(rs, annet["jdn"]), forklaring=forkl))
            else:
                merknader.append(f"Årstallet er tolket som {'kirkeår' if aarstype == 'kirkeaar' else 'kalenderår'}; "
                                 f"{forkl}: {_dato_ut(rs, annet['jdn'])['dato']}.")
    status = d["status"]
    if aarstype == "ukjent" and alternativer and status == "entydig":
        status = "usikker"
    ut = {
        "original": tekst,
        "gjenkjent": treff,
        "normalisert": d["navn"],
        "nokkel": nokkel,
        "aar": aar,
        "aarstolkning": {"kalenderaar": "kalenderår", "kirkeaar": "kirkeår", "ukjent": "ukjent"}[aarstype],
        "status": status,
        "grunnlag": GRUNNLAG_UTLEDET if status == "entydig" else GRUNNLAG_USIKKER,
    }
    if d["jdn"] is not None:
        ut.update(_dato_ut(rs, d["jdn"]))
    else:
        ut.update({"dato": None, "ukedag": None, "kalender": rs.sivil_dato(d["alternativer"][0][0])["kalender"]})
    ut.update({
        "kalendergrunnlag": rs.kalender_for_aar(brukt_aar),
        "paaskedag": _dato_ut(rs, P["jdn"])["dato"],
        "paaskeregel": P["regel"] + ": " + rs.REGLER[P["regel"]]["tekst"],
        "historisk_regel": [f"{r}: {rs.REGLER[r]['tekst']}" for r in regler],
        "kilder": _kilder_for(rs, regler),
        "usikkerhet": usikkerhet,
        "alternativer": alternativer,
        "merknader": merknader,
        "regelsett": rs.kode,
        "merknad": MERKNAD,
    })
    return ut


def hele_aaret(aar, regelsett="NO_DK"):
    rs = hent_regelsett(regelsett)
    P = rs.paaske(aar)
    rader = []
    for d in rs.dager(aar):
        j = d["jdn"] if d["jdn"] is not None else d["alternativer"][0][0]
        r = {"betegnelse": d["navn"], "nokkel": d["nokkel"], "status": d["status"], **_dato_ut(rs, j)}
        if d["jdn"] is None:
            r["dato_merknad"] = "avskaffet 1770; tradisjonell dato, ikke helligdag"
        if d["usikkerhet"]:
            r["usikkerhet"] = d["usikkerhet"]
        rader.append(r)
    return {"aar": aar, "regelsett": rs.kode, "kalendergrunnlag": rs.kalender_for_aar(aar),
            "paaskedag": _dato_ut(rs, P["jdn"])["dato"], "paaskeregel": P["regel"],
            "paaske_usikker": P["usikker"], "dager": rader, "grunnlag": GRUNNLAG_UTLEDET, "merknad": MERKNAD}


def for_dato(datotekst, regelsett="NO_DK"):
    rs = hent_regelsett(regelsett)
    f = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", datotekst.strip())
    if not f:
        raise KirkekalenderFeil(f"Datoen må skrives ÅÅÅÅ-MM-DD: «{datotekst}»")
    a, m, d = map(int, f.groups())
    j = rs.jdn_sivil(a, m, d)
    treff = []
    for dag in rs.dager(a):
        hoved = dag["jdn"] == j
        alt = [forkl for (aj, forkl) in dag["alternativer"] if aj == j]
        if hoved or alt:
            treff.append({"betegnelse": dag["navn"], "nokkel": dag["nokkel"],
                          "status": dag["status"] if hoved else "alternativ",
                          "usikkerhet": dag["usikkerhet"] + ([f"Bare som alternativ: {alt[0]}"] if not hoved else []),
                          "historisk_regel": dag["regler"]})
    # Kirkeårsforskjøvne dager fra neste kirkeår (advent/jul i desember) er allerede med som kalenderdato.
    return {"dato": datotekst, **_dato_ut(rs, j), "regelsett": rs.kode,
            "kalendergrunnlag": rs.kalender_for_aar(a), "betegnelser": treff,
            "grunnlag": GRUNNLAG_EKSPLISITT,
            "merknad": "Datoen er oppgitt; de kirkelige betegnelsene er beregnet ut fra den."}


# ---------------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------------
def _norsk_dato(iso):
    a, m, d = map(int, iso.split("-"))
    return f"{d}. {MAANEDER[m - 1]} {a}"


def _skriv_oppslag(r):
    print(f"Original betegnelse:   {r['original']}")
    print(f"Normalisert:           {r['normalisert']}  (gjenkjent: «{r['gjenkjent']}»)")
    if r["dato"]:
        ekv = f"; gregoriansk {r['gregoriansk_ekvivalent']}" if r.get("gregoriansk_ekvivalent") else ""
        print(f"Beregnet dato:         {r['dato']} ({r['ukedag']} {_norsk_dato(r['dato'])}, {r['kalender']}{ekv})")
    else:
        print("Beregnet dato:         ingen (krever kontekst, se alternativer)")
    print(f"Årstolkning:           {r['aarstolkning']} {r['aar']}")
    print(f"Status:                {r['status']}")
    print(f"Grunnlag:              {r['grunnlag']}")
    print(f"Kalendergrunnlag:      {r['kalendergrunnlag']}; påskedag {r['paaskedag']}")
    print(f"Påskeregel:            {r['paaskeregel']}")
    print("Historisk regel:")
    for h in r["historisk_regel"]:
        print(f"  - {h}")
    print("Kilder:")
    for k in r["kilder"]:
        print(f"  - [{k['id']}] {k['tittel']}. {k['url']} (kontrollert {k['kontrollert']})")
    for u in r["usikkerhet"]:
        print(f"USIKKER: {u}")
    for a in r["alternativer"]:
        print(f"Alternativ: {a['dato']} ({a['ukedag']}) – {a['forklaring']}")
    for m in r["merknader"]:
        print(f"Merk: {m}")
    print(f"NB: {r['merknad']}")


def main(argv=None):
    p = argparse.ArgumentParser(description="Oversetter kirkelige betegnelser til datoer (NO_DK).")
    p.add_argument("aar", nargs="?", type=int, help="årstall")
    p.add_argument("betegnelse", nargs="?", help="kirkelig betegnelse, gjerne hele teksten fra kilden")
    p.add_argument("--aar", dest="aar2", type=int, help="årstall (for --hele-aaret)")
    p.add_argument("--hele-aaret", action="store_true", help="list alle betegnelser i året")
    p.add_argument("--dato", help="ÅÅÅÅ-MM-DD: vis kirkelige betegnelser for datoen")
    p.add_argument("--kirkeaar", action="store_true", help="årstallet er kirkeåret")
    p.add_argument("--aarstype", choices=["kalenderaar", "kirkeaar", "ukjent"], default=None)
    p.add_argument("--regelsett", default="NO_DK")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    aarstype = a.aarstype or ("kirkeaar" if a.kirkeaar else "kalenderaar")
    try:
        if a.dato:
            r = for_dato(a.dato, a.regelsett)
            if a.json:
                print(json.dumps(r, ensure_ascii=False, indent=2))
            else:
                ekv = f", gregoriansk {r['gregoriansk_ekvivalent']}" if r.get("gregoriansk_ekvivalent") else ""
                print(f"{r['dato']} ({r['ukedag']}, {r['kalender']}{ekv})")
                if not r["betegnelser"]:
                    print("  ingen kirkelig betegnelse i regelsettet")
                for b in r["betegnelser"]:
                    tillegg = f" [{b['status']}]" if b["status"] != "entydig" else ""
                    print(f"  {b['betegnelse']}{tillegg}")
                    for u in b["usikkerhet"]:
                        print(f"    USIKKER: {u}")
                print(f"NB: {r['merknad']}")
            return 0
        if a.hele_aaret:
            aar = a.aar2 or a.aar
            if aar is None:
                p.error("--hele-aaret krever --aar ÅR")
            r = hele_aaret(aar, a.regelsett)
            if a.json:
                print(json.dumps(r, ensure_ascii=False, indent=2))
            else:
                print(f"{aar} ({r['regelsett']}, {r['kalendergrunnlag']}); påskedag {r['paaskedag']} "
                      f"[{r['paaskeregel']}{', USIKKER' if r['paaske_usikker'] else ''}]")
                for d in r["dager"]:
                    merk = f"  [{d['status']}]" if d["status"] != "entydig" else ""
                    print(f"  {d['dato']}  {d['ukedag']:<8} {d['betegnelse']}{merk}")
                print(f"NB: {r['merknad']}")
            return 0
        aar = a.aar if a.aar is not None else a.aar2
        if aar is None or not a.betegnelse:
            p.error("bruk: kirkekalender.py ÅR \"BETEGNELSE\" | --aar ÅR --hele-aaret | --dato ÅÅÅÅ-MM-DD")
        r = oppslag(aar, a.betegnelse, a.regelsett, aarstype)
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=2))
        else:
            _skriv_oppslag(r)
        return 0 if r["status"] == "entydig" or r["dato"] else 2
    except KirkekalenderFeil as e:
        if a.json:
            ut = {"feil": str(e), "type": type(e).__name__, "grunnlag": None}
            if isinstance(e, Tvetydig):
                ut["alternativer"] = e.alternativer
            print(json.dumps(ut, ensure_ascii=False, indent=2))
        else:
            print(f"FEIL: {e}", file=sys.stderr)
            if isinstance(e, Tvetydig):
                for alt in e.alternativer:
                    print(f"  mulig: {alt}", file=sys.stderr)
        return e.kode


if __name__ == "__main__":
    sys.exit(main())
