"""Kleiner glTF-2.0-Schreiber und -Leser (GLB) fuer Flaechennetze.

Nur numpy und json, damit das Datenpaket ohne grosse Abhaengigkeiten gelesen
werden kann. Unterstuetzt: je Netz ein Primitive mit POSITION (float32) und
Indizes (uint32), ein Material je Oberflaechenklasse, extras an Netzen und Szene.

Achsen: glTF ist Y-oben. Abbildung aus EPSG:25832 und Hoehe (E, N, H):
    x = E - E0,  y = H - H0,  z = -(N - N0)
Das ist eine echte Drehung (Determinante +1), der Umlaufsinn bleibt erhalten:
Dreiecke, die von oben gegen den Uhrzeigersinn laufen, zeigen nach oben.
Der Ursprung (E0, N0, H0) steht in scene.extras.ursprung.
"""

import json
import struct

import numpy as np

GLB_MAGIC = 0x46546C67
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942

# Grundfarben je Oberflaechenklasse (nur zur Ansicht, kein Spielmaterial)
FARBEN = {
    "asphalt": [0.25, 0.25, 0.25, 1.0],
    "bord": [0.6, 0.6, 0.6, 1.0],
    "pflaster": [0.55, 0.5, 0.45, 1.0],
    "gras": [0.3, 0.5, 0.2, 1.0],
}


def _nach_gltf(enh, ursprung):
    e0, n0, h0 = ursprung
    xyz = np.empty_like(enh, dtype=np.float64)
    xyz[:, 0] = enh[:, 0] - e0
    xyz[:, 1] = enh[:, 2] - h0
    xyz[:, 2] = -(enh[:, 1] - n0)
    return xyz.astype(np.float32)


def _aus_gltf(xyz, ursprung):
    e0, n0, h0 = ursprung
    xyz = xyz.astype(np.float64)
    enh = np.empty_like(xyz)
    enh[:, 0] = xyz[:, 0] + e0
    enh[:, 1] = -xyz[:, 2] + n0
    enh[:, 2] = xyz[:, 1] + h0
    return enh


def schreiben(pfad, netze, ursprung, szene_extras=None):
    """netze: Liste von dict(name, punkte (N,3) E/N/H, dreiecke (M,3) int, oberflaeche, extras)."""
    ursprung = [float(v) for v in ursprung]
    binaer = bytearray()
    views, accessors, meshes, nodes, materials = [], [], [], [], []
    mat_index = {}

    def anhaengen(daten, ziel):
        while len(binaer) % 4:
            binaer.append(0)
        start = len(binaer)
        binaer.extend(daten)
        views.append({"buffer": 0, "byteOffset": start, "byteLength": len(daten), "target": ziel})
        return len(views) - 1

    for netz in netze:
        pos = _nach_gltf(np.asarray(netz["punkte"], dtype=np.float64), ursprung)
        idx = np.asarray(netz["dreiecke"], dtype=np.uint32).reshape(-1)
        v_pos = anhaengen(pos.tobytes(), 34962)
        accessors.append({
            "bufferView": v_pos, "componentType": 5126, "count": int(len(pos)), "type": "VEC3",
            "min": pos.min(axis=0).tolist(), "max": pos.max(axis=0).tolist(),
        })
        a_pos = len(accessors) - 1
        v_idx = anhaengen(idx.tobytes(), 34963)
        accessors.append({"bufferView": v_idx, "componentType": 5125, "count": int(len(idx)), "type": "SCALAR"})
        a_idx = len(accessors) - 1
        ob = netz.get("oberflaeche", "asphalt")
        if ob not in mat_index:
            materials.append({
                "name": ob,
                "pbrMetallicRoughness": {"baseColorFactor": FARBEN.get(ob, [0.8, 0.8, 0.8, 1.0]),
                                         "metallicFactor": 0.0, "roughnessFactor": 1.0},
                "doubleSided": False,
            })
            mat_index[ob] = len(materials) - 1
        meshes.append({
            "name": netz["name"],
            "primitives": [{"attributes": {"POSITION": a_pos}, "indices": a_idx, "material": mat_index[ob]}],
            "extras": netz.get("extras", {}),
        })
        nodes.append({"name": netz["name"], "mesh": len(meshes) - 1})

    while len(binaer) % 4:
        binaer.append(0)
    extras = dict(szene_extras or {})
    extras["ursprung"] = ursprung
    extras["achsen"] = "x=E-E0, y=H-H0, z=-(N-N0), Meter, EPSG:25832, Hoehe NHN"
    doc = {
        "asset": {"version": "2.0", "generator": "open-maps flaechen_bauer"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes))), "extras": extras}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": len(binaer)}],
    }
    js = json.dumps(doc, ensure_ascii=True).encode("ascii")
    while len(js) % 4:
        js += b" "
    gesamt = 12 + 8 + len(js) + 8 + len(binaer)
    with open(pfad, "wb") as f:
        f.write(struct.pack("<III", GLB_MAGIC, 2, gesamt))
        f.write(struct.pack("<II", len(js), CHUNK_JSON))
        f.write(js)
        f.write(struct.pack("<II", len(binaer), CHUNK_BIN))
        f.write(bytes(binaer))


def lesen(pfad):
    """Gibt (netze, szene_extras) zurueck; netze wie bei schreiben(), Punkte in E/N/H."""
    with open(pfad, "rb") as f:
        daten = f.read()
    magic, version, _ = struct.unpack_from("<III", daten, 0)
    if magic != GLB_MAGIC or version != 2:
        raise ValueError("keine GLB-Datei Version 2: %s" % pfad)
    lj, tj = struct.unpack_from("<II", daten, 12)
    if tj != CHUNK_JSON:
        raise ValueError("erster Block ist kein JSON")
    doc = json.loads(daten[20:20 + lj].decode("utf-8"))
    off = 20 + lj
    lb, tb = struct.unpack_from("<II", daten, off)
    if tb != CHUNK_BIN:
        raise ValueError("zweiter Block ist kein BIN")
    binaer = daten[off + 8:off + 8 + lb]
    extras = doc["scenes"][doc.get("scene", 0)].get("extras", {})
    ursprung = extras["ursprung"]

    def accessor(i, dtype, breite):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(binaer, dtype=dtype, count=a["count"] * breite, offset=start)

    netze = []
    for m in doc["meshes"]:
        p = m["primitives"][0]
        pos = accessor(p["attributes"]["POSITION"], np.float32, 3).reshape(-1, 3)
        idx = accessor(p["indices"], np.uint32, 1).reshape(-1, 3)
        ob = doc["materials"][p["material"]]["name"] if "material" in p else ""
        netze.append({
            "name": m.get("name", ""),
            "punkte": _aus_gltf(pos, ursprung),
            "dreiecke": idx.astype(np.int64),
            "oberflaeche": ob,
            "extras": m.get("extras", {}),
        })
    return netze, extras
