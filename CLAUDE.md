# Arbeitsregeln für dieses Repo (Virtuelle Fahrschule: Open Maps)

**Alles in diesem Repo gilt als öffentlich**, auch solange es privat ist und auch im Git-Verlauf. Was nicht öffentlich sein darf, kommt nicht hinein, auch nicht "nur kurz".

## Nie ins Repo

- **Rohdaten und Bauergebnisse** (DGM, DOM, DOP, LAS/LAZ, ALKIS, LoD2, gebaute Karten, ZIPs). Sie liegen in der Nextcloud bzw. in Releases/Zenodo. Im Git stehen nur Quellenverzeichnis (Abruf, Lizenz, Prüfsumme), Skripte und kleine Ergebnisse.
- **Private Angaben**: Namen von Kunden, Fahrschülern oder Mitarbeitenden, Adressen, E-Mail, Telefon, absolute Pfade mit Benutzernamen (`C:\Users\...`), Zugangsdaten, Tokens, Schlüssel, Nextcloud-Adressen.
- **Street-View- und andere Bilder mit unklarer Weitergabe** (Google Street View u. a.). Mapillary nur mit Quellenangabe und Lizenz (CC BY-SA).
- **Interna des privaten Werkstatt-Repos** (Chatverläufe, Betriebsabläufe der Fahrschule, Kundenstunden, Rechner- und Netzdetails).

## Regeln

- Nur bauen, was die Quellen bestätigen. Nicht Belegtes wird gesperrt, nicht geraten.
- Zahlen mit Messwert und Quelle statt Adjektive. Sprache Deutsch, kurz.
- Jede Fremdquelle steht in `quellen/QUELLEN.md` mit Lizenz. Fremde Code- und Modellteile liegen getrennt mit Herkunft und Lizenz.
- Vor jedem Commit prüfen: enthält er etwas aus der Liste "Nie ins Repo"? Wenn ja, nicht committen.
- Öffentlich wird das Repo erst, wenn `docs/VOR-DER-VEROEFFENTLICHUNG.md` vollständig abgehakt ist.
- Commit-Nachrichten und Doku enthalten keine privaten Angaben und keine Modellkennungen.
