# BioVerde V3.3 einrichten

## Vor dem Merge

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

4. Erst dann V3.3 auf GitHub Pages freigeben. Die bisherigen Regeln blockieren die Abfrage von `meta/reset` und damit den Start der V3.3-Synchronisierung. Vor dem ersten Reset bleiben die bisherigen Datenpfade aktiv. Die App legt den neuen Datenstand selbst an.
5. App neu laden, Versionsnummer und Cloud-Status prüfen. Mit einem zweiten, normalen Konto die getrennten Menüs und eine Synchronisierung mit Testdaten prüfen. Keine Test-Resets in Produktion ausführen.

## Spark mit Firestore

**Menü → Team live** ist für Admins verfügbar. Mitarbeiter vorab über Zweck und Sichtbarkeit informieren. Pro UID gibt es ein Dokument unter `presence`. Darin stehen die Konto-E-Mail, der sichtbare Bereich, ggf. die geöffnete Linie und die Serverzeit. Bei mehreren Geräten zählt die letzte Meldung. Die Angabe bedeutet keine bestätigte Bearbeitung. Eingaben, Notizen und Passwörter sind ausgeschlossen.

Ein sichtbarer Tab sendet bei Bereichswechseln (mindestens zwei Sekunden Abstand) und sonst alle 75 Sekunden eine Meldung. Das ergibt bei acht Stunden etwa 384 Schreibvorgänge pro Tab zuzüglich der Wechsel. Bei geschlossenen Tabs oder Netzverlust verschwindet der Eintrag nach rund zwei Minuten aus der Ansicht. Das letzte Dokument bleibt bis zum Überschreiben oder Abmelden gespeichert. Es gibt keine Verlaufsdaten in dieser Sammlung. Die Adminansicht hört nur im geöffneten Zustand auf Änderungen. Firestore-Kontingente einschließlich Regelabfragen im Blick behalten. Keine Realtime Database erforderlich.

## Optionaler Reset mit Blaze

Die Cloud Function erfordert Blaze, ein Abrechnungskonto und Berechtigungen für das Deployment. Budgetwarnungen einrichten. Der Spark-Betrieb oben funktioniert unabhängig davon. `resetEnabled` bis zur fertigen Einrichtung auf **false** lassen.

1. Node.js 22 und die aktuelle Firebase CLI verwenden. Mit einem für das Projekt berechtigten Konsolenkonto anmelden. Das ist unabhängig vom Manager-Login.
2. In `functions/.env.bioverde-9488a` eine Zeile `RESET_ADMIN_UID=<UID des Manager-Kontos>` speichern. Diese Datei ist von Git ausgeschlossen und muss bei einem neuen Checkout lokal erstellt werden. Keine Service-Account-Schlüssel ins Repository legen.
3. Aus dem Repository ausführen.

   ```sh
   cd functions
   npm ci
   cd ..
   firebase deploy --only functions:managerReset --project bioverde-9488a
   ```

4. Erst nach erfolgreichem Deployment bei diesem Manager-Konto `resetEnabled` auf **true** setzen. Das Backend verlangt zusätzlich die konfigurierte UID, die Adminrolle, ein gültiges, nicht widerrufenes Firebase-Token und eine frische Anmeldung mit Passwort. Zum Sperren des Resets `resetEnabled` wieder auf **false** setzen.

### Ablauf und Grenzen

- Vorher auf allen Geräten V3.3 laden, ausstehende Änderungen synchronisieren, eine aktuelle JSON-Kopie sichern und die Arbeit pausieren. Ein Server kann ungesendete Änderungen fremder Offlinegeräte nicht sichern.
- Unter **Menü → Betriebsdaten zurücksetzen** ist die Übernahme des Samenbestands voreingestellt. Artikel und Bewegungen bleiben erhalten. Der bisherige Aussaatverbrauch wird pro Artikel als Ausgang übernommen, damit die Menge unverändert bleibt. Bei der zweiten Option startet auch das Samenlager leer.
- Nach der Passwortprüfung erstellt der Server eine komprimierte JSON-Sicherung unter `resetBackups`. Zahl der gespeicherten Dokumente prüfen, einmaligen Text eingeben, zehn Sekunden warten und abschließend bestätigen. Die Freigabe verfällt nach fünf Minuten. Bei Datenänderungen, defekter Sicherung oder zu großen Datenmengen wird abgebrochen. Grenzen sind 900.000 Base64-Zeichen für die Sicherung und 490 übernommene Lagerdokumente inklusive Sammelausgängen. Auch abgebrochene Vorbereitungen können Sicherungen hinterlassen.
- Eine Transaktion schreibt das unveränderliche Reset-Ereignis und schaltet `meta/reset` um. Die neue aktive Sammlung liegt unter `datasets/<Generation>/…`. Alte Versionen können den bisherigen Datenstand nicht mehr beschreiben. V3.3 lädt den neuen Stand ohne Abmeldung. Konten, Archive und bisherige Sicherungen bleiben erhalten. Das ist ein logischer Neustart. Alte Datensätze und ihre Protokolle bleiben im bisherigen Datenstand und in der Sicherung erhalten. Aufbewahrung und Kosten regelmäßig prüfen.
- Admins können die letzten zehn bestätigten Reset-Sicherungen unten im Reset-Menü herunterladen. Die App prüft dabei den SHA-256-Wert. Zur Wiederherstellung aktuelle Daten erneut exportieren, alle Geräte synchronisieren, Arbeiten pausieren und dann über **Menü → Sicherung importieren** die geprüfte Datei einspielen. Dieser bisherige Import überschreibt aktive Daten in einzelnen Schreibvorgängen. Anschließend Synchronisierung und Bestand prüfen. Nach dem ersten Reset V3.2 nicht ohne Datenmigration wieder einsetzen.
- Die Regeln schützen den Generationswechsel und die Reset-Sicherungen vor Client-Schreibzugriffen. Normale Bearbeiter können weiterhin einzelne Betriebsdokumente überschreiben. Die Einschränkung des bisherigen JSON-Imports auf das Adminmenü schützt vor Fehlbedienung. Schutz gegen gezielte Massenänderungen über eigene Clients erfordert zusätzlich serverseitige Fachoperationen.

## Lokale Prüfung

Nach `npm ci` im Verzeichnis `functions` im Repository-Stamm den Firestore-Emulator mit `firebase emulators:start --only firestore --project demo-bioverde` starten. In einem zweiten Terminal ausführen.

```sh
cd functions
FIRESTORE_EMULATOR_HOST=127.0.0.1:8181 node --test reset.test.js
cd ..
python -B tests/admin.py
```

Der Firestore-Test leert ausschließlich das lokale Demo-Projekt. Der Browser-Test verwendet Playwright, Chromium, simulierte Firebase-Antworten und gesperrte externe Netzwerkanfragen.
