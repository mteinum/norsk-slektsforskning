"""Test grupper av håndskriftbilder i Codex, Claude Code og Ollama. Tørrkjøring er standard."""
import argparse
import base64
import json
import os
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter

import gotisk
import lokal

LOKALE = ("gemma4:12b", "qwen3.5:4b")


def modeller():
    root = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    fil = root / "models_cache.json"
    if not fil.is_file():
        return []
    cache = json.loads(fil.read_text())
    return [m["slug"] for m in cache["models"] if m["visibility"] == "list"
            and m["slug"].startswith("gpt-") and "image" in m["input_modalities"]]


def instruks(n):
    if n == 1:
        return gotisk.DIREKTE + "\nSkriv av bildet. Ikke bruk verktøy."
    return (gotisk.DIREKTE + f"\nSkriv av hvert av de {n} vedlagte bildene separat i "
            "vedlagt rekkefølge. Ikke bruk verktøy. Ingen forklaringer. "
            f"Svar bare med en gyldig JSON-liste med {n} strenger, én per bilde. "
            "Bruk tom streng for et uleselig bilde.")


def avskrifter(tekst, n):
    svar = tekst.strip()
    if n == 1:
        return [svar]
    if svar.startswith("```"):
        svar = svar.split("\n", 1)[1].removesuffix("```").strip()
    rader = json.loads(svar)
    if (not isinstance(rader, list) or len(rader) != n
            or not all(isinstance(r, str) for r in rader)):
        raise ValueError("Uventet antall avskrifter eller ugyldig format")
    return rader


def kall(modell, bilder):
    if modell in LOKALE:
        lokal.sjekk(modell)
        melding = {"role": "user", "content": instruks(len(bilder)),
                   "images": [base64.b64encode(b).decode() for b in bilder]}
        r = lokal.api("chat", dict(model=modell, messages=[melding], think=False,
                      stream=False, keep_alive=0, options=dict(seed=42, temperature=0,
                      num_ctx=16384, num_predict=2048)))
        return {"modell": modell, "svar": r["message"]["content"],
                "sekunder": round(r["sekunder"], 2), "bruk": {
                k: r.get(k) for k in ("prompt_eval_count", "eval_count", "done_reason")}}
    # Bruk CLI-innloggingen uten nøkler fra miljøet. Ingen prosjektfiler.
    env = os.environ.copy()
    for k in ("PWD", "OLDPWD", "INIT_CWD", "CODEX_THREAD_ID", "CLAUDE_PROJECT_DIR",
              "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        env.pop(k, None)
    prompt = instruks(len(bilder))
    with tempfile.TemporaryDirectory(prefix="les-") as cwd:
        if modell == "opus":
            cmd = ["claude", "-p", "--model", "claude-opus-5-6", "--effort", "medium",
                   "--restricted", "--strict-mcp-config", "--disable-slash-commands",
                   "--tools", "", "--no-session-persistence", "--max-budget-usd", "1",
                   "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
            data = [{"type": "image", "source": {"type": "base64", "media_type": "image/png",
                     "data": base64.b64encode(b).decode()}} for b in bilder]
            data.append({"type": "text", "text": prompt})
            stdin = json.dumps({"type": "user", "message": {"role": "user",
                               "content": data}}) + "\n"
        else:
            cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check",
                   "--sandbox", "read-only", "--ignore-user-config", "--no-subagents",
                   "--disable", "shell_tool", "-c", 'web_search="disabled"',
                   "-c", 'model_reasoning_effort="medium"', "--model", modell,
                   "--json", "--output-last-message", "svar.txt"]
            for i, b in enumerate(bilder, 1):
                navn = f"bilde-{i:02}.png"
                Path(cwd, navn).write_bytes(b)
                cmd.extend(["--image", navn])
            cmd.append("-")
            stdin = prompt
        start = perf_counter()
        p = subprocess.run(cmd, text=True, input=stdin, cwd=cwd, env=env,
                           capture_output=True, timeout=360)
        sek = round(perf_counter()-start, 2)
        if p.returncode:
            if modell == "opus" and not p.stderr.strip():
                errors = [ev.get("result", ev.get("subtype")) for ev in
                          map(json.loads, p.stdout.splitlines()) if ev.get("type") == "result"]
                raise RuntimeError(str(errors)[:350])
            raise RuntimeError((p.stderr[-450:] or p.stdout[-450:]).strip())
        if modell == "opus":
            r = next(ev for ev in map(json.loads, p.stdout.splitlines()) if ev.get("type") == "result")
            if r.get("is_error") or r.get("subtype") != "success":
                raise RuntimeError(f"Claude Code stoppet med {r.get('subtype')}")
            svar = r["result"]
            bruk = r.get("modelUsage", {})
        else:
            bruk = []
            for linje in p.stdout.splitlines():
                event = json.loads(linje)
                if event.get("type") == "turn.completed":
                    bruk.append(event.get("usage"))
                if event.get("type") == "item.started" and event.get("item", {}).get(
                        "type") in ("command_execution", "mcp_tool_call", "web_search"):
                    raise RuntimeError("Verktøy ble brukt under lesing")
            svar = Path(cwd, "svar.txt").read_text()
        return {"modell": modell, "svar": svar, "sekunder": sek, "bruk": bruk}


def resultat(saker, data):
    svar = avskrifter(data["svar"], len(saker))
    rader = [gotisk.vurder(f, navn, dato, s) for (_, _, f, navn, dato), s in zip(saker, svar)]
    feil, tegn, treff, navn, dato, antall = map(sum, zip(*rader))
    print(data["modell"], f"tegnfeil {feil}/{tegn} ({feil/tegn:.1%})",
          f"fornavn {treff}/{navn}", f"datouttrykk {dato}/{antall}",
          f"eksakt {sum(r[0] == 0 for r in rader)}/{len(saker)}", data["sekunder"], "s",
          list(data["bruk"]) if data["modell"] == "opus" else "", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf", type=Path)
    p.add_argument("mappe", type=Path)
    p.add_argument("--modell", nargs="+", choices=["opus", *modeller(), *LOKALE], required=True)
    p.add_argument("--del", dest="gruppe", choices=["tekst", "felt", "begge", "enkelt"],
                   default="begge", help="Begge bildegruppene eller bare én prøve. Enkelt er lysbilde 19.")
    p.add_argument("--kjor", action="store_true",
                   help="Send utsnitt fra kursheftet til valgte modeller. Skymodeller bruker kvote.")
    valg = p.parse_args()
    store = gotisk.testsett(valg.pdf)
    grupper = {"tekst": store, "felt": list(gotisk.enkeltfelt(store)),
               "enkelt": [rad for rad in store if rad[0] == "19"]}
    feil = 0
    for deltest, saker in grupper.items():
        if valg.gruppe != deltest and not (valg.gruppe == "begge" and deltest != "enkelt"):
            continue
        for modell in valg.modell:
            sti = valg.mappe / f"{modell}-{deltest}.json"
            print(deltest, modell, len(saker), "bilder", flush=True)
            if sti.is_file():
                data = json.loads(sti.read_text())
            elif valg.kjor:
                valg.mappe.mkdir(mode=0o700, parents=True, exist_ok=True)
                data = kall(modell, [s[1] for s in saker])
                with sti.open("x") as fil:
                    json.dump(data, fil, ensure_ascii=False, indent=2)
            else:
                print("Tørrkjøring")
                continue
            try:
                if data["modell"] != modell:
                    raise ValueError("Lagret svar er fra en annen modell")
                resultat(saker, data)
            except ValueError as e:
                print("Ikke målbart", e)
                feil += 1
    if feil:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
