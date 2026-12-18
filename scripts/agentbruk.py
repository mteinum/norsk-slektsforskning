#!/usr/bin/env python3
"""Mål tokenbruken til agentoppdrag.

  agentbruk.py FIL [FIL ...]      FIL = JSON fra `claude -p --output-format json`, eller en
                                   transkripsjon (*.jsonl) fra ~/.claude/projects/…/agent-*.jsonl
  --budsjett paleographer=30000   sammenlign nye inn-tokens (input + cache creation) med budsjett

Skiller:
  input            ikke-cachede inn-tokens
  cache_creation   tokens skrevet til prompt-cachen (ny kontekst)
  cache_read       tokens lest fra cachen (samme kontekst sendt på nytt hver runde)
  output           ut-tokens
  nye_inn          input + cache_creation (det som faktisk var nytt innhold)
  listepris_usd    `total_cost_usd` fra Claude Code (listepris; ikke nødvendigvis din faktiske
                   belastning på abonnement). For transkripsjoner beregnes et estimat fra PRISER
                   (USD per million tokens, cache creation regnet som 1-times skriving = 2 × input),
                   merket «≈». Ukjent modell gir «–».
Transkripsjoner kjennes igjen på innholdet (én JSON per linje), uansett filendelse (.jsonl, .output).
Mange runder med stor kontekst gir høye cache_read-tall uten at agenten har lest mye nytt.
"""
import argparse, json, os, sys

# Listepriser USD per million tokens: (input, cache creation 1 t, cache read, output). Kilde: claude-api-skillens
# modelltabell (des. 2026). Oppdater ved prisendring.
PRISER = {
    "claude-opus-5-5": (4.0, 8.0, 0.20, 20.0),
    "claude-sonnet-5-5": (2.0, 4.0, 0.10, 10.0),
    "claude-haiku-5-5": (0.10, 0.20, 0.01, 0.50),
}


def estimat(per_modell):
    """Sum av listepris for {modell: {input, cache_creation, cache_read, output}}; None hvis ukjent modell."""
    sum_ = 0.0
    for m, u in per_modell.items():
        p = next((v for k, v in PRISER.items() if m.startswith(k)), None)
        if p is None:
            return None
        sum_ += (u["input"] * p[0] + u["cache_creation"] * p[1] + u["cache_read"] * p[2] + u["output"] * p[3]) / 1e6
    return sum_


def _er_jsonl(fil):
    if fil.endswith(".jsonl"):
        return True
    with open(fil, encoding="utf-8") as f:
        første = f.readline()
        return bool(første.strip()) and bool(f.readline().strip()) and første.lstrip().startswith("{")


def les(fil):
    if _er_jsonl(fil):
        s = {"input": 0, "cache_creation": 0, "cache_read": 0, "output": 0, "runder": 0, "listepris_usd": None, "modeller": set()}
        per = {}
        sett = set()   # samme svar (message.id) kan stå i flere linjer, én per innholdsblokk
        for linje in open(fil, encoding="utf-8"):
            try:
                d = json.loads(linje)
            except json.JSONDecodeError:
                continue
            m = d.get("message") or {}
            u = m.get("usage") if isinstance(m, dict) else None
            if not u or m.get("id") in sett:
                continue
            sett.add(m.get("id"))
            s["runder"] += 1
            s["input"] += u.get("input_tokens", 0)
            s["cache_creation"] += u.get("cache_creation_input_tokens", 0)
            s["cache_read"] += u.get("cache_read_input_tokens", 0)
            s["output"] += u.get("output_tokens", 0)
            if m.get("model"):
                s["modeller"].add(m["model"])
                pm = per.setdefault(m["model"], {"input": 0, "cache_creation": 0, "cache_read": 0, "output": 0})
                for k, uk in (("input", "input_tokens"), ("cache_creation", "cache_creation_input_tokens"),
                              ("cache_read", "cache_read_input_tokens"), ("output", "output_tokens")):
                    pm[k] += u.get(uk, 0)
        s["modeller"] = ",".join(sorted(s["modeller"]))
        s["estimat_usd"] = estimat(per) if per else None
        return s
    d = json.load(open(fil, encoding="utf-8"))
    u = d.get("usage", {})
    return {"input": u.get("input_tokens", 0), "cache_creation": u.get("cache_creation_input_tokens", 0),
            "cache_read": u.get("cache_read_input_tokens", 0), "output": u.get("output_tokens", 0),
            "runder": d.get("num_turns"), "listepris_usd": d.get("total_cost_usd"),
            "modeller": ",".join(d.get("modelUsage", {}))}


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("filer", nargs="+")
    a.add_argument("--budsjett", action="append", default=[], metavar="NAVN=TOKENS")
    x = a.parse_args(argv)
    budsjett = dict((k, int(v)) for k, v in (b.split("=", 1) for b in x.budsjett))
    print("| Fil | Modell | Runder | input | cache_creation | cache_read | output | nye_inn | listepris USD | budsjett |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    over = 0
    total = 0.0
    for f in x.filer:
        s = les(f)
        nye = s["input"] + s["cache_creation"]
        navn = os.path.basename(f).rsplit(".", 1)[0]
        b = next((v for k, v in budsjett.items() if k in navn), None)
        status = "–" if b is None else ("ok" if nye <= b else f"over ({nye - b:+})")
        over += status.startswith("over")
        if s["listepris_usd"] is not None:
            pris = f"{s['listepris_usd']:.3f}"; total += s["listepris_usd"]
        elif s.get("estimat_usd") is not None:
            pris = f"≈{s['estimat_usd']:.2f}"; total += s["estimat_usd"]
        else:
            pris = "–"
        print(f"| {navn} | {s['modeller']} | {s['runder']} | {s['input']} | {s['cache_creation']} | {s['cache_read']} | {s['output']} | {nye} | {pris} | {status} |")
    print(f"| **Sum** | | | | | | | | **≈{total:.2f}** | |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
