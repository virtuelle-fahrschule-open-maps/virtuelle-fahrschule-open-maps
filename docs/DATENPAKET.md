# Datenpaket (engine-neutraler Bauplan), Entwurf 0.1

Die Karte entsteht nicht im Spiel, sondern als offenes Datenpaket. Daraus werden Spiele und Simulatoren gebaut (zuerst BeamNG.drive, später weitere, z. B. Godot). Das Paket sagt **was** gebaut wird und **wie belegt** es ist, nicht mit welchem Spielformat.

Stand: Schema-Entwurf, noch an keiner echten Fläche erprobt. Änderungen werden hier mit Datum unten vermerkt.

## Aufbau

```
paket/
  paket.json            Name, Fläche (Rechteck in EPSG:25832), Stand, Lizenz, Quellen-Nummern
  gelaende/             Höhenraster (GeoTIFF, 1 m) oder Mesh (glTF), Höhen in m über NHN
  flaechen/*.gltf       Straße, Bord, Gehweg, Parkstreifen, Knotenflächen als Mesh, stufenfrei
  gebaeude/*.gltf       Gebäude aus LoD2 oder gemessener Form, je Kachel
  elemente/*.geojson    Elementliste: ein Feature je Element (Schema unten)
  assets/               Verweise auf Teile (Schilder, Masten, Planken) mit Quelle in Blender + glTF
  berichte/             Zählung je Status und Belegstufe, Gate-Ergebnisse
```

Große Dateien (Gelände, Meshes) liegen nicht im Git, sondern in Releases oder Zenodo; im Git stehen Schema, Beispiele, Werkzeuge und kleine Ergebnisse (siehe `quellen/QUELLEN.md`).

## Festlegungen

- **Koordinaten:** ETRS89 / UTM 32N (EPSG:25832), Meter. Höhen in m über NHN. Ein Paket hat einen Ursprung für Meshes, im `paket.json` vermerkt.
- **Formate:** GeoJSON für Elemente, glTF 2.0 für Flächen, Gebäude, Assets, GeoTIFF für Höhen. Kein Spielformat im Paket; BeamNG-Dateien (DAE, materials.json) entstehen erst beim Export.
- **IDs:** Kürzel (2 Buchstaben) plus Nummer, **im ganzen Paket eindeutig**, nicht nur je Gruppe. Kürzel: FB Fahrbahn, FS Fahrstreifen, KN Knoten, MA Markierung, BO Bord, GW Gehweg, RW Radweg, PF Parkfläche, SC Schild/Wegweiser, AM Ampel, LP Leitplanke, LT Leitpfosten, LA Laterne, BH Bushaltestelle, BR Brücke/Bauwerk, GB Gebäude, TA Tankstelle, DA Dach/Überdachung, ZA Zaun/Mauer, BE Bewuchs/Baum, SO Sonstiges.
- **Gruppen:** `verkehr`, `ausstattung`, `bauten` (je Gruppe eine Datei).

## Elementschema

Maßgeblich ist [`datenpaket/schema/element.schema.json`](../datenpaket/schema/element.schema.json) (JSON Schema 2020-12). Kurzfassung:

| Feld | Pflicht | Bedeutung |
|---|---|---|
| `id`, `gruppe`, `art`, `unterart` | ja (`unterart` nein) | Identität und Art |
| `status` | ja | `uebereinstimmend` (wird gebaut), `gesperrt` (wird nicht gebaut), `wartet_beleg`, `entfaellt` |
| `belegstufe` | bei `uebereinstimmend` | A, B oder C (unten) |
| `grund` | bei allen anderen Status | Ursache und, wo vorhanden, Lösungsweg |
| `quellen[]` | ja | je Quelle: `quelle` (Nummer aus `QUELLEN.md`), `beleg` (Verweis, nie das Bild selbst), `aussage` |
| `quellen_zahl`, `quellenabstand_m` | Zahl ja | Anzahl und gemessener Abstand, wo die Lage verglichen wurde |
| `widerspruch`, `widerspruch_text` | ja / bei true | widersprechende Quellen werden benannt, nicht geglättet |
| `anschluss` | ja | Element läuft über den Rand hinaus (Randstreifen für stetige Anschlüsse) |
| `hoehe_m`, `breite_m`, `text` | nein | Maße, die eine Quelle direkt belegt |
| `bau` | nein (Stufe S4) | `asset`, `flaeche`, `oberflaeche`, `anschluesse[]` (IDs), `pruefung[]` (Gates) |

### Status und Belegstufe

- **Nur was die Quellen bestätigen, wird gebaut.** Alles andere ist `gesperrt` mit Grund, bis es belegt ist. Es wird nicht geraten und nicht aus Lückenfüllern ergänzt.
- **A**: zwei unabhängige Quellen, davon Straßenbild oder Messung, in Toleranz.
- **B**: Luftbild-Messung plus mindestens eine weitere Quelle, Art gleich, Lage aus dem Luftbild.
- **C**: bester Schnitt ohne Messung (z. B. OSM, Kataster, Regelwerk stimmen überein, Luftbild widerspricht nicht). Wird als schwächer ausgewiesen und im Bericht getrennt gezählt.
- Der Anteil `übereinstimmend / (alle ohne entfällt)` ist der Messwert des Gates "Schnittmenge"; er wird mit Zählung je Stufe berichtet, nie als Adjektiv.

### Bauplan (`bau`)

`bau` ist engine-neutral: es nennt ein Asset aus dem Asset-Register (Quelle in Blender plus glTF), die Fläche im Mesh-Paket, die Oberfläche als Materialklasse, die Elemente, an die Kante und Höhe stetig anschließen müssen (Soll: höchstens 0,02 m Höhenunterschied), und die Gates, die das Element nach dem Bau bestehen muss. Die Umsetzung in ein Spiel (Werkzeug, Format, Pfade) gehört in den jeweiligen Export, nicht ins Paket.

## Prüfen

```bash
pip install jsonschema
python werkzeuge/paket_pruefen.py datenpaket/beispiel
```

Das Werkzeug prüft jedes Element gegen das Schema, die Eindeutigkeit der IDs im ganzen Paket, dass `quellen_zahl` zur Liste passt und dass jeder Verweis in `bau.anschluesse` auf ein vorhandenes Element zeigt. Es zählt je Status und beendet sich mit Fehlercode bei Fehlern. Das Beispiel in `datenpaket/beispiel/` ist **synthetisch** (erfundene Koordinaten und Werte) und dient nur als Muster.

## Vorbilder

Fahrstreifen, Bordelemente mit Höhe und Signale mit StVO-Nummer als OpenDRIVE: Braunschweig "Schwarzer Berg" (Zenodo 15395840, CC BY 4.0, siehe `quellen/QUELLEN.md` Q12). Es dient als Vorlage für den Umfang des Pakets und als Prüffeld für Messverfahren. Eine Umsetzung nach OpenDRIVE ist als Export denkbar, nicht Bestandteil von 0.1.

## Offen

- Schema der Meshes (Namensregeln, Materialklassen, Einheiten im glTF) und `paket.json`.
- Linien- und Flächengeometrie für Fahrstreifen und Markierung (Kantenfolge, Stützpunktabstand).
- Asset-Register (Format, Lizenz je Teil).
- Prüfung an einer echten Fläche (Musterfläche Limburg-Offheim), danach Version 0.2.

## Änderungen

- 01.12.2026: Entwurf 0.1 (Elementschema, Prüfwerkzeug, synthetisches Beispiel).
