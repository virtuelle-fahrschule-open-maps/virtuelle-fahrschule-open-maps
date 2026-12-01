#!/usr/bin/env python3
"""Prueft ein Datenpaket: Schema je Element, IDs im ganzen Paket eindeutig,
Verweise in bau.anschluesse existieren, Quellenzahl stimmt, Zaehlung je Status.

Aufruf:  python werkzeuge/paket_pruefen.py <ordner_oder_geojson> [...]
Ausgabe: Zaehlung und Liste der Fehler; Exit-Code 1 bei Fehlern.
Benoetigt: pip install jsonschema
"""
import json
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA = Path(__file__).resolve().parent.parent / "datenpaket" / "schema" / "element.schema.json"


def dateien(args):
    for a in args:
        p = Path(a)
        yield from sorted(p.rglob("*.geojson")) if p.is_dir() else [p]


def main(args):
    if not args:
        print(__doc__)
        return 2
    validator = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    fehler, ids, verweise, status = [], {}, [], Counter()
    for datei in dateien(args):
        sammlung = json.loads(datei.read_text(encoding="utf-8"))
        for nr, f in enumerate(sammlung.get("features", [])):
            p = f.get("properties", {})
            wo = f"{datei.name}[{nr}] {p.get('id', '?')}"
            for e in validator.iter_errors(p):
                fehler.append(f"{wo}: {'/'.join(map(str, e.path)) or 'Element'}: {e.message}")
            if f.get("geometry") is None:
                fehler.append(f"{wo}: keine Geometrie")
            if p.get("id") in ids:
                fehler.append(f"{wo}: ID doppelt (auch in {ids[p['id']]})")
            ids[p.get("id")] = datei.name
            if "quellen" in p and p.get("quellen_zahl") != len(p["quellen"]):
                fehler.append(f"{wo}: quellen_zahl {p.get('quellen_zahl')} != {len(p['quellen'])} Eintraege")
            for ziel in p.get("bau", {}).get("anschluesse", []):
                verweise.append((wo, ziel))
            status[p.get("status", "?")] += 1
    for wo, ziel in verweise:
        if ziel not in ids:
            fehler.append(f"{wo}: Anschluss auf unbekannte ID {ziel}")
    print("Elemente:", sum(status.values()), dict(status))
    for z in fehler:
        print("FEHLER", z)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
