# BioVerde Feld-Manager V3.5 · Übergabe an die BUZ

**Für den Import den vollständigen JSON-Export verwenden.** Eine Zeile im Zielsystem entspricht einer Pflanzung. Der Schlüssel ist ihre `id`. Er bleibt von der Belegung bis zur Ernte gleich, auch wenn auf derselben Linie am selben Tag dieselbe Kultur mehrfach gepflanzt wurde.

[Der vollständige Beispiel-Export](BUZ-Beispiel.json) stammt aus einem isolierten Browserlauf. Er enthält 104 Linien und ausschließlich fiktive Daten. Nur in einer leeren Testumgebung laden. Ein echtes Betriebs-JSON kann personenbezogene Angaben enthalten und gehört nicht in das öffentliche Repository.

## Was sich geändert hat

Nach der Kulturwahl fragt das Feldformular nach der Herkunft. Die Auswahl und die erforderlichen Eingaben sind auf Deutsch und Spanisch verfügbar. Die Linie und das Heft zeigen die Quelle und die Pflanzungs-ID. Im Saatgutartikel lässt sich zusätzlich die Charge pflegen. Ein neuer, überspringbarer Startbildschirm nutzt lokal gezeichnete SVG-Elemente und berücksichtigt reduzierte Bewegung.

| Auswahl | Erfassung und Wirkung |
| --- | --- |
| Eigene Anzucht | Passende offene Anzucht nach Sorte, Plastik und Datum wählen. Beide Einstiege verwenden dieselbe Auspflanzfunktion. Teilmengen auf mehreren Linien erhalten je eine ID und dieselbe `nurseryId`. Saatgut wird bei der Aussaat verbraucht. |
| Direktsaat | Artikel der Kultur auswählen, Verbrauch in dessen Einheit angeben. Das Pflanzdatum ist das Aussaatdatum. Samen und Stück verlangen ganze Mengen. Die App prüft den Bestand. |
| Zugekaufte Jungpflanzen | Sorte, Lieferant und positive ganze Pflanzenzahl eintragen. Der Saatgutbestand bleibt gleich. |
| Sonstige / unbekannt | Begründung erforderlich. Die Herkunft bleibt ausdrücklich als sonstige Herkunft erkennbar. |

## JSON-Vertrag

Das Sicherungsformat bleibt bei `v = 2`. Die App-Version ist davon unabhängig. Die folgenden Pfade sind relativ zur Wurzel des vollständigen Exports. Die Beispieldatei zeigt die exakten Feldnamen und Datentypen einschließlich Protokoll und leerer Linien.

| Pfad | Typ und Bedeutung |
| --- | --- |
| `v` | Zahl 2 |
| `lines` | Objekt mit Schlüsseln wie `"1-3"` oder `"1B-3"`. Jede Linie enthält `zone` als String, `line` als Zahl, die Arrays `plantings`, `history`, `treatments`, eine `note` und die Änderungszeit `u`. `audit` ist optional. |
| `nursery[anzuchtId]` | Aussaat. `id`, `seedCode`, `crop`, `variety`, `sown`, `out` und `seeds` sind Text. `tray` ist eine Nummer oder leer. `used` bezeichnet den Lagerverbrauch, `usable` die verfügbare Gesamtzahl vor Auspflanzungen. Bei verknüpften neuen Aussaaten hält `seedSnapshot` die sechs unten genannten Artikelfelder fest. |
| `seeds[saatgutId]` | Aktueller Artikel mit `id`, `code`, `crop`, `variety`, `brand`, optionaler `lot`, `unit`, `init` und weiteren Stammdaten. `init` ist der Anfangsbestand. |
| `moves[bewegungsId]` | Eigenständige Lagerbewegungen mit Feldern wie `code`, `type`, `date`, `qty`. Direktsaaten und Anzuchtaussaaten werden aus ihren Quelldaten berechnet. |

Jahresarchive speichern den vollständigen Stand mit `year` (Jahr) und `t` (Millisekunden seit Unix-Epoche). Der Archivname kann eine laufende Nummer tragen. Firestore speichert die operativen Objekte weiter als serialisierten String in `json` mit `u` und `by`. Die bisherigen Größenlimits und Zugriffsregeln bleiben bestehen.

### Pflanzungsobjekt in `lines[key].plantings[]` und `lines[key].history[]`

| Feld | Bedeutung |
| --- | --- |
| `id` | String. Neue Pflanzungen erhalten eine UUID v4. Vorhandene IDs bleiben unverändert. |
| `crop`, `share`, `areaM2` | Kultur und Bruch als Text, Fläche in m² als Zahl. Linienlänge in Metern × 0,30 m × Anteil, gerundet auf sechs Nachkommastellen. Eine Anteilskorrektur aktualisiert die Fläche. |
| `plant`, `harvest`, `status`, `by` | Pflanzdatum, geplanter Erntetermin oder Leerstring, Wachstumsstatus, erfasst von. Datumswerte verwenden `YYYY-MM-DD`. |
| `origin` | Eigenständiger Herkunftsstand der Pflanzung gemäß Tabelle unten. |
| `nurseryId`, `count` | String-Verweis auf die Anzucht bei eigener Anzucht. Positive ganze Pflanzenzahl bei Anzucht und Zukauf. Die Saatgutmenge einer Direktsaat ist keine Pflanzenzahl. |
| `done`, `doneBy`, `treatments` | Beim Abschluss hinzugefügtes tatsächliches Erntedatum, erfasst von und Liste der Linienbehandlungen. Für den Abschluss sind `history` und `done` maßgeblich. Der letzte Wachstumsstatus kann noch „Wächst“ lauten. |
| `yield`, `yieldAmount`, `yieldUnit` | Bei Abschluss Originaltext, Zahl oder `null`, Einheit oder Leerstring. Einfache Mengen mit Punkt oder Komma werden getrennt. `0 kg` ergibt 0. Bei `2 Kisten + 1 kg` bleibt der Text vollständig und die Menge ist `null`. Ohne Einheit wird keine ergänzt. |

Die sechs Artikelfelder sind `seedId`, `seedCode`, `variety`, `brand`, `lot` und `unit`. Sie enthalten ID, Artikelnummer, Sorte, Marke, Charge und internen Einheitencode als Text, soweit bekannt. Die historischen Werte haben Vorrang vor einem später umbenannten oder entfernten Artikel.

| `origin.type` | Weitere Felder innerhalb von `origin` |
| --- | --- |
| `nursery` | Artikelfelder, `sown` (Datum), `tray` (Plastiknummer oder leer), `sownBy` (Text), `batchUsed` (Verbrauch der **gesamten Anzucht** als Zahl oder `null`). |
| `direct` | Artikelfelder, `sown` (Datum), `used` (positive Menge dieser Direktsaat). |
| `purchase` | `variety` und `supplier` als Text. |
| `other` | `reason` als Text. |

## Beispiel aus dem Testbetrieb

Von 100 Samen des Artikels T-01 wurden am 2. März 2025 in Plastik 5 insgesamt 50 ausgesät. 45 Jungpflanzen waren verwendbar. Davon belegten 25 am 1. April die Hälfte der acht Meter langen Linie 1-3. Auf 1,2 m² wurden am 3. Juni acht Kisten geerntet. Im Export sind noch 20 Jungpflanzen verfügbar. Die beiden Viertel derselben Linie enthalten eine Direktsaat mit 12 Samen und vier zugekaufte Pflanzen. Der Restbestand beträgt 38 Samen.

Der vollständige Datensatz der eigenen Anzucht steht unter `lines["1-3"].history[2]`. Die Position im Array ist nur für dieses Beispiel gültig.

```json
{
  "id": "bbb98bd7-4430-4145-b930-529bcef9f91a",
  "crop": "Tomate",
  "share": "1/2",
  "areaM2": 1.2,
  "plant": "2025-04-01",
  "harvest": "",
  "status": "Wächst",
  "by": "demo@example.org",
  "origin": {
    "seedId": "cwhfikht",
    "seedCode": "T-01",
    "variety": "Roma",
    "brand": "Verde",
    "lot": "LOT-7",
    "unit": "semillas",
    "type": "nursery",
    "sown": "2025-03-02",
    "tray": 5,
    "sownBy": "demo@example.org",
    "batchUsed": 50
  },
  "nurseryId": "9hcce6on",
  "count": 25,
  "done": "2025-06-03",
  "yield": "8 Kisten",
  "yieldAmount": 8,
  "yieldUnit": "Kisten",
  "doneBy": "demo@example.org",
  "treatments": []
}
```

## Anpassungen am BUZ-Import

1. Alle Linien durchlaufen. Aus beiden Arrays je Pflanzung einen Datensatz mit Zone und Linie bilden. IDs als Zeichenketten erhalten. Beim erneuten Import über die Pflanzungs-ID aktualisieren. Ein älteres Archiv darf einen bereits bekannten Abschluss nicht zurücksetzen. Widersprüchliche Daten derselben ID zur Prüfung markieren.
2. Herkunft aus `origin` übernehmen. Die Stammdaten über `seedId` und die Anzucht über `nurseryId` optional verknüpfen. Frühere Datensätze ohne ID oder Herkunft separat kennzeichnen. Keine Verbindung aus Sorte, Datum oder Position im Array ableiten. Fehlende Felder und leere Werte zulassen.
3. Für die Anzucht `nursery[id].used` genau einmal je Aussaat verbuchen. `batchUsed` kann in mehreren Pflanzungen stehen. Für die Restmenge von `usable` die Summe von `count` aller zugehörigen aktiven und abgeschlossenen Pflanzungen abziehen. Bei der Direktsaat `origin.used` einmal je Pflanzungs-ID abziehen. Gelöschte Stammsätze und Bewegungen mit `del` bei der aktuellen Bestandsrechnung auslassen.
4. Erträge nach Einheit gruppieren. Für Kulturdauer `done - plant` verwenden, für die gesamte Produktionszeit bei bekannter Aussaat `done - origin.sown`. Eine belastbare Wirtschaftlichkeitsrechnung benötigt zusätzlich vergleichbare Kosten und Erlöse.
5. Für Excel oder CSV das Blatt **Durchgänge / Ciclos** als Haupttabelle verwenden. **Auspflanzungen** ist eine Teilmenge. **Bewegungen** zeigt Direktsaaten zusätzlich als abgeleitete Ausgänge mit Pflanzungs-ID. Diese weder doppelt verbuchen noch als manuelle Lagerbewegung importieren. Der Saatgut-Excel-Import überspringt solche Ausgänge. Er stellt keine Linien wieder her.
6. Spalten über ihre lokalisierten Namen zuordnen. CSV verwendet UTF-8 mit BOM, Semikolon, Dezimalpunkt für Zahlen und bei diesen Felddaten `TT.MM.JJJJ`. Die Codes der Herkunft bleiben sprachunabhängig. „Historischer Stand“ enthält `snapshot` bei gespeichertem Ursprung, `linked` bei einer alten Anzuchtverknüpfung ohne historischen Stand und bleibt sonst leer. Bei Altbeständen können angezeigte Werte aus der aktuellen Anzucht stammen und Flächen aus dem bekannten Anteil berechnet sein.

## Isolierte Prüfungen

| Prüfung | Ergebnis |
| --- | --- |
| Saatgut → Plastik → Teilbelegung → Ernte und zweite Linie nach Artikeländerung | Bestanden. 25 + 20 von 45 Pflanzen, ursprüngliche Artikelnummer, kein erneuter Abzug. |
| Direktsaat → Ernte | Bestanden. 12 von 50 Samen verbraucht. Überbestand, null und Bruchteile einzelner Samen blockiert. |
| Zukauf und sonstige Herkunft | Bestanden. Lieferant, Sorte, Menge und Begründung erhalten. Fehlende Begründung blockiert. |
| Drei Tomatenpflanzungen auf 1-3 | Bestanden. Drei eindeutige IDs, 1,2 + 0,6 + 0,6 m², weitere Belegung blockiert. Auf 2-1 ergibt ein Drittel 0,86 m². |
| JSON-Download, Wiederherstellung, Neuladen und Jahresarchiv | Bestanden. Identische IDs, Herkunft und Mengen. Historische Zeilen ohne Zuordnung bleiben ohne erfundene ID. |
| CSV, beide Excel-Ausgaben, erneuter Saatgutimport | Bestanden. Historische Werte nach Änderung an Sorte, Marke, Charge und Code erhalten. Bestand bleibt 38. |
| Firestore-Emulator mit Projekt demo-bioverde | Beide Tests bestanden. Zwei Geräte mit gleichem Ausgangsstand, veraltete zweite Direktsaat vollständig abgelehnt. Nach 2,125 g von 3 g bleiben 0,875 g. Bestehender Reset-Test bestanden. |
| Oberfläche und Regression | BUZ, Feldauswahl und mobile Ansichten auf Deutsch und Spanisch in Chromium, WebKit und Firefox geprüft. Zehn simulierte Größen von 320 bis 1440 px. Weitere Tests für Auspflanzen, Exporte, Admin und Saatgut-Tour bestanden. |

Zum Wiederholen `python -B tests/buz.py chromium /pfad/zu/xlsx.full.min.js` mit Playwright und openpyxl ausführen. Für die weiteren Browser `webkit` und `firefox` einsetzen. Die Browserprüfung blockiert externe Anfragen. Die Firestore-Tests nur mit lokalem Demo-Emulator und installierten Testabhängigkeiten aus `tests/firestore` ausführen. Beide Tests leeren die Emulator-Daten und laufen deshalb nacheinander.

```sh
FIRESTORE_EMULATOR_HOST=127.0.0.1:8181 node --test --test-concurrency=1 buz.test.js reset.test.js
```

## Grenzen, Freigabe und Rückfall

- Die Tests verwenden Browser-Simulationen und einen lokalen Firestore-Emulator. Physische Geräte und die produktive Firebase-Instanz waren nicht Teil der Tests. Die BUZ-Importsoftware selbst wurde nicht geändert.
- Online prüft die Direktsaat die Versionen von Linie und Artikel in einer Transaktion. Getrennte Offline-Geräte können denselben Vorrat verplanen. Nach längerer Offline-Arbeit die Synchronisation und Restbestände prüfen. Für dieselbe Direktsaat keinen zusätzlichen manuellen Ausgang erfassen. Das Löschen einer noch aktiven Direktsaat storniert deren Verbrauch.
- Das Archiv enthält den vollständigen Stand. Überlappende Jahre anhand der IDs zusammenführen. Bestehende Archivstände bleiben unverändert. Frühere fehlende Herkunftsangaben lassen sich nicht verlässlich rekonstruieren.
- Die Codebasis vor dieser Änderung ist auf [backup/v3.4-0c52644](https://github.com/AdrijanPY/BioVerde-FeldManager/tree/backup/v3.4-0c52644) gesichert. Die V3.5 benötigt keine zusätzlichen Firebase-Dienste oder neuen Firestore-Regeln.
- **Vor Freigabe** alle Geräte synchronisieren, Eingaben kurz pausieren, ein vollständiges Betriebs-JSON geschützt ablegen und die Wiederherstellung isoliert prüfen. Nach Freigabe auf allen Geräten online neu laden und V3.5 im Menü prüfen. Alte Clients berücksichtigen Direktsaaten beim Bestand noch nicht.
- **Bei Rückfall** Eingaben pausieren, den aktuellen V3.5-Stand separat sichern und mit der Sicherung vor Freigabe vergleichen. V3.4 aus dem Backup zuerst isoliert prüfen. Vor erneutem Schreibbetrieb alle zwischenzeitlichen Buchungen abgleichen. V3.4 kann die neuen Daten bei der Ernte verlieren. Keine ältere Sicherung ungeprüft über neuere Betriebsdaten spielen.
