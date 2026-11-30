"""Domanda, risposta attesa e risposta data, SENZA il voto del giudice: da far leggere al senior."""

import json
from pathlib import Path

CASI = ("d01", "d02", "d05", "d07", "d08")

golden = {}
for riga in Path("eval/golden.jsonl").read_text(encoding="utf-8").splitlines():
    if riga.strip():
        caso = json.loads(riga)
        golden[caso["id"]] = caso

risultati = json.loads(Path("eval/results/v1.json").read_text(encoding="utf-8"))
uscita = []
for d in risultati["dettagli"]:
    if d["id"] in CASI:
        uscita.append(f"[{d['id']}] DOMANDA: {golden[d['id']]['domanda']}")
        uscita.append(f"ATTESA: {golden[d['id']]['risposta_attesa']}")
        uscita.append(f"DATA:   {d['risposta']}\n")

Path("per_senior.txt").write_text("\n".join(uscita), encoding="utf-8")
print("Scritto per_senior.txt")
