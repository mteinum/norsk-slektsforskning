"""Hent én valgt visning. En HTTP-status gjelder bare dette kallet."""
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


def hent(url):
    try:
        with urllib.request.urlopen(url, timeout=45) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise ValueError(f"{status(e.code)} HTTP {e.code}") from None
    except (OSError, urllib.error.URLError):
        raise ValueError("NETWORK_ERROR") from None


def bildeurl(html):
    if re.search(r"sperret bilde|blocked image|bildet er sperret|restricted access", html, re.I):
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


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (KeyError, TypeError, OSError, subprocess.CalledProcessError, ValueError) as e:
        sys.exit(f"Stopp ved {sys.argv[1:2]} nummer {sys.argv[3:4]}: {e}")
