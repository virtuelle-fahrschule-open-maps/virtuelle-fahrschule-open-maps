# Werkzeuge

Skripte der Kette: Daten holen und prüfen, Quellen vergleichen, Flächen und Höhen erzeugen, Assets mit Blender bauen, Gates. Jedes Werkzeug hat Aufruf, Eingabe, Ausgabe und ein Gate mit Gegenprobe. Rohdaten werden nie mitgeliefert, nur der Weg, sie zu holen (siehe `../quellen/QUELLEN.md`).

| Werkzeug | Zweck |
|---|---|
| `paket_pruefen.py` | Prüft ein Datenpaket gegen das Elementschema (IDs eindeutig, Verweise, Zählung je Status), siehe `../docs/DATENPAKET.md` |
| `flaechen_bauer.py` | Flächen (Polygone, EPSG:25832) und DGM zu glTF: Naht-Knoten, Dreiecke im 1-m-Raster, Höhe je Punkt aus DGM plus Versatz (Bord, Gehweg, Insel 0,12 m), Wände an Versatzwechseln, Schürzen an freien Kanten, keine Schürze am Paketrahmen |
| `flaechen_gate.py` | Prüft gebaute Flächen: Höhe gegen DGM (0,05 m), offene Nähte (0), Außenrand (-0,10 bis +0,02 m), Anschluss am Rahmen (0,02 m), Abdeckung (0,1 %), Überlappung (0,01 m²), Loch und Spalt; Exit-Code 1 bei Fehler |
| `gltf_einfach.py` | glTF-2.0-Schreiber und -Leser (GLB) nur mit numpy; Achsen x = E-E0, y = H-H0, z = -(N-N0), Ursprung in `scene.extras` |
| `beispiel_kreisel.py` | Synthetisches Prüfbeispiel (Kreisel, vier Arme, Bord, Gehweg, gewelltes DGM), keine Messwerte |

Stand 04.12.2026: am synthetischen Kreisel alle 7 Gates bestanden (größte Höhenabweichung 0,0002 m, 0 offene Nähte); 6 Gegenproben (ohne Naht-Knoten, ohne Wände, Arm 0,06 m angehoben, 10 Dreiecke entfernt, Spalt 0,03 m, Überlappung) werden erkannt, `python -m pytest tests -q`: 10 bestanden. An echten Daten noch nicht erprobt.
