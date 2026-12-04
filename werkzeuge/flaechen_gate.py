"""Gate-Pruefer fuer gebaute Flaechen (GLB aus flaechen_bauer.py oder einem anderen Bauer).

Prueft das Netz gegen die Eingabeflaechen und das DGM. Jede Pruefung meldet Messwert,
Grenze und bestanden ja/nein. Exit-Code 0 nur, wenn alle bestehen.

| Gate       | Messgroesse                                                        | Grenze      |
|------------|--------------------------------------------------------------------|-------------|
| hoehe      | Netzhoehe minus (DGM + versatz_m), an Ecken, Kantenmitten,         | 0,05 m      |
|            | Schwerpunkten aller Oberflaechendreiecke, Betrag, Maximum          |             |
| stufe      | offene Kanten im Inneren der Flaechen (nach Verschweissen aller    | 0 m         |
|            | Netze auf 1 mm): Laenge; dazu groesste Hoehendifferenz dort        |             |
| rand       | offene Kanten am Aussenrand: Hoehe minus DGM                        | -0,10 bis   |
|            |                                                                    | +0,02 m     |
| anschluss  | offene Kanten auf dem Paketrahmen (--rahmen): Betrag Hoehe minus   | 0,02 m      |
|            | (DGM + versatz_m der dort endenden Flaeche); diese Kanten zaehlen   |             |
|            | nicht beim Gate rand                                               |             |
| abdeckung  | je Flaeche: Dreiecksflaeche (Draufsicht) gegen Polygonflaeche,     | 0,1 %       |
|            | relativ; Dreiecke ausserhalb des Polygons (Schwerpunkt)            | 0           |
| schicht    | Ueberlappung der Eingabeflaechen (Summe minus Vereinigung)         | 0,01 m2     |
| loch       | Loecher in der Vereinigung bis 40 m2 und Spalte (Schliessen 5 cm)  | 0 / 0,01 m2 |

Grenzen: Hoehe 0,05 m und Stufe 0,02 m nach musterstelle goal G5 und G10 (Repo
beamng-umbau), Loch 0 bis 40 m2 nach dem Loch-Gate des Bau-Skills.

Aufruf
  python werkzeuge/flaechen_gate.py aus.glb flaechen.geojson dgm.npz [--glaetten 0]
         [--rahmen E0 N0 E1 N1] [--json bericht.json]
--glaetten muss dem Bauaufruf entsprechen, wenn gegen das geglaettete DGM gemessen
werden soll; die Grenze gilt dann gegen das geglaettete Raster, das Rohraster wird
zusaetzlich gemessen und gemeldet (hoehe_roh).
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gltf_einfach  # noqa: E402
from flaechen_bauer import Dgm, flaechen_laden  # noqa: E402

HOEHE_MAX = 0.05
STUFE_MAX = 0.02
RAND_UNTEN = -0.10
RAND_OBEN = 0.02
ANSCHLUSS_MAX = 0.02
ABDECKUNG_REL = 0.001
SCHICHT_MAX_M2 = 0.01
LOCH_MAX_M2 = 40.0
SPALT_M = 0.05
SPALT_MAX_M2 = 0.01
SCHWEISS = 3          # Nachkommastellen (1 mm) fuer das Verschweissen
RAND_TOL = 0.01       # m, Kante gilt als auf dem Aussenrand


def _oben(punkte, tri):
    """Dreiecke mit Normalen nach oben (Oberflaeche), Waende fallen heraus."""
    a, b, c = punkte[tri[:, 0]], punkte[tri[:, 1]], punkte[tri[:, 2]]
    n = np.cross(b - a, c - a)
    laenge = np.linalg.norm(n, axis=1)
    return n[:, 2] > 0.5 * np.maximum(laenge, 1e-15)


def pruefen(glb, flaechen_pfad, dgm_pfad, glaetten=0.0, rahmen=None):
    netze, _ = gltf_einfach.lesen(glb)
    flaechen = {f["id"]: f for f in flaechen_laden(flaechen_pfad)}
    dgm_roh = Dgm.laden(dgm_pfad)
    dgm = dgm_roh.geglaettet(glaetten)
    ergebnis = {}

    def gate(name, wert, grenze, ok, **mehr):
        ergebnis[name] = dict(wert=wert, grenze=grenze, bestanden=bool(ok), **mehr)

    # ---- hoehe und abdeckung je Flaeche
    max_d, max_d_roh, max_d_id, n_mess = 0.0, 0.0, None, 0
    abdeckung, fehlend = {}, []
    for n in netze:
        f = flaechen.get(n["name"])
        if f is None:
            fehlend.append(n["name"])
            continue
        p, t = n["punkte"], n["dreiecke"]
        t = t[_oben(p, t)]
        a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
        mess = np.vstack([p[np.unique(t)], (a + b) / 2, (b + c) / 2, (c + a) / 2, (a + b + c) / 3])
        soll = dgm.hoehe(mess[:, 0], mess[:, 1]) + f["versatz"]
        d = np.abs(mess[:, 2] - soll)
        d_roh = np.abs(mess[:, 2] - dgm_roh.hoehe(mess[:, 0], mess[:, 1]) - f["versatz"])
        n_mess += len(mess)
        if np.nanmax(d) > max_d:
            max_d, max_d_id = float(np.nanmax(d)), n["name"]
        max_d_roh = max(max_d_roh, float(np.nanmax(d_roh)))
        if np.isnan(d).any():
            max_d, max_d_id = float("inf"), n["name"] + " (ausserhalb DGM)"
        u, v = (b - a)[:, :2], (c - a)[:, :2]
        flaeche_netz = 0.5 * np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]).sum()
        rel = abs(flaeche_netz - f["geo"].area) / f["geo"].area
        schwer = (a + b + c) / 3
        geo_b = f["geo"].buffer(1e-3)
        shapely.prepare(geo_b)
        aussen = int((~shapely.contains_xy(geo_b, schwer[:, 0], schwer[:, 1])).sum())
        abdeckung[n["name"]] = (rel, aussen)
    fehlt_netz = sorted(set(flaechen) - {n["name"] for n in netze})
    gate("hoehe", round(max_d, 4), HOEHE_MAX, max_d <= HOEHE_MAX, flaeche=max_d_id,
         messpunkte=n_mess, hoehe_roh=round(max_d_roh, 4))
    schlecht = {k: v for k, v in abdeckung.items() if v[0] > ABDECKUNG_REL or v[1] > 0}
    gate("abdeckung", round(max([v[0] for v in abdeckung.values()] or [0.0]), 6), ABDECKUNG_REL,
         not schlecht and not fehlend and not fehlt_netz,
         dreiecke_ausserhalb=sum(v[1] for v in abdeckung.values()),
         flaechen_schlecht=sorted(schlecht), netz_ohne_flaeche=fehlend, flaeche_ohne_netz=fehlt_netz)

    # ---- offene Kanten nach Verschweissen aller Netze
    pts = np.vstack([n["punkte"] for n in netze])
    tri, off = [], 0
    for n in netze:
        tri.append(n["dreiecke"] + off)
        off += len(n["punkte"])
    tri = np.vstack(tri)
    uniq, inv = np.unique(np.round(pts, SCHWEISS), axis=0, return_inverse=True)
    tri = inv.reshape(-1)[tri]
    kanten = np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    kanten = kanten[kanten[:, 0] != kanten[:, 1]]
    k_uniq, zahl = np.unique(kanten, axis=0, return_counts=True)
    offen = k_uniq[zahl == 1]
    a, b = uniq[offen[:, 0]], uniq[offen[:, 1]]
    mitte = (a + b) / 2
    laenge = np.hypot(*(b - a)[:, :2].T)

    vereinigt = unary_union([f["geo"] for f in flaechen.values()])
    rand = vereinigt.boundary
    shapely.prepare(rand)
    am_rand = shapely.dwithin(rand, shapely.points(mitte[:, :2]), RAND_TOL)
    senkrecht = laenge < 1e-6

    innen = ~am_rand & ~senkrecht
    dz_innen = 0.0
    if innen.any():
        # Hoehenunterschied zu offenen Kanten anderer Netze an derselben Stelle
        m = mitte[innen]
        schl = np.round(m[:, :2], SCHWEISS)
        order = np.lexsort((m[:, 2], schl[:, 1], schl[:, 0]))
        s, mz = schl[order], m[order, 2]
        gleich = np.all(s[1:] == s[:-1], axis=1)
        if gleich.any():
            dz_innen = float(np.max(np.abs(mz[1:] - mz[:-1])[gleich]))
    gate("stufe", round(float(laenge[innen].sum()), 3), 0.0, not innen.any(),
         offene_kanten=int(innen.sum()), groesste_hoehendifferenz=round(dz_innen, 4),
         hinweis="Grenze 0,02 m Hoehe: an einer Naht darf keine offene Kante bleiben")

    auf = np.zeros(len(mitte), dtype=bool)
    if rahmen:
        rl = shapely.box(*rahmen).boundary
        auf = shapely.dwithin(rl, shapely.points(mitte[:, :2]), RAND_TOL) & ~senkrecht

    r = am_rand & ~senkrecht & ~auf
    dr = np.zeros(0)
    if r.any():
        dr = np.concatenate([a[r][:, 2] - dgm.hoehe(a[r][:, 0], a[r][:, 1]),
                             b[r][:, 2] - dgm.hoehe(b[r][:, 0], b[r][:, 1])])
    zu_hoch = int((dr > RAND_OBEN).sum())
    zu_tief = int((dr < RAND_UNTEN).sum())
    gate("rand", [round(float(dr.min()), 4), round(float(dr.max()), 4)] if len(dr) else [0, 0],
         [RAND_UNTEN, RAND_OBEN], zu_hoch == 0 and zu_tief == 0, punkte_zu_hoch=zu_hoch, punkte_zu_tief=zu_tief)

    if rahmen:
        # Soll am Rahmen: DGM plus versatz der Flaeche, die dort endet (Nachbarpaket setzt fort)
        da = np.zeros(0)
        if auf.any():
            pa, pb = a[auf], b[auf]
            pm = shapely.points(mitte[auf][:, :2])
            beste = np.full(len(pa), np.inf)
            for f in flaechen.values():
                trifft = shapely.dwithin(f["geo"], pm, RAND_TOL)
                if not trifft.any():
                    continue
                d = np.maximum(np.abs(pa[:, 2] - dgm.hoehe(pa[:, 0], pa[:, 1]) - f["versatz"]),
                               np.abs(pb[:, 2] - dgm.hoehe(pb[:, 0], pb[:, 1]) - f["versatz"]))
                beste = np.where(trifft, np.minimum(beste, d), beste)
            da = beste
        wert = round(float(da.max()), 4) if len(da) else 0.0
        gate("anschluss", wert, ANSCHLUSS_MAX, wert <= ANSCHLUSS_MAX and auf.any(),
             kanten_auf_rahmen=int(auf.sum()), laenge_m=round(float(laenge[auf].sum()), 2))

    # ---- Eingabeflaechen: Schicht und Loch
    summe = sum(f["geo"].area for f in flaechen.values())
    ueber = summe - vereinigt.area
    gate("schicht", round(ueber, 4), SCHICHT_MAX_M2, ueber <= SCHICHT_MAX_M2)
    loecher = []
    for t in getattr(vereinigt, "geoms", [vereinigt]):
        for ring in t.interiors:
            fl = shapely.Polygon(ring).area
            if fl <= LOCH_MAX_M2:
                loecher.append(round(fl, 3))
    geschlossen = vereinigt.buffer(SPALT_M, join_style="mitre").buffer(-SPALT_M, join_style="mitre")
    spalt = geschlossen.difference(vereinigt).area
    gate("loch", len(loecher), 0, not loecher and spalt <= SPALT_MAX_M2,
         loecher_m2=loecher[:20], spalt_m2=round(spalt, 4), spalt_grenze_m2=SPALT_MAX_M2)

    alle_ok = all(v["bestanden"] for v in ergebnis.values())
    return alle_ok, ergebnis


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gate-Pruefer fuer gebaute Flaechen")
    ap.add_argument("glb")
    ap.add_argument("flaechen")
    ap.add_argument("dgm")
    ap.add_argument("--glaetten", type=float, default=0.0)
    ap.add_argument("--rahmen", type=float, nargs=4, metavar=("E0", "N0", "E1", "N1"))
    ap.add_argument("--json", help="Bericht als JSON schreiben")
    a = ap.parse_args(argv)
    ok, erg = pruefen(a.glb, a.flaechen, a.dgm, a.glaetten, a.rahmen)
    for name, v in erg.items():
        print("%-10s %-5s wert=%s grenze=%s" % (name, "OK" if v["bestanden"] else "ROT", v["wert"], v["grenze"]))
    print("GESAMT", "BESTANDEN" if ok else "NICHT BESTANDEN")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"bestanden": ok, "gates": erg}, f, ensure_ascii=False, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
