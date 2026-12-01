# Virtuelle Fahrschule: Open Maps

**Befahrbare Karten aus offenen Daten, so genau, dass man darauf Autofahren lernen kann. Frei für alle.**

*English: Open, drivable maps built from open geodata, accurate enough to learn driving on. Free for everyone. (Details in German below; translations welcome.)*

## Warum

Der Führerschein ist für viele zu teuer geworden. Ein Teil der Ausbildung kann im Simulator günstiger und sicherer stattfinden, aber nur, wenn die Straße im Simulator der echten gleicht: Fahrstreifen, Bordstein, Markierung, Schilder, Höhen, Vorfahrt. Karten, auf denen man nur irgendwie fahren kann, reichen dafür nicht.

Dieses Projekt baut solche Karten aus amtlichen und offenen Daten und stellt Karten, Werkzeuge und Wissen frei zur Verfügung. Nichts davon wird verkauft. Wir wollen nicht, dass Fahrausbildung hinter teurer Software verschwindet, nur weil man mit KI inzwischen schnell Karten zusammenklicken kann.

## Ziel

Jede Straße in Deutschland befahrbar, in der Qualität eines guten Spiels, mit nachprüfbaren Maßen statt Schätzwerten. Danach die Welt.

## So arbeiten wir

- **Nur bauen, was die Quellen bestätigen.** Je Element (Fahrstreifen, Bordkante, Schild, Gebäude ...) werden Luftbild, Laserscan-Höhen, Kataster, OpenStreetMap und Straßenbilder verglichen. Was nicht zusammenpasst, wird nicht geraten, sondern gesperrt, bis es belegt ist.
- **Messen statt behaupten.** Jede Phase hat ein Gate mit Messwert. Nichts gilt als fertig, nur weil niemand einen Fehler gesehen hat.
- **Engine-neutral.** Die Karte entsteht als offenes Datenpaket (Gelände, Flächen als glTF, Elementliste, Assets aus Blender). Daraus werden Spiele und Simulatoren gebaut, aktuell BeamNG.drive, später weitere.
- **Rohdaten nicht im Git.** Sie sind groß und haben eigene Lizenzen. Im Repo stehen ein [Quellenverzeichnis](quellen/QUELLEN.md) mit Abrufweg und Prüfsumme, die Skripte und die kleinen Ergebnisse.

## Stand

Frühe Phase. Erste Musterfläche: Limburg-Offheim (Hessen), Gewerbegebiet an der Kapellenstraße mit zwei Kreiseln und Anschluss an die B 49. Die Vorbereitung dieser Fläche läuft, gebaut ist noch nichts. Wir veröffentlichen, was belegt ist.

## Ordner

| Ordner | Inhalt |
|---|---|
| `quellen/` | Verzeichnis aller Datenquellen mit Abruf, Lizenz, Prüfsumme |
| `werkzeuge/` | Skripte und Werkzeuge der Kette |
| `skills/` | Arbeitsregeln und Fachwissen als wiederverwendbare Anleitungen |
| `docs/` | Doku, Checklisten, Entscheidungen (u. a. [Datenpaket](docs/DATENPAKET.md)) |
| `datenpaket/` | Schema und Beispiel des engine-neutralen Bauplans |

## Mitmachen

Du willst deine Region bauen, hast Daten, Fachwissen (Straßenbau, StVO, Fahrausbildung), Blender-Können oder Lust auf Skripte? Dann melde dich über ein GitHub-Issue. Wir bauen deine Region gemeinsam, nach denselben Regeln.

## Lizenz

Wird vor der Veröffentlichung festgelegt (Vorschlag: Code MIT, Daten und Assets CC BY 4.0). Fremde Quellen behalten ihre eigene Lizenz, siehe Quellenverzeichnis.
