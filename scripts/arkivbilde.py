"""Hent én valgt visning. En HTTP-status gjelder bare dette kallet."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request


def status(kode):
    return {400: "BAD_REQUEST", 401: "AUTH_REQUIRED", 403: "DENIED",
            404: "NOT_FOUND", 429: "RATE_LIMITED"}.get(
                kode, "SERVICE_ERROR" if 500 <= kode < 600 else "UNKNOWN")


def med_pause(kall):
    """Vent fra forrige svar, også når forrige prosess feilet."""
    import fcntl
    from functools import wraps
    import time

    @wraps(kall)
    def begrens(url):
        mappe = Path.home() / ".norsk-slektsforskning"
        mappe.mkdir(mode=0o700, exist_ok=True)
        with (mappe / "siste-svar").open("a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            sist = f.read()
            if sist:
                tid = float(sist)
                # En tilbakestilt klokke gir én full pause.
                vent = 6 - max(0, time.time() - tid)
                if vent > 0:
                    time.sleep(vent)
            try:
                return kall(url)
            finally:
                f.seek(0)
                f.truncate()
                f.write(str(time.time()))
                f.flush()
    return begrens


@med_pause
def hent(url):
    stopp = stoppfil()
    if stopp.exists():
        raise ValueError(f"STOPP: kontroller tilgang og vent før ny runde ({stopp})")
    try:
        with urllib.request.urlopen(url, timeout=45) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429, 503):
            stopp.write_text(f"HTTP {e.code}\n", encoding="utf-8")
        raise ValueError(f"{status(e.code)} HTTP {e.code}") from None
    except (OSError, urllib.error.URLError):
        raise ValueError("NETWORK_ERROR") from None


def stoppfil():
    mappe = Path.home() / ".norsk-slektsforskning"
    mappe.mkdir(mode=0o700, exist_ok=True)
    return mappe / "STOPP"


def bildeurl(html):
    if re.search(r"sperret bilde|blocked image|bildet er sperret|restricted access", html, re.I):
        stoppfil().write_text("RESTRICTED\n", encoding="utf-8")
        raise ValueError("RESTRICTED i valgt visning")
    treff = re.search(r'media\.digitalarkivet\.no/image/[0-9a-f-]+', html)
    if not treff:
        raise ValueError("UNKNOWN ingen bildelenke")
    return "https://" + treff.group()


def ny_url(manifest, i, bredde):
    if i < 0 or i >= len(manifest["images"]) or bredde < 1:
        raise ValueError("Ugyldig indeks eller bredde")
    url = manifest["images"][i]
    if not re.fullmatch(r"https://nye\.digitalarkivet\.no/api/media-file/image/[0-9a-f-]+", url):
        raise ValueError("Uventet bildevert eller fil-ID")
    return f"{url}/full/{bredde},/0/default.jpg"


def logg_bilde(url, modus, nummer, sha, kilde=None):
    """Én rad per lagret bilde, uten filsti, rå URL eller manifestinnhold."""
    import datetime
    import fcntl

    sti = os.environ.get("SLEKT_HENTELOGG")
    if not sti:
        mappe = Path.home() / ".norsk-slektsforskning"
        mappe.mkdir(mode=0o700, exist_ok=True)
        sti = mappe / "henting.jsonl"
    rad = dict(tid=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               visning=modus, bildenummer=nummer, sha256=sha,
               fil_id=url.split("/image/")[1].split("/")[0])
    if modus != "ny":
        rad["kilde"] = kilde
    with os.fdopen(os.open(sti, os.O_APPEND | os.O_CREAT | os.O_WRONLY |
                           os.O_NOFOLLOW, 0o600), "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(rad) + "\n")


def lagre(data, fil, modus, forrige=None):
    if not data.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")) and not (
            data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
        raise ValueError("UNKNOWN uventet filformat")
    with tempfile.TemporaryDirectory(dir=fil.parent) as tmp:
        rå = Path(tmp) / "bilde"
        rå.write_bytes(data)
        ut = Path(tmp) / "side.jpg"
        if modus == "ny":
            if not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
                raise ValueError("UNKNOWN ufullstendig JPEG")
            ut = rå
        else:
            cmd = ["sips", "-s", "format", "jpeg"]
            if modus == "liten":
                cmd.extend(["-Z", "1800"])
            subprocess.run([*cmd, rå, "--out", ut], check=True, capture_output=True)
        if forrige and forrige.is_file() and forrige.read_bytes() == ut.read_bytes():
            raise ValueError("DUPLICATE to identiske bilder, kontroller mulig plassholder")
        sha = hashlib.sha256(ut.read_bytes()).hexdigest()
        os.replace(ut, fil)
        return sha


def med_cache(hent_bilde):
    """Valgfri prosjektcache for nummererte sider. Egen nøkkel per visning."""
    import fcntl
    from functools import wraps

    @wraps(hent_bilde)
    def les(modus, kilde, nummer, ut, bredde=None, forrige=None):
        rot = os.environ.get("SLEKT_KILDECACHE")
        if not rot or modus not in ("full", "liten"):
            return hent_bilde(modus, kilde, nummer, ut, bredde, forrige)
        if not kilde.isdecimal() or int(nummer) < 1:
            raise ValueError("Ugyldig kilde eller nummer")
        mappe = Path(rot).resolve()
        mappe.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Bevar eksisterende da-KILDE-BILDE.jpg i prosjektet.
        navn = f"da-{kilde}-{int(nummer)}" + ("-liten" if modus == "liten" else "")
        fil = mappe / (navn + ".jpg")
        meta = fil.with_suffix(".json")
        with (mappe / ("." + navn + ".lock")).open("a") as laas:
            fcntl.flock(laas, fcntl.LOCK_EX)
            if fil.is_symlink() or meta.is_symlink() or Path(ut).resolve() == meta:
                raise ValueError("Ugyldig cachefil")
            if fil.exists():
                data = fil.read_bytes()
                sha = hashlib.sha256(data).hexdigest()
                if not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
                    raise ValueError("Ufullstendig JPEG i kildecache")
                rad = json.loads(meta.read_text()) if meta.exists() else {
                    "sha256": sha, "fil_id": None, "visning": modus,
                    "indeks": int(nummer)-1, "bildenummer": int(nummer)}
                if (rad.get("visning") != modus or rad.get("bildenummer") != int(nummer)
                        or rad.get("sha256") != sha):
                    raise ValueError("Feil kontrollsum i kildecache")
                if forrige and Path(forrige).is_file() and Path(forrige).read_bytes() == data:
                    raise ValueError("DUPLICATE to identiske bilder")
                if not meta.exists():
                    meta.write_text(json.dumps(rad))
                if Path(ut).resolve() != fil:
                    with tempfile.TemporaryDirectory(dir=Path(ut).parent) as tmp:
                        kopi = Path(tmp) / "kopi"
                        kopi.write_bytes(data)
                        os.replace(kopi, ut)
                print(json.dumps(dict(rad, status="CACHE – kontroller innholdet visuelt")))
                return rad
            if meta.exists():
                raise ValueError("Bilde mangler i kildecache")
            if modus == "liten" and Path(ut).is_file() and Path(ut).stat().st_size:
                raise ValueError("Eksisterende liten kopi uten cache. Kontroller og flytt den først.")
            sha, fil_id = hent_bilde(modus, kilde, nummer, ut, bredde, forrige)
            rad = dict(sha256=sha, fil_id=fil_id, visning=modus,
                       bildenummer=int(nummer), indeks=int(nummer)-1)
            if Path(ut).resolve() != fil:
                with tempfile.TemporaryDirectory(dir=mappe) as tmp:
                    kopi = Path(tmp) / "kopi"
                    kopi.write_bytes(Path(ut).read_bytes())
                    os.replace(kopi, fil)
            meta.write_text(json.dumps(rad))
            return rad

    return les


@med_cache
def main(modus, kilde, nummer, ut, bredde=None, forrige=None):
    n = int(nummer)
    if modus == "ny":
        url = ny_url(json.loads(Path(kilde).read_text(encoding="utf-8")), n, int(bredde))
    elif modus in ("full", "liten") and kilde.isdecimal() and n > 0:
        side = hent(f"https://media.digitalarkivet.no/view/{kilde}/{n}")
        url = bildeurl(side.decode("utf-8", "replace"))
    else:
        raise ValueError("Ugyldig kilde eller nummer")
    sha = lagre(hent(url), Path(ut), modus, Path(forrige) if forrige else None)
    logg_bilde(url, modus, n + 1 if modus == "ny" else n, sha, kilde)
    print(json.dumps({"visning": modus, "indeks": n if modus == "ny" else n - 1,
                      "bildenummer": n + 1 if modus == "ny" else n,
                      "fil_id": url.split("/image/")[1].split("/")[0],
                      "sha256": sha, "status": "HENTET – kontroller innholdet visuelt"}))
    return sha, url.split("/image/")[1].split("/")[0]


@contextmanager
def bildeko():
    """Del kø mellom prosesser og worktrees. OS frigjør låsen også ved krasj."""
    import fcntl
    mappe = Path.home() / ".norsk-slektsforskning"
    mappe.mkdir(mode=0o700, exist_ok=True)
    with (mappe / "bilde.lock").open("a") as laas:
        fcntl.flock(laas, fcntl.LOCK_EX)
        yield


if __name__ == "__main__":
    try:
        with bildeko():
            main(*sys.argv[1:])
    except (KeyError, TypeError, OSError, subprocess.CalledProcessError, ValueError) as e:
        sys.exit(f"Stopp ved {sys.argv[1:2]} nummer {sys.argv[3:4]}: {e}")
