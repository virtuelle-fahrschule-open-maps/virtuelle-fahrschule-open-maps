"""Tests fuer flaechen_bauer.py und flaechen_gate.py am synthetischen Kreisel.

Positivfall: alle Gates bestehen. Gegenproben: jeder absichtliche Fehler wird vom
zustaendigen Gate erkannt.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import shapely
from shapely.geometry import mapping, shape

WERKZEUGE = Path(__file__).resolve().parents[1] / "werkzeuge"
sys.path.insert(0, str(WERKZEUGE))

import beispiel_kreisel  # noqa: E402
import flaechen_bauer  # noqa: E402
import flaechen_gate  # noqa: E402
import gltf_einfach  # noqa: E402

RAHMEN = (beispiel_kreisel.E0, beispiel_kreisel.N0,
          beispiel_kreisel.E0 + beispiel_kreisel.GROESSE, beispiel_kreisel.N0 + beispiel_kreisel.GROESSE)


def _bauen(ordner, flaechen_pfad, dgm_pfad, **kw):
    aus = Path(ordner) / "aus.glb"
    netze, ursprung, bericht = flaechen_bauer.bauen(
        flaechen_bauer.flaechen_laden(flaechen_pfad), flaechen_bauer.Dgm.laden(dgm_pfad), rahmen=RAHMEN, **kw)
    gltf_einfach.schreiben(aus, netze, ursprung, {"bauer": bericht})
    return aus, bericht


def _rot(erg):
    return sorted(k for k, v in erg.items() if not v["bestanden"])


@pytest.fixture()
def beispiel(tmp_path):
    fl, dg, _ = beispiel_kreisel.schreiben(tmp_path)
    return tmp_path, fl, dg


def _flaeche_aendern(fl, fid, neu):
    fc = json.loads(Path(fl).read_text(encoding="utf-8"))
    for ft in fc["features"]:
        if ft["properties"]["id"] == fid:
            ft["geometry"] = mapping(neu(shape(ft["geometry"])))
    Path(fl).write_text(json.dumps(fc), encoding="utf-8")


def test_kreisel_besteht_alle_gates(beispiel):
    ordner, fl, dg = beispiel
    glb, bericht = _bauen(ordner, fl, dg)
    ok, erg = flaechen_gate.pruefen(glb, fl, dg, rahmen=RAHMEN)
    assert ok, erg
    assert bericht["flaechen"] == 9
    assert bericht["wandstuecke"] > 0
    assert erg["hoehe"]["wert"] <= 0.05
    assert erg["stufe"]["offene_kanten"] == 0
    assert erg["anschluss"]["kanten_auf_rahmen"] > 0


def test_glb_lesbar_mit_fremdem_leser(beispiel):
    trimesh = pytest.importorskip("trimesh")
    ordner, fl, dg = beispiel
    glb, _ = _bauen(ordner, fl, dg)
    szene = trimesh.load(glb, force="scene")
    assert len(szene.geometry) == 9
    netze, extras = gltf_einfach.lesen(glb)
    assert {n["name"] for n in netze} == {"FB001", "FB002", "FB003", "FB004", "FB005",
                                         "BO001", "BO002", "SO001", "GW001"}
    assert len(extras["ursprung"]) == 3


def test_ohne_naht_knoten_wird_stufe(beispiel):
    ordner, fl, dg = beispiel
    glb, _ = _bauen(ordner, fl, dg, mit_naht=False)
    ok, erg = flaechen_gate.pruefen(glb, fl, dg, rahmen=RAHMEN)
    assert not ok
    assert "stufe" in _rot(erg)


def test_ohne_waende_wird_stufe_und_rand(beispiel):
    ordner, fl, dg = beispiel
    glb, _ = _bauen(ordner, fl, dg, mit_waenden=False)
    ok, erg = flaechen_gate.pruefen(glb, fl, dg, rahmen=RAHMEN)
    assert {"stufe", "rand"} <= set(_rot(erg))
    assert erg["stufe"]["groesste_hoehendifferenz"] == pytest.approx(0.12, abs=0.002)


def test_angehobener_arm_wird_hoehe_und_stufe(beispiel):
    ordner, fl, dg = beispiel
    glb, _ = _bauen(ordner, fl, dg)
    netze, extras = gltf_einfach.lesen(glb)
    for n in netze:
        if n["name"] == "FB002":
            n["punkte"] = n["punkte"].copy()
            n["punkte"][:, 2] += 0.06
    gltf_einfach.schreiben(glb, netze, extras["ursprung"])
    ok, erg = flaechen_gate.pruefen(glb, fl, dg, rahmen=RAHMEN)
    assert {"hoehe", "stufe", "anschluss"} <= set(_rot(erg))
    assert erg["hoehe"]["flaeche"] == "FB002"


def test_fehlende_dreiecke_werden_abdeckung_und_stufe(beispiel):
    ordner, fl, dg = beispiel
    glb, _ = _bauen(ordner, fl, dg)
    netze, extras = gltf_einfach.lesen(glb)
    for n in netze:
        if n["name"] == "FB001":
            n["dreiecke"] = n["dreiecke"][10:]
    gltf_einfach.schreiben(glb, netze, extras["ursprung"])
    ok, erg = flaechen_gate.pruefen(glb, fl, dg, rahmen=RAHMEN)
    assert {"abdeckung", "stufe"} <= set(_rot(erg))


def test_spalt_zwischen_ring_und_arm_wird_loch(beispiel):
    ordner, fl, dg = beispiel
    ring = shapely.Point(*beispiel_kreisel.MITTE).buffer(beispiel_kreisel.R_AUSSEN, quad_segs=32)
    _flaeche_aendern(fl, "FB002", lambda g: g.difference(ring.buffer(0.03)))
    glb, _ = _bauen(ordner, fl, dg)
    ok, erg = flaechen_gate.pruefen(glb, fl, dg, rahmen=RAHMEN)
    assert "loch" in _rot(erg)
    assert erg["loch"]["spalt_m2"] > 0.01


def test_ueberlappung_wird_schicht(beispiel):
    ordner, fl, dg = beispiel
    cx, cy = beispiel_kreisel.MITTE
    _flaeche_aendern(fl, "FB002", lambda g: shapely.box(cx + 5.0, cy - 3.5, RAHMEN[2], cy + 3.5))
    glb, _ = _bauen(ordner, fl, dg)
    ok, erg = flaechen_gate.pruefen(glb, fl, dg, rahmen=RAHMEN)
    assert "schicht" in _rot(erg)


def test_xyz_wie_npz(beispiel, tmp_path):
    _, _, dg = beispiel
    d = flaechen_bauer.Dgm.laden(dg)
    nj, ni = d.z.shape
    ee, nn = np.meshgrid(d.e0 + np.arange(ni) * d.zelle, d.n0 + np.arange(nj) * d.zelle)
    xyz = tmp_path / "dgm.xyz"
    np.savetxt(xyz, np.column_stack([ee.ravel(), nn.ravel(), d.z.ravel()]), fmt="%.3f")
    d2 = flaechen_bauer.Dgm.laden(xyz)
    e = d.e0 + np.array([10.3, 55.5, 199.9])
    n = d.n0 + np.array([0.1, 120.25, 77.7])
    assert np.allclose(d.hoehe(e, n), d2.hoehe(e, n), atol=0.001)


def test_glaetten_meldet_rohabstand(beispiel):
    ordner, fl, dg = beispiel
    glb, _ = _bauen(ordner, fl, dg, glaetten=3.0)
    ok, erg = flaechen_gate.pruefen(glb, fl, dg, glaetten=3.0, rahmen=RAHMEN)
    assert ok, _rot(erg)
    assert erg["hoehe"]["hoehe_roh"] > erg["hoehe"]["wert"]
