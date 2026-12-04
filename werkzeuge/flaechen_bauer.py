"""Flaechen-Bauer: gemessene Flaechen (Polygone) und DGM zu einem stufenfreien glTF.

Eingabe
  - flaechen.geojson: Polygone in EPSG:25832, je Feature properties
      id (Pflicht, z. B. FB001), art (Fahrbahn, Bord, Gehweg, Insel, ...),
      optional versatz_m (Hoehe der Oberflaeche ueber DGM, Vorgabe je art siehe VERSATZ),
      optional oberflaeche (Materialklasse, Vorgabe je art siehe OBERFLAECHE).
  - DGM: .npz (Schluessel z, e0, n0, zelle; z[i_n, i_e]) oder XYZ-Text (E N H je Zeile,
    regelmaessiges Raster, wie das DGM1 aus Hessen).

Verfahren
  1. Naht-Knoten: jeder Eckpunkt einer Flaeche, der auf der Kante einer anderen liegt
     (Abstand unter 1 mm), wird in deren Kante eingefuegt. So haben Nachbarn an der
     Naht dieselben Punkte (keine T-Stellen).
  2. Dreiecke: jede Flaeche wird mit einem festen Raster (Vorgabe 1 m, global
     ausgerichtet) zerschnitten und je Zelle trianguliert (earcut). Gleiche Lage ergibt
     ueberall dieselben Punkte.
  3. Hoehe je Punkt: DGM bilinear (optional vorher Gauss-geglaettet) plus versatz_m.
     Gleiche Lage ergibt gleiche Hoehe, daher keine Stufe an Naehten gleicher Hoehe.
  4. Waende: wo zwei Flaechen mit verschiedenem versatz_m aneinanderstossen (Bord an
     Fahrbahn), senkrechte Wand von der unteren zur oberen Kante. Freie Kanten einer
     erhoehten Flaeche bekommen eine Schuerze bis SCHUERZE_M unter DGM.

Ausgabe: GLB (glTF 2.0), ein Netz je Flaeche (Name = id), Ursprung in scene.extras.
Pruefung danach mit flaechen_gate.py.

Aufruf
  python werkzeuge/flaechen_bauer.py flaechen.geojson dgm.npz aus.glb [--raster 1.0] [--glaetten 0]
         [--rahmen E0 N0 E1 N1]
"""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, shape
from shapely.geometry.polygon import orient
import mapbox_earcut

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gltf_einfach  # noqa: E402

VERSATZ = {"Bord": 0.12, "Gehweg": 0.12, "Insel": 0.12}
OBERFLAECHE = {"Fahrbahn": "asphalt", "Bord": "bord", "Gehweg": "pflaster", "Insel": "gras",
               "Parkflaeche": "asphalt", "Radweg": "asphalt"}
NAHT_TOL = 1e-3       # m, Eckpunkt gilt als auf der Kante
SCHUERZE_M = 0.05     # m, Schuerze reicht so weit unter DGM
WAND_MIN = 0.005      # m, kleinere Versatzunterschiede bekommen keine Wand
FLAECHE_MIN = 1e-9    # m2, kleinere Dreiecke werden verworfen


# ---------------------------------------------------------------- DGM

class Dgm:
    """Regelmaessiges Hoehenraster, Punkte bei (e0 + i*zelle, n0 + j*zelle), z[j, i]."""

    def __init__(self, z, e0, n0, zelle):
        self.z = np.asarray(z, dtype=np.float64)
        self.e0, self.n0, self.zelle = float(e0), float(n0), float(zelle)

    @classmethod
    def laden(cls, pfad):
        pfad = Path(pfad)
        if pfad.suffix.lower() == ".npz":
            d = np.load(pfad)
            return cls(d["z"], float(d["e0"]), float(d["n0"]), float(d["zelle"]))
        xyz = np.loadtxt(pfad, dtype=np.float64)
        es, ns = np.unique(xyz[:, 0]), np.unique(xyz[:, 1])
        zelle = float(np.min(np.diff(es)))
        if abs(float(np.min(np.diff(ns))) - zelle) > 1e-6:
            raise ValueError("XYZ-Raster nicht quadratisch")
        ni = int(round((es[-1] - es[0]) / zelle)) + 1
        nj = int(round((ns[-1] - ns[0]) / zelle)) + 1
        z = np.full((nj, ni), np.nan)
        i = np.rint((xyz[:, 0] - es[0]) / zelle).astype(int)
        j = np.rint((xyz[:, 1] - ns[0]) / zelle).astype(int)
        z[j, i] = xyz[:, 2]
        return cls(z, es[0], ns[0], zelle)

    def hoehe(self, e, n):
        """Bilinear; ausserhalb des Rasters NaN."""
        e = np.asarray(e, dtype=np.float64)
        n = np.asarray(n, dtype=np.float64)
        fi = (e - self.e0) / self.zelle
        fj = (n - self.n0) / self.zelle
        nj, ni = self.z.shape
        aussen = (fi < 0) | (fj < 0) | (fi > ni - 1) | (fj > nj - 1)
        i = np.clip(np.floor(fi).astype(int), 0, ni - 2)
        j = np.clip(np.floor(fj).astype(int), 0, nj - 2)
        u = np.clip(fi - i, 0.0, 1.0)
        v = np.clip(fj - j, 0.0, 1.0)
        z00 = self.z[j, i]
        z10 = self.z[j, i + 1]
        z01 = self.z[j + 1, i]
        z11 = self.z[j + 1, i + 1]
        h = (z00 * (1 - u) * (1 - v) + z10 * u * (1 - v) + z01 * (1 - u) * v + z11 * u * v)
        return np.where(aussen, np.nan, h)

    def geglaettet(self, sigma_m):
        """Gauss-Glaettung (getrennt in E und N, Rand gespiegelt)."""
        if sigma_m <= 0:
            return self
        s = sigma_m / self.zelle
        r = max(1, int(math.ceil(3 * s)))
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
        k /= k.sum()
        z = np.pad(self.z, r, mode="reflect")
        z = np.apply_along_axis(lambda a: np.convolve(a, k, mode="valid"), 1, z)
        z = np.apply_along_axis(lambda a: np.convolve(a, k, mode="valid"), 0, z)
        return Dgm(z, self.e0, self.n0, self.zelle)


# ---------------------------------------------------------------- Eingabe

def flaechen_laden(pfad):
    with open(pfad, encoding="utf-8-sig") as f:
        fc = json.load(f)
    flaechen, ids = [], set()
    for ft in fc["features"]:
        pr = ft.get("properties") or {}
        fid = pr.get("id")
        if not fid:
            raise ValueError("Flaeche ohne id")
        if fid in ids:
            raise ValueError("id doppelt: %s" % fid)
        ids.add(fid)
        geo = shape(ft["geometry"])
        if geo.has_z:
            geo = shapely.force_2d(geo)
        if not isinstance(geo, (Polygon, MultiPolygon)) or geo.is_empty:
            raise ValueError("%s: keine Polygonflaeche" % fid)
        if not geo.is_valid:
            raise ValueError("%s: ungueltige Flaeche (%s)" % (fid, shapely.is_valid_reason(geo)))
        art = pr.get("art", "Fahrbahn")
        flaechen.append({
            "id": fid,
            "art": art,
            "versatz": float(pr.get("versatz_m", VERSATZ.get(art, 0.0))),
            "oberflaeche": pr.get("oberflaeche", OBERFLAECHE.get(art, "asphalt")),
            "geo": geo,
        })
    return flaechen


def _teile(geo):
    return list(geo.geoms) if isinstance(geo, MultiPolygon) else [geo]


# ---------------------------------------------------------------- 1. Naht-Knoten

def _ring_ergaenzen(coords, baum, punkte, tol):
    coords = np.asarray(coords, dtype=np.float64)
    neu = [coords[0]]
    for a, b in zip(coords[:-1], coords[1:]):
        seg = LineString([a, b])
        kand = baum.query(seg.buffer(tol))
        d = b - a
        ll = float(d @ d)
        einf = []
        if ll > 0 and len(kand):
            p = punkte[kand]
            t = ((p - a) @ d) / ll
            fuss = a + np.outer(t, d)
            ab = np.hypot(*(p - fuss).T)
            lin = math.sqrt(ll)
            ok = (ab < tol) & (t * lin > tol) & ((1 - t) * lin > tol)
            for tt, pp in sorted(zip(t[ok], p[ok]), key=lambda x: x[0]):
                einf.append(pp)
        neu.extend(einf)
        neu.append(b)
    return neu


def naht_knoten(flaechen, tol=NAHT_TOL):
    """Fuegt Eckpunkte anderer Flaechen, die auf einer Kante liegen, in die Kante ein."""
    alle = []
    for f in flaechen:
        for t in _teile(f["geo"]):
            alle.append(np.asarray(t.exterior.coords)[:-1])
            for r in t.interiors:
                alle.append(np.asarray(r.coords)[:-1])
    punkte = np.unique(np.round(np.vstack(alle), 9), axis=0)
    baum = shapely.STRtree(shapely.points(punkte))
    eingefuegt = 0
    for f in flaechen:
        teile = []
        for t in _teile(f["geo"]):
            aussen = _ring_ergaenzen(t.exterior.coords, baum, punkte, tol)
            innen = [_ring_ergaenzen(r.coords, baum, punkte, tol) for r in t.interiors]
            eingefuegt += len(aussen) - len(t.exterior.coords)
            eingefuegt += sum(len(a) - len(r.coords) for a, r in zip(innen, t.interiors))
            teile.append(Polygon(aussen, innen))
        f["geo"] = teile[0] if len(teile) == 1 else MultiPolygon(teile)
    return eingefuegt


# ---------------------------------------------------------------- 2. Dreiecke

def _earcut(poly):
    poly = orient(poly, 1.0)
    ringe = [np.asarray(poly.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in poly.interiors]
    ringe = [r for r in ringe if len(r) >= 3]
    if not ringe:
        return np.zeros((0, 2)), np.zeros((0, 3), dtype=np.int64)
    pts = np.vstack(ringe)
    enden = np.cumsum([len(r) for r in ringe]).astype(np.uint32)
    tri = np.asarray(mapbox_earcut.triangulate_float64(pts, enden), dtype=np.int64).reshape(-1, 3)
    return pts, tri


def dreiecke(geo, raster):
    """Zerschneidet die Flaeche mit dem globalen Raster und trianguliert je Zelle.
    Gibt Liste von (punkte (k,2), dreiecke (m,3)) zurueck."""
    x0, y0, x1, y1 = geo.bounds
    i0, i1 = int(math.floor(x0 / raster)), int(math.ceil(x1 / raster))
    j0, j1 = int(math.floor(y0 / raster)), int(math.ceil(y1 / raster))
    ii, jj = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1))
    ii, jj = ii.ravel(), jj.ravel()
    kisten = shapely.box(ii * raster, jj * raster, (ii + 1) * raster, (jj + 1) * raster)
    shapely.prepare(geo)
    voll = shapely.contains(geo, kisten)
    teil = shapely.intersects(geo, kisten) & ~voll
    stuecke = []
    # volle Zellen: zwei Dreiecke
    if voll.any():
        a = np.stack([ii[voll] * raster, jj[voll] * raster], axis=1)
        p = np.concatenate([a, a + [raster, 0], a + [raster, raster], a + [0, raster]])
        n = len(a)
        k = np.arange(n)
        tri = np.concatenate([np.stack([k, k + n, k + 2 * n], 1), np.stack([k, k + 2 * n, k + 3 * n], 1)])
        stuecke.append((p, tri))
    for schnitt in shapely.intersection(geo, kisten[teil]):
        for g in getattr(schnitt, "geoms", [schnitt]):
            if isinstance(g, Polygon) and g.area > FLAECHE_MIN:
                stuecke.append(_earcut(g))
    return stuecke


def verschweissen(stuecke, nachkomma=6):
    """Fasst Stuecke zu einem Netz zusammen, gleiche Lage (auf 1e-6 m) = gleicher Punkt."""
    pts = np.vstack([p for p, _ in stuecke])
    tri, off = [], 0
    for p, t in stuecke:
        tri.append(t + off)
        off += len(p)
    tri = np.vstack(tri)
    schluessel = np.round(pts, nachkomma)
    uniq, inv = np.unique(schluessel, axis=0, return_inverse=True)
    tri = inv.reshape(-1)[tri]
    # entartete Dreiecke weg, Umlauf nach oben
    a, b, c = uniq[tri[:, 0]], uniq[tri[:, 1]], uniq[tri[:, 2]]
    kreuz = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    tri = tri[np.abs(kreuz) > 2 * FLAECHE_MIN]
    kreuz = kreuz[np.abs(kreuz) > 2 * FLAECHE_MIN]
    tri[kreuz < 0] = tri[kreuz < 0][:, [0, 2, 1]]
    return uniq, tri


# ---------------------------------------------------------------- 4. Waende

def kanten_punkte(a, b, raster):
    """Endpunkte plus Schnitte mit den Rasterlinien, sortiert von a nach b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ts = [0.0, 1.0]
    for ax in (0, 1):
        lo, hi = sorted((a[ax], b[ax]))
        if hi - lo < 1e-12:
            continue
        for k in range(int(math.ceil(lo / raster)), int(math.floor(hi / raster)) + 1):
            t = (k * raster - a[ax]) / (b[ax] - a[ax])
            if 0.0 < t < 1.0:
                ts.append(t)
    ts = np.unique(np.round(ts, 12))
    return a + np.outer(ts, b - a)


def _segmente(geo):
    for t in _teile(geo):
        for r in [t.exterior] + list(t.interiors):
            c = np.asarray(r.coords)
            for a, b in zip(c[:-1], c[1:]):
                yield a, b


def waende(flaechen, dgm, raster, rahmen=None):
    """Waende an Versatzwechseln und Schuerzen an freien Kanten erhoehter Flaechen.
    Auf dem Paketrahmen (E0, N0, E1, N1) keine Schuerze: dort setzt das Nachbarpaket fort.
    Gibt je Flaechen-id eine Liste von Vierecken (4 Punkte E/N/H) zurueck."""
    # Kantenschluessel aller Flaechen: Segment (gerundet, ungerichtet) -> [(id, versatz)]
    besitzer = {}
    for f in flaechen:
        for a, b in _segmente(f["geo"]):
            k = tuple(sorted((tuple(np.round(a, 6)), tuple(np.round(b, 6)))))
            besitzer.setdefault(k, []).append(f)
    ergebnis = {f["id"]: [] for f in flaechen}
    rahmen_linie = shapely.box(*rahmen).boundary.buffer(NAHT_TOL) if rahmen else None
    for k, liste in besitzer.items():
        oben = max(liste, key=lambda f: f["versatz"])
        if len(liste) >= 2:
            unten_v = min(f["versatz"] for f in liste)
        else:
            unten_v = -SCHUERZE_M
            if oben["versatz"] <= WAND_MIN:
                continue  # freie Kante auf DGM-Hoehe: Anschluss an Gelaende, keine Wand
            if rahmen_linie is not None and LineString(k).within(rahmen_linie):
                continue  # Anschlusskante am Rahmen
        if oben["versatz"] - unten_v <= WAND_MIN:
            continue
        p = kanten_punkte(k[0], k[1], raster)
        z = dgm.hoehe(p[:, 0], p[:, 1])
        # Wand zeigt von der oberen Flaeche weg
        mitte = (p[0] + p[-1]) / 2
        d = p[-1] - p[0]
        nrm = np.array([d[1], -d[0]]) / max(np.hypot(*d), 1e-12)
        if oben["geo"].contains(shapely.Point(mitte + 0.01 * nrm)):
            p, z = p[::-1], z[::-1]
        for i in range(len(p) - 1):
            ergebnis[oben["id"]].append(np.array([
                [p[i, 0], p[i, 1], z[i] + unten_v],
                [p[i + 1, 0], p[i + 1, 1], z[i + 1] + unten_v],
                [p[i + 1, 0], p[i + 1, 1], z[i + 1] + oben["versatz"]],
                [p[i, 0], p[i, 1], z[i] + oben["versatz"]],
            ]))
    return ergebnis


# ---------------------------------------------------------------- Gesamt

def bauen(flaechen, dgm, raster=1.0, glaetten=0.0, mit_naht=True, mit_waenden=True, rahmen=None):
    quelle = dgm.geglaettet(glaetten)
    bericht = {"flaechen": len(flaechen), "raster_m": raster, "glaetten_m": glaetten}
    bericht["naht_knoten"] = naht_knoten(flaechen) if mit_naht else 0
    w = waende(flaechen, quelle, raster, rahmen) if mit_waenden else {f["id"]: [] for f in flaechen}
    netze, n_tri, n_wand = [], 0, 0
    for f in flaechen:
        xy, tri = verschweissen(dreiecke(f["geo"], raster))
        z = quelle.hoehe(xy[:, 0], xy[:, 1])
        if np.isnan(z).any():
            raise ValueError("%s liegt teilweise ausserhalb des DGM" % f["id"])
        punkte = np.column_stack([xy, z + f["versatz"]])
        teile_p, teile_t = [punkte], [tri]
        off = len(punkte)
        for q in w[f["id"]]:
            teile_p.append(q)
            teile_t.append(np.array([[off, off + 1, off + 2], [off, off + 2, off + 3]]))
            off += 4
        punkte = np.vstack(teile_p)
        tri = np.vstack(teile_t)
        # Wandpunkte mit Flaechenpunkten verschweissen (gleiche Lage und Hoehe)
        uniq, inv = np.unique(np.round(punkte, 6), axis=0, return_inverse=True)
        tri = inv.reshape(-1)[tri]
        n_tri += len(tri)
        n_wand += len(w[f["id"]])
        netze.append({"name": f["id"], "punkte": uniq, "dreiecke": tri, "oberflaeche": f["oberflaeche"],
                      "extras": {"art": f["art"], "versatz_m": f["versatz"]}})
    bericht["dreiecke"] = n_tri
    bericht["wandstuecke"] = n_wand
    alle = np.vstack([n["punkte"] for n in netze])
    ursprung = [math.floor(alle[:, 0].min()), math.floor(alle[:, 1].min()), math.floor(alle[:, 2].min())]
    return netze, ursprung, bericht


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("flaechen")
    ap.add_argument("dgm")
    ap.add_argument("aus")
    ap.add_argument("--raster", type=float, default=1.0, help="Rasterweite der Dreiecke in m (Vorgabe 1,0)")
    ap.add_argument("--glaetten", type=float, default=0.0, help="Gauss-Sigma in m fuer das DGM (Vorgabe 0)")
    ap.add_argument("--rahmen", type=float, nargs=4, metavar=("E0", "N0", "E1", "N1"),
                    help="Paketrahmen: dort enden Flaechen ohne Schuerze (Anschluss an Nachbarpaket)")
    ap.add_argument("--ohne_naht", action="store_true", help="nur zum Test: Naht-Knoten auslassen")
    ap.add_argument("--ohne_waende", action="store_true", help="nur zum Test: Waende auslassen")
    a = ap.parse_args(argv)
    flaechen = flaechen_laden(a.flaechen)
    dgm = Dgm.laden(a.dgm)
    netze, ursprung, bericht = bauen(flaechen, dgm, a.raster, a.glaetten,
                                     mit_naht=not a.ohne_naht, mit_waenden=not a.ohne_waende, rahmen=a.rahmen)
    gltf_einfach.schreiben(a.aus, netze, ursprung, {"bauer": bericht})
    print(json.dumps(bericht, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
