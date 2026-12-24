"""Sammenlign søk på de samme tekstbitene fra prosjektets metodebibliotek."""
from collections import Counter
from math import log
import re
from statistics import median
from time import perf_counter

from lokal import HER, SOK, api, les, sjekk


def biter(tekst):
    while len(tekst) > 1200:
        grense = tekst.rfind(" ", 900, 1201)
        if grense == -1:
            grense = 1200
        yield tekst[:grense]
        tekst = tekst[grense:].lstrip()
    if tekst:
        yield tekst


def vektorer(tekster):
    svar = api("embed", {"model": SOK, "input": tekster, "truncate": False,
                         "options": {"num_ctx": 2048}, "keep_alive": "2m"})
    if len(svar["embeddings"]) != len(tekster):
        raise ValueError("Ufullstendig svar")
    return svar["embeddings"]


def ordliste(tekst):
    return Counter(re.findall(r"\w+", tekst.casefold()))


def ranger(filer, poeng):
    beste = {}
    for fil, verdi in zip(filer, poeng):
        beste[fil] = max(beste.get(fil, float("-inf")), verdi)
    return sorted(beste, key=beste.get, reverse=True)


def main():
    sjekk(SOK)
    saker = les("sporsmal.json")
    docs = sorted((HER.parents[2] / "references").glob("*.md"))
    filer, tekster = zip(*[(p.stem, bit) for p in docs for bit in biter(p.read_text(encoding="utf-8"))])
    frekvens = [ordliste(t) for t in tekster]
    n = len(tekster)
    df = Counter(ordet for rad in frekvens for ordet in rad)
    lengde = [sum(r.values()) for r in frekvens]
    snitt = sum(lengde) / n

    def bm25(q):
        for rad, antall in zip(frekvens, lengde):
            yield sum(log(1 + (n - df[o] + .5) / (df[o] + .5))
                      * rad[o] * 2.5 / (rad[o] + 1.5 * (.25 + .75 * antall / snitt))
                      for o in ordliste(q) if o in rad)

    start = perf_counter()
    indeks = []
    for i in range(0, n, 8):
        indeks.extend(vektorer(tekster[i:i+8]))
    print(len(docs), "filer,", n, "biter, indeksering", round(perf_counter()-start, 3), "s", flush=True)
    tider, resultat, antall = [], [], []
    for q, maal in saker:
        start = perf_counter()
        instruks = "Instruct: Given a Norwegian genealogy question, retrieve relevant research guidelines."
        v, = vektorer([instruks + "\nQuery: " + q])
        sem = ranger(filer, [sum(x*y for x, y in zip(v, d)) for d in indeks])
        tider.append(perf_counter() - start)
        ordsok = ranger(filer, bm25(q))
        # Gjensidig rangfusjon på dokumentnivå, lik vekt.
        def rang(fil):
            return -sum(1 / (61 + liste.index(fil)) for liste in [ordsok, sem]), fil

        felles = sorted(set(filer), key=rang)
        antall.append(len(set(ordsok[:3] + sem[:3])))
        plass = [liste.index(maal)+1 for liste in (ordsok, sem, felles)]
        resultat.append(plass)
        print(maal, *plass)
    print("Median spørring inkl. vektorsøk", round(median(tider)*1000), "ms")
    for navn, kol in zip(("BM25", "Vektorer", "Kombinert"), zip(*resultat)):
        print(navn, "topp 1", kol.count(1), "topp 3", sum(p <= 3 for p in kol),
              "topp 6", sum(p <= 6 for p in kol), "av", len(kol))
    print("Topp 3 fra hver", sum(min(a, b) <= 3 for a, b, _ in resultat), "av", len(resultat),
          "snitt antall filer", sum(antall)/len(antall))


if __name__ == "__main__":
    main()
