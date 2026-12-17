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
                   belastning på abonnement). Transkripsjoner har ikke pris: vises som «–».
Mange runder med stor kontekst gir høye cache_read-tall uten at agenten har lest mye nytt.
"""
import argparse, json, os, sys


def les(fil):
    if fil.endswith(".jsonl"):
        s = {"input": 0, "cache_creation": 0, "cache_read": 0, "output": 0, "runder": 0, "listepris_usd": None, "modeller": set()}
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
        s["modeller"] = ",".join(sorted(s["modeller"]))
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
    for f in x.filer:
        s = les(f)
        nye = s["input"] + s["cache_creation"]
        navn = os.path.basename(f).rsplit(".", 1)[0]
        b = next((v for k, v in budsjett.items() if k in navn), None)
        status = "–" if b is None else ("ok" if nye <= b else f"over ({nye - b:+})")
        over += status.startswith("over")
        pris = "–" if s["listepris_usd"] is None else f"{s['listepris_usd']:.3f}"
        print(f"| {navn} | {s['modeller']} | {s['runder']} | {s['input']} | {s['cache_creation']} | {s['cache_read']} | {s['output']} | {nye} | {pris} | {status} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
