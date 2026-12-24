"""Lite forsøk med forhåndsinstallerte modeller på lokal Ollama. Ingen skyreserve."""
import http.client
import json
from pathlib import Path
from time import perf_counter

HER = Path(__file__).resolve().parent
TEKST = "qwen3.5:4b"
SOK = "qwen3-embedding:0.6b"


def les(fil):
    return json.loads((HER / fil).read_text(encoding="utf-8"))


def api(sti, data=None):
    # Direkte til loopback uten proxy eller omdirigering.
    klient = http.client.HTTPConnection("127.0.0.1", 11434, timeout=150)
    try:
        start = perf_counter()
        if data is None:
            klient.request("GET", "/api/" + sti)
        else:
            klient.request("POST", "/api/" + sti, json.dumps(data).encode(),
                           {"Content-Type": "application/json"})
        svar = klient.getresponse()
        resultat = json.loads(svar.read())
        if svar.status != 200 or "error" in resultat:
            raise RuntimeError(resultat.get("error", svar.status))
        resultat["sekunder"] = round(perf_counter() - start, 4)
        return resultat
    finally:
        klient.close()


def sjekk(navn):
    modeller = api("tags")["models"]
    m = next((m for m in modeller if m["name"] == navn), None)
    if not m or m.get("remote_host") or m.get("remote_model") or not m.get("size"):
        raise SystemExit(f"Forventer lokal modell {navn}")
    info = api("show", {"model": navn})
    if info.get("remote_host") or info.get("remote_model"):
        raise SystemExit("Avbrutt ved ekstern modell")
    print(navn, m["digest"][:12], m["size"], api("version")["version"], flush=True)
