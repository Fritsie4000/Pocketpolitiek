"""Toetst of elke motie bij het juiste ministerie staat. Draait na elke verversing, zonder AI.

1. Hoort een motie bij een debat, dan moet haar ministerie daar aan tafel hebben gezeten (of bij de begroting horen).
2. Elke versie van dezelfde motie, ook een gewijzigde, moet dezelfde ministeries hebben als het debat.
3. Een debat over een Europese raad moet bij het ministerie van die raad staan.
Gaat er iets mis, dan stopt de verversing en blijven de vorige gegevens staan.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from archief import RAAD

DATA = Path(__file__).resolve().parent.parent / "data"
moties = json.loads((DATA / "moties.json").read_text(encoding="utf-8"))["stukken"]
debat = {x["n"]: x for x in json.loads((DATA / "archief.json").read_text(encoding="utf-8"))["stukken"] if x["s"] == "debat"}
fout, los = [], 0
for x in moties:
    d = debat.get(x.get("a"))
    if not d:
        los += 1
        continue
    van_motie, van_debat = {x["m"], *x.get("mo", [])}, {d["m"], *d.get("mo", [])}
    if not van_debat <= van_motie:
        fout.append((x["n"], x["m"], d["m"], d["t"][:80]))
    if x["mb"] == "debat" and x["m"] != d["m"]:
        fout.append((x["n"], x["m"], d["m"], d["t"][:80]))
for d in debat.values():
    for r, m in RAAD:
        if re.search(r, d["t"], re.I) and not {m, *(["Asiel en Migratie"] if "jbz" in r else [])} & {d["m"], *d.get("mo", [])}:  # de JBZ-raad gaat ook over asiel
            fout.append((d["n"], d["m"], m, d["t"][:80]))
print(f"{len(moties)} moties getoetst | {len(moties) - los} via hun debat | {los} zonder debat in de lijst | {len(fout)} fout")
for f in fout[:40]:
    print("  ", *f, sep=" | ")
sys.exit(1 if fout else 0)
