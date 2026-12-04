"""Synthetisches Pruefbeispiel fuer flaechen_bauer.py und flaechen_gate.py.

Erfundene Lage und Hoehen (keine Messwerte): Kreisel mit Ring (Fahrbahn 6 m),
Bord (0,18 m) und Insel, vier Arme (7 m) bis zum Rahmen, am Ostarm Bord und
Gehweg (2,5 m). DGM 1 m mit 3 % und 1 % Gefaelle und einer Welle (Amplitude 0,8 m).

Aufruf
  python werkzeuge/beispiel_kreisel.py ZIELORDNER
schreibt ZIELORDNER/flaechen.geojson und ZIELORDNER/dgm.npz und gibt den Rahmen aus.
"""

import json
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Point, mapping

E0, N0 = 500000.0, 5500000.0      # Rahmen links unten (synthetisch)
GROESSE = 200.0                   # m
MITTE = (E0 + 100.0, N0 + 100.0)
R_AUSSEN, R_INNEN, BORD = 14.0, 8.0, 0.18
ARM_HALB = 3.5
GEHWEG_AB, GEHWEG_B = 20.0, 2.5


def dgm_raster():
    e = np.arange(0.0, GROESSE + 1.0, 1.0)
    n = np.arange(0.0, GROESSE + 1.0, 1.0)
    ee, nn = np.meshgrid(e, n)
    z = 150.0 + 0.03 * ee + 0.01 * nn + 0.8 * np.sin(ee / 25.0) * np.cos(nn / 30.0)
    return z, E0, N0, 1.0


def flaechen():
    cx, cy = MITTE
    aussen = Point(cx, cy).buffer(R_AUSSEN, quad_segs=32)
    innen = Point(cx, cy).buffer(R_INNEN, quad_segs=32)
    insel = Point(cx, cy).buffer(R_INNEN - BORD, quad_segs=32)
    liste = [
        ("FB001", "Fahrbahn", aussen.difference(innen)),
        ("BO001", "Bord", innen.difference(insel)),
        ("SO001", "Insel", insel),
    ]
    e1, n1 = E0 + GROESSE, N0 + GROESSE
    arme = {
        "FB002": shapely.box(cx, cy - ARM_HALB, e1, cy + ARM_HALB),   # Ost
        "FB003": shapely.box(cx - ARM_HALB, n1 - (n1 - cy), cx + ARM_HALB, n1),  # Nord
        "FB004": shapely.box(E0, cy - ARM_HALB, cx, cy + ARM_HALB),   # West
        "FB005": shapely.box(cx - ARM_HALB, N0, cx + ARM_HALB, cy),   # Sued
    }
    for fid, kiste in arme.items():
        liste.append((fid, "Fahrbahn", kiste.difference(aussen)))
    # Ostarm: Bord und Gehweg an der Nordseite
    x0 = cx + GEHWEG_AB
    liste.append(("BO002", "Bord", shapely.box(x0, cy + ARM_HALB, e1, cy + ARM_HALB + BORD)))
    liste.append(("GW001", "Gehweg", shapely.box(x0, cy + ARM_HALB + BORD, e1, cy + ARM_HALB + BORD + GEHWEG_B)))
    return liste


def schreiben(ziel):
    ziel = Path(ziel)
    ziel.mkdir(parents=True, exist_ok=True)
    z, e0, n0, zelle = dgm_raster()
    np.savez(ziel / "dgm.npz", z=z, e0=e0, n0=n0, zelle=zelle)
    fc = {
        "type": "FeatureCollection",
        "name": "flaechen (synthetisches Beispiel, keine echten Messwerte)",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::25832"}},
        "features": [
            {"type": "Feature", "geometry": mapping(g), "properties": {"id": fid, "art": art}}
            for fid, art, g in flaechen()
        ],
    }
    with open(ziel / "flaechen.geojson", "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=True)
    return ziel / "flaechen.geojson", ziel / "dgm.npz", (E0, N0, E0 + GROESSE, N0 + GROESSE)


if __name__ == "__main__":
    fl, dg, rahmen = schreiben(sys.argv[1])
    print(fl, dg, "rahmen", *rahmen)
