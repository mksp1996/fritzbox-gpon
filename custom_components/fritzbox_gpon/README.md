# FRITZ!Box GPON

## Installation
1. Suche in HACS nach **FRITZ!Box GPON** und installiere die Integration aus dem offiziellen HACS-Katalog (ein manuell hinzugefügtes Repository ist nach Aktualisierung des Katalogs nicht mehr erforderlich).
2. Starte Home Assistant neu.
3. Füge **FRITZ!Box GPON** unter Einstellungen → Geräte & Dienste hinzu. Verwende einen FRITZ!Box-Benutzer mit Zugriff auf die Weboberfläche und TR-064.

## Dashboard
Die Integration registriert automatisch ein eigenständiges Cockpit **FRITZ!Box GPON** unter `/fritzbox-gpon-cockpit` in der Seitenleiste. Die Entitäts-IDs werden aus der Home-Assistant-Entity-Registry aufgelöst. Die Integration unterstützt einen FRITZ!Box-Konfigurationseintrag pro Home-Assistant-Instanz.

Bei einem Update bleibt ein eventuell vorhandenes altes Lovelace-Dashboard unter `/fritzbox-gpon` unverändert erhalten. Wenn du es nicht mehr benötigst, kannst du es selbst unter **Einstellungen → Dashboards** löschen.

## Glasfaser-Auslastung
Version 0.1.7 liest `http://<fritzbox>/api/v0/monitor/segment/0`, den internen Endpunkt der FRITZ!OS-Netzauslastungsseite. Sensoren stellen den letzten Messwert für die gesamte Downstream-/Upstream-Auslastung und den eigenen Anteil bereit. Historische Werte, Messintervall und Zeitstempel des letzten Samples stehen als Attribute zur Verfügung. Das beobachtete Messintervall beträgt 60 Sekunden. FRITZ!OS liefert Prozentwerte (z. B. 1,3 für 1,3 %), daher werden sie nicht mit 100 multipliziert.

Der Endpunkt ist intern und undokumentiert; AVM kann ihn ändern. Die Integration verwendet die Web-Login-Challenge-Response, um eine temporäre SID zu erhalten, und sendet diese als `Authorization: AVM-SID ...`. Wenn die Webanmeldung ausschließlich HTTPS verwendet oder sich Endpunkt/Authentifizierung ändern, können die Auslastungssensoren nicht verfügbar sein; die bestehenden TR-064-Sensoren funktionieren unabhängig davon weiter.

## Fehler melden

Nutze die [GitHub-Formulare](https://github.com/mksp1996/fritzbox-gpon/issues/new/choose) für Fehlerberichte und Verbesserungsvorschläge. Bitte nur bereinigte Protokolle veröffentlichen; keine Zugangsdaten, IP-Adressen, Sitzungs-IDs oder Seriennummern.

## Langzeitverlauf

Die Messwertkacheln öffnen Zeiträume bis zu 365 Tagen. Home Assistant speichert die ausgewählten Messwerte lokal, auch bei geschlossenem Cockpit. Die Aufzeichnung beginnt ab Version 0.1.92, ohne Import alter Browserdaten. Minuten-, Stunden- und Tagesaggregate enthalten nur beobachtete Messwerte; fehlende Intervalle bleiben Lücken. Weitere Details stehen in der [Projektbeschreibung](https://github.com/mksp1996/fritzbox-gpon#0192--langzeitüberwachung).

## Optischer Langzeittrend

Die Optik- und Diagnoseansichten zeigen die Änderung der validierten Signalreserve gegenüber einer kurzen oder älteren Referenz. Eine Warnung erfordert einen anhaltenden Rückgang von mindestens 1 dB bei ausreichenden vergleichbaren Messstunden. Die Lernphase dauert mindestens ungefähr vier Tage. Vorhandene Grenzwertalarme bleiben unabhängig; es werden keine Störungsmeldungen allein aufgrund des Trends versandt.

## Versionshinweise
- **0.1.93:** Langzeittrend und separate RX-/TX-Trendwarnungen; neue Reserve-Verlaufsdiagramme. Keine zusätzlichen Router-Abfragen.
- **0.1.92:** Dauerhafte lokale Messwertverläufe bis 365 Tage mit leseberechtigtem WebSocket-Abruf und begrenzter Speicherung. Keine zusätzlichen Abfragen oder Änderungen an bestehenden Entitäts-IDs.
- **0.1.91:** Automatische Python- und JavaScript-Regressionstests zusätzlich zu HACS und Hassfest; GitHub-Formulare für Fehlerberichte und Verbesserungsvorschläge. Keine Änderung der Messungen.
- **0.1.8:** Ergänzt aussagekräftige Warnmeldungen bei Fehlern beim Login bzw. Abruf der internen Glasfaser-Monitor-API.
- **0.1.9:** Korrigiert die FRITZ!OS-Webanmeldung. Für PBKDF2 wird der von AVM dokumentierte Response-Wert `salt2$hash2` verwendet; der Legacy-Fallback nutzt MD5 statt SHA-256.
- **0.1.10:** Korrigiert die Einheitenanzeige der Glasfaser-Verbindungsraten auf Gbit/s (2,5 Gbit/s Download und 1,25 Gbit/s Upload).
- **0.1.11:** Ergänzt die Lovelace-Dashboard-Vorlage mit Verbindungsraten, Auslastungsverläufen, optischen Signalwerten, GPON-/SFP-Details und Statistiken.
- **0.1.12:** Erstellt das FRITZ!Box-GPON-Dashboard beim Einrichten der Integration automatisch als eigenes Dashboard in der Home-Assistant-Seitenleiste.
- **0.1.13:** Ermittelt die tatsächlichen Entity-IDs dynamisch aus der Home-Assistant-Entity-Registry. Migriert das bestehende Dashboard einmalig und unterstützt dadurch auch umbenannte Sensoren und abweichende Entity-IDs.


## Speedtest 2.0

Im Reiter **Speedtest** stehen ab Version 0.1.94 das bisherige sparsame Standardprofil und drei Gigabit-Profile (3/5/10 Zielsekunden je Richtung) mit vier parallelen HTTP-Übertragungen zur Auswahl. Die Dauer ist ein Zielwert; pro Gigabit-Test sind maximal 600 MB Download und 300 MB Upload plus Proben und Protokoll-Overhead vorgesehen. Standard bleibt bei bis zu 97 MB. Standardprofil, Server und freiwilliger Zeitplan werden in den Integrationsoptionen eingestellt. Der HA-Host führt die Messung aus, nicht die FRITZ!Box oder der Browser. Messserver sehen die öffentliche IP-Adresse.

Der lokale Verlauf umfasst bis zu 365 Tage und maximal 1.500 erfolgreiche Messungen. Der Reiter zeigt die letzten 20 Ergebnisse und Statistiken für 30/90/365 Tage. Ein neuer Status- und Problem-Sensor bewertet die letzten drei vergleichbaren erfolgreichen Tests unterhalb von 80 % der gemeldeten Internet-Bandbreite in derselben Richtung. Fehlende Referenzen, wechselnde Profile oder Server sind nicht vergleichbar. Keine Aussage über die vertragliche Tarifleistung und kein automatischer Störungsversand. Weitere Details: [Speedtest 2.0](https://github.com/mksp1996/fritzbox-gpon#0194--speedtest-20).


## Automatische Monatsberichte

Ab Version 0.1.95 zeigt der Reiter **Berichte** für Administratoren eine Vorschau des laufenden UTC-Kalendermonats und bis zu zwölf automatisch lokal archivierte abgeschlossene Monate. Er umfasst gemessene Glasfaserwerte, vollständig bewertete Gesundheitswerte, Internetqualität und erfolgreiche Speedtests mit Mittel-, Minimum-, Maximum-, Messwerte- und Messtage-Angaben. Fehlende Daten werden nicht ergänzt; der beobachtete Aktiv-Anteil ist keine Uptime. Alte Daten werden nur übernommen, soweit sie noch in der lokalen Historie vorhanden sind. Historische Datenverbrauchswerte oder exakte Ausfalldauern werden nicht rekonstruiert.

JSON- und CSV-Download ohne IP-Adressen, Zugangsdaten, Seriennummern, ICMP-Ziele oder Messserver-Origins. Keine neuen Netzwerkabfragen und kein automatischer Versand. Weitere Details: [Monatsberichte](https://github.com/mksp1996/fritzbox-gpon#0195--automatische-monatsberichte).
