# Quellenverzeichnis

Stand 01.12.2026. Rohdaten liegen nie im Git. Hier steht, woher sie kommen, unter welcher Lizenz, wie groß sie sind und welche Prüfsumme sie haben, damit jeder sie selbst holen und die Unversehrtheit prüfen kann.

Spalte "Lizenz": **belegt** = Quelle im Projekt dokumentiert, **ungeprüft** = vor der Veröffentlichung gegen die Metadaten der Lieferung oder die Nutzungsbedingungen der Stelle prüfen. Prüfsummen und exakte Größen trägt das Werkzeug `quellen_inventar.py` ein (SHA-256, Auftrag 2026-12-01-01); bis dahin steht "offen".

## Amtliche Daten Hessen (HVBG, Landkreis Limburg-Weilburg)

| Nr | Produkt | Inhalt | Abruf | Größe (grob) | Lizenz | SHA-256 |
|---|---|---|---|---|---|---|
| Q01 | DGM1 | Geländehöhen 1 m, GeoTIFF, EPSG 25832 | HVBG-Geodatenshop / Open-Data-Download, Gebiet Landkreis (19 Gemeinden) | 2,6 GB (ZIP) | ungeprüft | offen |
| Q02 | DOM1 | Oberflächenmodell 1 m (Bewuchs, Gebäude) | wie Q01 | 2,9 GB (ZIPs) | ungeprüft | offen |
| Q03 | DOP20 | Luftbild 0,2 m je Bildpunkt, JPG plus Weltdatei (JGW), kein True-Ortho (Dächer gekippt) | wie Q01 | 3,7 GB (ZIPs) | ungeprüft | offen |
| Q04 | ALKIS | Kataster: Flurstücke, tatsächliche Nutzung (Straße, Weg, Platz) | wie Q01 | offen | ungeprüft | offen |
| Q05 | LoD2 | Gebäudemodelle mit Dachform und Höhe | wie Q01 | offen | ungeprüft | offen |
| Q06 | ALS Punktwolke | Airborne Laserscanning, LAS/LAZ, höchstens 1 km² je Bestellung; Musterfläche Ost 433540 bis 434540, Nord 5584150 bis 5585150 (EPSG 25832) | GDS-Shop Hessen (gds.hessen.de), Produkt "Airborne Laserscanning (ALS)", Verwendungszweck "Planungsaufgaben", Download; bestellt 30.11.2026, Lieferung ausstehend | offen | **Weitergabe ungeklärt** (Nutzungsbedingungen des Shops beim Bestellen akzeptiert, Text nicht ausgewertet) | offen |
| Q07 | ATKIS Basis-DLM | Straßenachsen mit Fahrstreifenzahl (keine Fahrbahnbreite) | WFS https://www.gds.hessen.de/wfs2/aaa-suite/cgi-bin/atkis-bdlm/sf/wfs | klein | Datenlizenz Deutschland Zero 2.0 (Vermerk im Code `referenz.py`, Metadaten nicht erneut geprüft) | entfällt (Dienst) |

## Offene Karten- und Bilddaten

| Nr | Produkt | Inhalt | Abruf | Lizenz | Hinweis |
|---|---|---|---|---|---|
| Q10 | OpenStreetMap, Auszug Hessen | Straßen, Tags (Fahrstreifen, Schilder, Leitplanken, Gebäude) | https://download.geofabrik.de/ (hessen-latest.osm.pbf) | ODbL 1.0, Namensnennung "(c) OpenStreetMap-Mitwirkende" | ca. 0,3 GB; Auszug mit Datum festhalten |
| Q11 | Mapillary Straßenbilder und Kartenobjekte | Bilder, KI-erkannte Verkehrszeichen, Querungen, Laternen mit Lage | Mapillary API (Konto, Client-Token) https://www.mapillary.com/developer/api-documentation | Bilder CC BY-SA mit Namensnennung; Kartendaten laut Terms Mapillary/Lizenzgebern, Ableitung nach OSM erlaubt (Terms Stand 15.02.2024) | Direkte Übernahme der Kartenobjekte in eine freie Karte nicht abgedeckt (Einschätzung): als Prüfhilfe oder über OSM-Beitrag nutzen |
| Q12 | OpenDRIVE Braunschweig "Schwarzer Berg" | Fahrstreifen, Bordelemente mit Höhe, Signale; Mobile Mapping 2024 | Zenodo 15395840 | CC BY 4.0 | Prüffeld für unsere Messverfahren, nicht Limburg |

## Nur zur internen Prüfung, nicht weitergeben

| Nr | Produkt | Grund |
|---|---|---|
| Q20 | Google Street View | Weitergabe der Bilder nicht erlaubt; nur zum eigenen Vergleich, nie im Repo oder in Veröffentlichungen |

## Angefragt (Stand 30.11.2026, Versandstatus beim Projektleiter)

Hessen Mobil (Straßeninformationsbank, Bestands- und Markierungspläne, ZEB), Stadt Limburg (Tiefbauamt, Straßenverkehrsbehörde), Landkreis Limburg-Weilburg, BASt, DLR-Testfeld Niedersachsen, Hessisches Wirtschafts- und Verkehrsministerium. Eingehende Daten werden hier als Q30 ff. eingetragen, mit Lizenz oder Nutzungsvertrag.

## Werkzeuge und Fremdprojekte (kein Datenbestand)

BeamNG.Earth, EarthNG (MIT), MapNG, BeamNG_LevelCleanUp, BeamNGLevelImporter: Herkunft und Lizenz stehen im jeweiligen Repo und werden vor der Veröffentlichung in `docs/VOR-DER-VEROEFFENTLICHUNG.md` abgehakt.

## Wo die Rohdaten liegen

Nicht im Git. Ablage und Abruf: Nextcloud des Projektleiters (Ordner `BeamNG-Umbau`), große Veröffentlichungen später über GitHub Releases (2 GB je Datei) oder Zenodo. Der Ablageort steht je Datensatz erst hier, wenn er angelegt ist.
