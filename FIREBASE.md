# BioVerde V3.4 einrichten

## Kurz erklärt

Nur das Gerät des Admins muss online sein. Mit Firebase Authentication und Cloud Firestore im Spark-Tarif kann BioVerde auf einen leeren Arbeitsstand umschalten. Die Anmeldung bleibt auf allen Geräten erhalten. Der frühere Cloud-Stand bleibt für Administratoren als schreibgeschützte Sicherung erhalten. Der Reset benötigt weder Cloud Functions noch ein Abrechnungskonto.

## Einmalige Einrichtung vor dem Merge

1. In der aktuellen App eine JSON-Sicherung herunterladen. Vorhandene Firebase-Regeln ebenfalls sichern. Die deaktivierte Selbstregistrierung in Authentication beibehalten. Alle angemeldeten Konten dürfen weiterhin normale Betriebsdaten bearbeiten.
2. In der Firebase-Konsole unter **Authentication → Users** die UID des eigenen Manager-Kontos kopieren. In **Firestore Database → Daten** das Dokument `members/<UID>` mit der UID als Dokument-ID anlegen. Zwei Felder setzen.

   | Feld | Typ | Wert |
   | --- | --- | --- |
   | role | String | admin |
   | resetEnabled | Boolean | false |

   Für Mitarbeiter ist kein zusätzliches Dokument erforderlich. In den HTML-Code gehören weder UID noch Zugangsdaten.
3. Unter **Firestore Database → Regeln** die Datei [firestore.rules](firestore.rules) prüfen und veröffentlichen. Die Datei geht von den bisherigen BioVerde-Regeln aus. Bei weiteren Anwendungen im selben Projekt deren Regeln vorher integrieren. Alternativ mit der Firebase CLI aus dem Projektverzeichnis ausführen.

   ```sh
   firebase deploy --only firestore:rules --project bioverde-9488a
   ```

4. Erst dann V3.4 auf GitHub Pages freigeben. Die Regeln von V3.3 erlauben noch keinen Spark-Reset. Ältere Regeln können sogar die Abfrage von `meta/reset` und damit den Start der Synchronisierung blockieren. Vor dem ersten Reset bleiben die bisherigen Datenpfade aktiv. Die App legt den neuen Datenstand selbst an.
5. App neu laden, Versionsnummer und Cloud-Status prüfen. Mit einem zweiten, normalen Konto die getrennten Menüs und eine Synchronisierung mit Testdaten prüfen. Keine Test-Resets in Produktion ausführen.

## Spark mit Firestore

**Menü → Team live** ist für Admins verfügbar. Mitarbeiter vorab über Zweck und Sichtbarkeit informieren. Pro UID gibt es ein Dokument unter `presence`. Darin stehen die Konto-E-Mail, der sichtbare Bereich, ggf. die geöffnete Linie und die Serverzeit. Bei mehreren Geräten zählt die letzte Meldung. Die Angabe bedeutet keine bestätigte Bearbeitung. Eingaben, Notizen und Passwörter sind ausgeschlossen.

Ein sichtbarer Tab sendet bei Bereichswechseln (mindestens zwei Sekunden Abstand) und sonst alle 75 Sekunden eine Meldung. Das ergibt bei acht Stunden etwa 384 Schreibvorgänge pro Tab zuzüglich der Wechsel. Bei geschlossenen Tabs oder Netzverlust verschwindet der Eintrag nach rund zwei Minuten aus der Ansicht. Das letzte Dokument bleibt bis zum Überschreiben oder Abmelden gespeichert. Es gibt keine Verlaufsdaten in dieser Sammlung. Die Adminansicht hört nur im geöffneten Zustand auf Änderungen. Firestore-Kontingente einschließlich Regelabfragen im Blick behalten. Keine Realtime Database erforderlich.

## Einen vollständigen Neustart ausführen

1. Die UID des Manager-Logins unter **Authentication → Users** prüfen. In **Firestore Database → Daten → members → eigene UID** das Feld `resetEnabled` auf den Boolean-Wert `true` setzen. Nur das vorgesehene Admin-Konto freigeben. Alle Konten mit der Kombination `role = admin` und `resetEnabled = true` haben Reset-Rechte. Mitarbeiter brauchen keine neuen Konten und keine Dokumente.
2. Im Feld-Manager **Menü → Betriebsdaten zurücksetzen** öffnen. Den Hinweis auf ungesendete Offline-Änderungen bestätigen. Nur dieser Browser muss online sein. Die App wartet auf seine eigenen ausstehenden Firestore-Schreibvorgänge.
3. Das Passwort des Manager-Kontos erneut bei Firebase bestätigen. Die App zählt anschließend die Dokumente der vier aktiven Sammlungen. Diese Zahlen sind eine Vorschau und können sich bis zum Umschalten noch ändern.
4. Den angezeigten Code eintippen, zehn Sekunden warten und die Schlussfrage bestätigen. Innerhalb von fünf Minuten abschließen. Bei einem Fehler zunächst den aktuellen Stand prüfen.
5. Die App lädt automatisch neu. Prüfen, ob Felder, Anzucht, Samenbestand und Bewegungen leer sind. Im Reset-Menü kann der vorherige Stand als JSON heruntergeladen werden. Anschließend `resetEnabled` wieder auf `false` setzen.

### Was passiert mit den Daten?

- **Leerer Start** für die 104 Linien einschließlich Behandlungen und Erntehistorie, Anzuchten, Samen und Bewegungen. Dieser vollständige Spark-Reset übernimmt kein Samenlager. Nutzerkonten, Rollen, Jahresarchive und vorhandene Sicherungen bleiben erhalten.
- **Automatische Sicherung** durch Sperren des bisherigen Datenstands. Alle bis zum Umschalten in der Cloud angekommenen Daten einschließlich der Protokolle bleiben dort. Es wird nichts physisch aus Firestore gelöscht. Die App bietet die letzten zehn Stände im Reset-Menü zum Download an. Für eine unabhängige Kopie das JSON separat aufbewahren. Alte Stände belegen weiterhin Speicher. Vorschau und Download verbrauchen Dokumentlesevorgänge. Spark-Kontingente beachten.
- **Offlinegeräte** erhalten beim nächsten Verbinden den aktiven Pfad. Alte Schreibvorgänge werden von den Regeln abgewiesen. Änderungen, die nie in der Cloud ankamen, fehlen in der Sicherung. V3.4 bewahrt den letzten lokalen Stand getrennt auf dem jeweiligen Gerät auf. Ein Admin kann ihn dort im Reset-Menü herunterladen, sofern der Browser ihn noch hat. Eine Abmeldung, das Löschen der Browserdaten oder ein weiterer Wechsel kann diese Kopie entfernen. V3.3 erkennt den Wechsel bereits, hat diese lokale Rettungsfunktion aber noch nicht. Ältere App-Versionen müssen aktualisiert werden. Niemand muss sich abmelden.
- **Wiederherstellung** bei Bedarf zuerst den aktuellen Stand exportieren und die Arbeit pausieren. Die gewünschte JSON-Datei mit **Menü → Sicherung importieren** als Admin einspielen. Dieser Import überschreibt die aktiven Daten in mehreren Schreibvorgängen. Danach den Cloud-Status prüfen. Den Zeiger `meta/reset` niemals manuell löschen oder zurücksetzen.

### Schutz und Grenzen

Die Firestore-Regeln prüfen Adminrolle, Freigabe, erneute Passwortanmeldung nach Beginn, Zeitfenster und Wartefrist. Das Umschalten von `meta/reset` auf einen neuen Pfad unter `datasets` und das unveränderliche Ereignis in `resetEvents` erfolgen gemeinsam in einer Transaktion. Eine alte Generation kann über die App nicht erneut aktiviert werden. Die bisherigen Sammlungen bleiben beim ersten Wechsel am alten Ort. Die Regeln müssen aktiv bleiben.

Der sichtbare Code und die Dialoge helfen gegen Versehen. Sie sind kein zweiter Faktor. Normale Mitarbeiter können weiterhin einzelne aktive Datensätze bearbeiten. Bei Wechsel von der bisherigen Variante keine Cloud Function bereitstellen. Eine früher separat bereitgestellte Function wird durch einen Git-Merge nicht entfernt.

## Lokale Prüfung

In `tests/firestore` mit Node.js 22 einmal `npm ci` ausführen. Im Repository-Stamm mit der Firebase CLI den lokalen Emulator starten.

```sh
firebase emulators:start --only firestore --project demo-bioverde
```

In einem zweiten Terminal aus dem Repository-Stamm testen.

```sh
cd tests/firestore
FIRESTORE_EMULATOR_HOST=127.0.0.1:8181 node --test reset.test.js
cd ../..
python -B tests/admin.py
```

Der Firestore-Test leert ausschließlich das lokale Demo-Projekt. Er verwendet simulierte Authentifizierungsdaten. Der Browser-Test verwendet Playwright, Chromium, simulierte Firebase-Antworten und gesperrte externe Netzwerkanfragen.
