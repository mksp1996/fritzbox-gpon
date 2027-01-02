# FRITZ!Box GPON

Eigenständige, inoffizielle Home-Assistant-Integration zur Überwachung der Glasfaser-Verbindung einer FRITZ!Box Fiber. Getestet mit der FRITZ!Box 5590 Fiber (GPON). Die Integration ergänzt vorhandene FRITZ!Box-Integrationen um GPON-spezifische Daten und ersetzt keine Core-Integration.

[![FRITZ!Box GPON in HACS oder Marketplace öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mksp1996&repository=fritzbox-gpon&category=integration)

**HACS-Katalog:** Seit dem 30. Dezember 2026 ist die Integration in den offiziellen Standardkatalog aufgenommen ([HACS-PR #17448](https://github.com/hacs/default/pull/17448)).

## Funktionen

- Optische RX-/TX-Signalwerte, Grenzwerte, GPON-/SFP- und OLT-Informationen
- Verbindungsstatus, Auslastung, Datenverkehr, Fehler- und Verbindungsstatistik
- Internet-Bandbreite, IP- und DNS-Informationen im separaten Internet-Reiter
- Eigenes Cockpit mit Verlauf, Gesundheitsindex, Diagnose und zwei Designs
- Optionaler Speedtest und optionale Störungsberichte; zusätzliche Netzabfragen sind konfigurierbar

[Installation](#installation) · [Fehler melden](https://github.com/mksp1996/fritzbox-gpon/issues)

**Datenschutz:** Die Router-Abfragen erfolgen lokal. Optionale ICMP- und Speedtest-Messungen kontaktieren konfigurierte Messziele; ein Störungsversand ist nur mit explizit konfiguriertem Home-Assistant-Skript möglich. Bitte keine unbereinigten Supportdaten, Zugangsdaten, IP-Adressen oder Sitzungs-IDs in öffentliche Issues kopieren.

## Mitwirken und testen

- [Fehler melden oder Verbesserung vorschlagen](https://github.com/mksp1996/fritzbox-gpon/issues/new/choose). Deutsch und Englisch sind willkommen.
- [Automatische Prüfungen](https://github.com/mksp1996/fritzbox-gpon/actions/workflows/validate.yaml): HACS, Hassfest, Python- und JavaScript-Regressionstests.

Die Tests verwenden synthetische Daten und teilweise nachgebildete Home-Assistant-Schnittstellen. Sie benötigen keine FRITZ!Box und lösen keinen echten Speedtest aus. Sie ersetzen keine Hardware- oder vollständigen Home-Assistant-Laufzeittests.

Lokal aus dem Repository-Hauptverzeichnis ausführen (Python 3.12/3.13, Node.js 24):

```bash
python -m pip install -r tests/requirements.txt
python -m compileall -q custom_components
python -m unittest discover -s tests -v
node --check custom_components/fritzbox_gpon/frontend/panel.js
node --test tests/test_*.js
```

## Lizenz und Marken

Der eigene Projektcode und die eigene Dokumentation stehen unter der [MIT-Lizenz](LICENSE). Marken, Logos und Inhalte Dritter, insbesondere AVM-/FRITZ!-Marken und -Grafiken, sind davon nicht erfasst; ihre Rechte verbleiben bei den jeweiligen Rechteinhabern. Diese Integration ist ein unabhängiges Community-Projekt und steht nicht in offizieller Verbindung zu AVM oder Home Assistant.

## 0.1.95 – Automatische Monatsberichte

- Neuer Cockpit-Reiter **Berichte** mit Monatsauswahl, laufender Vorschau und automatisch lokal gespeicherten abgeschlossenen Monaten. Die Integration prüft beim Start und anschließend stündlich, ob ein neuer abgeschlossener Monat mit vorhandenen Beobachtungen archiviert werden kann. Bis zu zwölf abgeschlossene Monate; bestehende archivierte Berichte bleiben unverändert. Monate ohne Messwerte werden nicht erfunden. Bereits vorhandene Tagesaggregate und erfolgreiche Speedtests können rückwirkend für noch nicht archivierte Monate verwendet werden; nicht mehr vorhandene Daten können nicht rekonstruiert werden.
- Monatsgrenzen sind ausdrücklich **UTC**, da die vorhandene Langzeithistorie UTC-Tagesaggregate speichert. Die Vorschau für den laufenden Monat wird bei Abruf aus vorhandenen Beobachtungen berechnet. „Archiviert“ bedeutet abgeschlossener Kalendermonat, nicht vollständige Datenerfassung.
- Messwerte: optische RX-/TX-Pegel und validierte Signalreserven, SFP-Temperatur, GPON-Leitungsraten, gemeldete Internet-Bandbreite, ICMP-Ping/Jitter/Paketverlust sowie der vollständig bewertete Gesundheitsindex. Mittelwert, Minimum, Maximum, Anzahl beobachteter Messwerte und Tage mit mindestens einer Beobachtung. Zusätzlich wird ab diesem Update der Anteil aktiv gemeldeter Glasfaserstatus unter den gültigen Beobachtungen aufgezeichnet (0/100 % je Beobachtung); keine ermittelte Uptime oder Ausfalldauer. Fehlende Werte bleiben unbekannt. Die Mittelwerte sind Mittel der beobachteten Werte, nicht zeitgewichtet. Bei Ziel- oder Quellenwechsel kann die verwendete Historie kürzer sein.
- Erfolgreiche Speedtests mit Anzahl, Mittel/Minimum/Maximum und Messtagen für Download, Upload, HTTP-Latenz/-Jitter und gültige Bandbreitenanteile. Profile und Messserver werden zusammengefasst; keine Messannahmen über den Tarifvertrag. Vorhandene Zähler für aktuellen Datenverbrauch werden nicht rückwirkend zu historischen Monatsverbräuchen oder Ausfallzeiten umgedeutet.
- Berichte können lokal als JSON oder CSV heruntergeladen werden. Zugriff über authentifizierte WebSocket-API ausschließlich für Administratoren, getrennte persistente Speicherung pro Integration, Entfernung mit der Integration. Export enthält aggregierte Werte, Zeitraum und Erstellungszeit; keine IP-Adressen, Zugangsdaten, Seriennummern, ICMP-Ziele oder Messserver-Origins. Kein automatischer Versand an Dritte und keine zusätzlichen Routerabfragen, ICMP-Proben oder Speedtests. Panel-Cache aktualisiert.

## 0.1.94 – Speedtest 2.0

- Neuer Profilwähler im Cockpit und in den Integrationsoptionen: **Standard** (bisherige Einzelverbindung, bis 97 MB Nutzdaten je Test) oder **Gigabit 3/5/10** (Zielsekunden je Richtung mit vier parallelen HTTP-Übertragungen). Bestehende Installationen behalten das Standardprofil, manuelle Auswahl gilt für Messungen aus dem Cockpit und ändert nicht das Standardprofil; der HA-Dienst `fritzbox_gpon.run_speedtest` akzeptiert optional `profile: standard | gigabit_3 | gigabit_5 | gigabit_10`. Serverauswahl und optionale automatische Messung (6–168 h) bleiben erhalten. Automatik startet nicht ungefragt und verwendet das konfigurierte Standardprofil.
- Gigabit-Messung mit adaptiven Datenblöcken und gemeinsamer Zeitmessung pro abgeschlossener Runde (aggregierte Bytes / Summe der Rundenzeiten; keine Addition einzelner Verbindungsraten). Synthetische Upload-Daten werden vor jeder Runde außerhalb der Ereignisschleife erzeugt. Maximal 600 MB Download + 300 MB Upload pro Gigabit-Test, zuzüglich Serverproben und Protokoll-Overhead. Zielzeit ist kein garantiertes Intervall: abgeschlossene Runden, Datenlimit und maximal 16 Runden pro Richtung können abweichen; Gesamttimeout 90 s, mindestens fünf Minuten zwischen Tests. Fehler brechen die parallelen Transfers ab. Messserver sehen die öffentliche IP-Adresse. Nur ausdrücklich autorisierte kompatible Messserver verwenden.
- Fortschrittsanzeige für Serverauswahl, Latenz, Download und Upload mit letzter Zwischenrate nach einer abgeschlossenen Runde; erfolgreiche Sensorwerte bleiben bei laufendem oder fehlgeschlagenem Test erhalten. Vier parallele HTTP-Streams sind insbesondere für schnelle Anschlüsse gedacht, garantieren aber keine bestimmte Messgenauigkeit. Messung vom HA-Host, abhängig von dessen Leistung, Netzlast und Server; kein Nachweis der vertraglichen Tarifleistung.
- Lokaler Verlauf bis zu 365 Tage und maximal 1.500 erfolgreiche Tests (vorhandene gültige Messungen werden übernommen). Weiterhin nur die letzten 20 Tests als Detailverlauf in den Entitätsattributen; kompakte Statistik für 30/90/365 Tage (Anzahl, Mittelwert, Minimum und Maximum aller gespeicherten beobachteten Werte, alle Profile/Server zusammen, Auswertung bei Start und erfolgreichem Test). Der letzte erfolgreiche Einzelwert bleibt auch ohne neue Messungen erhalten.
- Neuer Statussensor und Problem-Binärsensor für drei vergleichbare erfolgreiche Tests: gleicher Messserver, gleiches Profil, identische gültige von der FRITZ!Box gemeldete Download-/Upload-Referenzwerte; dieselbe Richtung muss dreimal unter 80 % liegen. Ohne drei vergleichbare Tests bleibt der Problem-Sensor unverfügbar. Bewertet die letzten drei gespeicherten Erfolge, nicht eine laufende Überwachung oder den vertraglichen Tarif. Alte Messungen ohne gespeicherte Referenz sind nicht vergleichbar. Die 80-%-Schwelle ist eine eigene Heuristik und löst keine automatischen Störungsberichte aus.
- Bestehende Entity-IDs, Serverauswahl, Admin-Berechtigung, Opt-in der Automatik und bisherige Messmethode bleiben erhalten. Panel-Cache aktualisiert.

## 0.1.93 – Intelligente optische Trenderkennung

- Optischer Langzeittrend in Übersicht/Statistik, Optik und Diagnose; getrennt für RX und TX. Vier neue Sensoren (je Status und Änderung der Signalreserve in dB) sowie drei Problem-Binärsensoren (RX, TX und kombiniert) für Automatisierungen. Bestehende Entity-IDs und Warnungen bleiben unverändert.
- Verwendet ausschließlich die aktuelle, validierte RX-/TX-Signalreserve aus der optischen Diagnose (Abstand zum nächsten gemeldeten Leistungsgrenzwert). Keine veralteten fiberStats-Grafikwerte und keine universellen Grenzwerte. Neue Verlaufsdiagramme der Reserve bis 365 Tage. Bei Wechsel der Messquelle oder des Grenzwertpaars beginnt nur die betreffende Vergleichsreihe neu; vorhandene sonstige Historien bleiben erhalten.
- Vergleicht den Median der beobachteten Stundenmittel der letzten 24 abgeschlossenen Stunden mit dem Median der unmittelbar vorhergehenden 72 Stunden (mindestens 12 beobachtete Stunden in jedem der drei 24-h-Abschnitte). Zusätzlich wird, sofern vorhanden, eine ältere Woche verglichen (7–14 Tage vor Beginn des aktuellen 24-h-Fensters, mindestens fünf Tage mit je 12 beobachteten Stunden). Pro Stunde genügt eine gültige Beobachtung; es handelt sich nicht um vollständige Zeitabdeckung. Im aktuellen Fenster müssen in jedem 6-h-Abschnitt mindestens drei Stunden beobachtet worden sein.
- Warnung bei einem Rückgang der Reserve von mindestens 1 dB und mindestens drei der vier aktuellen 6-h-Mediane mindestens 1 dB unter der Referenz. Bei kurzfristiger Auffälligkeit nur „Beobachten“. Die Anzeige nennt die relevantere Referenz (bestätigter Rückgang zuerst, dann größere Abnahme). Negative Änderungen zeigen eine geringere Reserve an. Vergleichsfenster gleiten mit der Zeit; eine Stabilisierung auf niedrigerem Niveau kann die Trendwarnung beenden, absolute Grenzwertalarme bleiben unabhängig aktiv.
- Lernphase mindestens ca. vier Tage für die kurze Referenz; keine Übernahme älterer Rohpegel, da deren Messquelle und Grenzwerte nicht geprüft werden können. Bei fehlender gültiger aktueller Messung oder zu geringer Datenabdeckung keine Entwarnung; der kombinierte Problem-Sensor meldet dennoch eine bestätigte Warnung einer Richtung. Keine automatischen Störungsberichte allein aus Trends, keine zusätzliche Router-Abfrage. Die 1-dB-Regel ist eine Integrationsheuristik, kein offizieller GPON-Standard und kein Nachweis für eine bestimmte Störungsursache.

## 0.1.92 – Langzeitüberwachung

- Dauerhafte, lokale Messwertaufzeichnung in Home Assistant für optische RX-/TX-Pegel, GPON-Leitungsraten, Internet-Bandbreite, SFP-Temperatur, ICMP-Ping/Jitter/Paketverlust und vollständig bewerteten Gesundheitsindex (100 % Datenabdeckung). Keine zusätzlichen Router-Abfragen, ICMP-Proben oder Speedtests.
- Klick auf die Messwertkacheln öffnet den Verlauf mit 15 Minuten, 1, 6 und 24 Stunden, 7, 30 oder 365 Tagen. Im Optik-Reiter ist die SFP-Temperatur anklickbar, in der Gesundheitskarte steht ein zusätzlicher Langzeitverlaufsbutton zur Verfügung. Die bestehenden 24-Stunden-Gesundheitspunkte bleiben unverändert.
- Pro Messgröße höchstens eine gültige Beobachtung je UTC-Minute; Minutenwerte für 24 Stunden, Stundenaggregate für 30 Tage, Tagesaggregate für 365 Tage. In der 24-Stunden-Ansicht werden Fünf-Minuten-Mittel angezeigt. Mittelwerte sind Mittel beobachteter Werte (nicht zeitgewichtet), Minima/Maxima bleiben erhalten, Zeiträume können an Intervallgrenzen geringfügig abweichen. Fehlende Intervalle werden nicht verbunden oder mit Nullen gefüllt; aggregierte Intervalle können unvollständig sein. Optische Sensorwerte verwenden weiterhin ihre bisherigen Datenquellen einschließlich optionaler FRITZ!OS-Fallbacks.
- Eigene begrenzte lokale Speicherung pro Integration, unabhängig von Recorder und geöffnetem Browser; regelmäßiges Speichern etwa alle fünf Minuten bei neuen Beobachtungen und beim Entladen. Bei unerwartetem Stromausfall können die letzten noch nicht gespeicherten Beobachtungen fehlen. Beginnt ab Installation; bisheriger Browser-Verlauf wird nicht rückwirkend importiert. ICMP-Verlauf wird bei Zielwechsel neu begonnen. Der konfigurierte ICMP-Zielwert dient nur lokal zur Trennung der Messreihen.
- Abruf über authentifizierte Home-Assistant-WebSocket-API mit Leseberechtigung für die jeweilige registrierte Entität; keine großen Verlaufsattribute an Sensoren, keine externe Übertragung. Beim Entfernen der Integration wird deren eigener neuer Messwertverlauf gelöscht.
- 24-Stunden-Statistiken im Cockpit verwenden nun die serverseitigen Beobachtungen. Datenverbrauchs-, FRITZ!OS-Auslastungs-, Speedtest- und Diagnosehistorien behalten ihre bestehenden Speicher- und Darstellungsmethoden. Keine Änderungen an bestehenden Entity-IDs oder Messwertdefinitionen; Panel-Cache aktualisiert.

## 0.1.91 – Qualität und Stabilität

- Automatische Python-Regressionstests mit Python 3.12 und 3.13 sowie JavaScript-Regressionstests mit Node.js 24 bei Pushes und Pull Requests; HACS und Hassfest bleiben bestehen.
- GitHub-Formulare für Fehlerberichte und Verbesserungsvorschläge mit Datenschutz-Hinweisen.
- Keine Änderung an Sensoren, Messungen oder Dashboard-Funktionen.

## 0.1.90 – HACS-Katalog und Abschluss der erneuten Anmeldung

- Erfolgsmeldung nach der erneuten Anmeldung auf Deutsch und Englisch ergänzt.
- Dokumentation für die Installation aus dem offiziellen HACS-Katalog aktualisiert.
- Keine Änderung an Sensoren, Messungen oder Dashboard-Funktionen.

## 0.1.89 – HACS-Review: sichere Einrichtung und effizientere Abfragen

- Passwortfeld bei der Ersteinrichtung maskiert, wie bei der erneuten Anmeldung.
- Bestehende Lovelace-Dashboards werden nicht mehr automatisch gelöscht oder verändert.
- PBKDF2-Hashing außerhalb der Ereignisschleife; eine gemeinsame FRITZ!OS-Websitzung pro Abfragezyklus.
- Eine FRITZ!Box pro Home-Assistant-Instanz für diese Integration, damit das Cockpit keinen doppelten Pfad belegt. Bestehende Sensoren und der Cockpit-Pfad bleiben unverändert.

## 0.1.88 – Erneute Anmeldung bei Authentifizierungsfehlern

- Home Assistant bietet bei einem Authentifizierungsfehler eine erneute Anmeldung an.
- Neue Zugangsdaten werden lokal über die vorhandene TR-064-Verbindung geprüft; die optionale Webanmeldung wird ebenfalls geprüft, sofern erreichbar.
- Bei Erfolg wird derselbe Eintrag aktualisiert und neu geladen. Sensor-IDs und Optionen bleiben erhalten.
- Falsche Zugangsdaten und Verbindungsfehler werden getrennt angezeigt. Die bisher gespeicherten Zugangsdaten bleiben bei fehlgeschlagener Prüfung unverändert.

## 0.1.87 – Vorbereitung für HACS / Marketplace

- Automatische HACS- und Hassfest-Validierung ohne ignorierte Prüfungen.
- Integrationsmetadaten um Maintainer, Issue-Tracker, Netzwerk-Kategorie und lokale Konnektivität ergänzt.
- README um Projektbeschreibung und direkten Installationslink erweitert; MIT-Lizenz für den eigenen Projektcode ergänzt.
- Hassfest-Konformität: HTTP-Abhängigkeit, ICMP-Mindestversion statt festem Pin, explizite Config-Entry-Konfiguration und 256 × 256 px Integrationssymbol.
- Panel-Cache aktualisiert. Keine Änderung der Sensoren, Messungen oder Dashboard-Funktionen.
- Katalogaufnahme war zum Zeitpunkt dieses Releases noch nicht bestätigt.

## 0.1.86 – Verbindungsorientiertes Router-Design

- Überarbeitet die Ansicht **Router kompakt** mit eigenständiger dunkelblauer Kopfleiste, Verbindungsgrafik am Anfang der Übersicht und getrennten Bereichen für Glasfaser-Verbindung, Modem/SFP und OLT/Netzbetreiber.
- Gesundheitsindex samt Verlauf und bisherige Messwerte bleiben in der Übersicht weiter unten sowie im Diagnose-Reiter erhalten. Internet-Tarif, IP-Adressen und DNS bleiben ausschließlich im Internet-Reiter.
- Das gewählte Design bleibt gespeichert; der laufende Reiter bleibt beim Wechsel geöffnet. Die Standardansicht Modern behält ihre Anordnung.
- Verbindungsdiagramm färbt die Leitung in Router kompakt nur bei explizit aktivem Glasfaserstatus grün, bei inaktivem Status rot, sonst neutral.
- Panel-Cache aktualisiert.

## 0.1.85 – Umschaltbares Dashboard-Design

- Design-Auswahl oben im Cockpit: **Modern** (bisherige Standardansicht) und **Router kompakt** (eigenständige, an Router-Oberflächen angelehnte Darstellung mit klaren Konturen, kompakteren Karten und seitlicher Navigation auf breiten Bildschirmen).
- Sofortiger Wechsel ohne Neuladen. Die Auswahl wird lokal je Browser, Home-Assistant-Benutzer und Integrationsinstanz gespeichert; kein geräteübergreifender Abgleich. Bei nicht verfügbarem Browserspeicher gilt der Wechsel bis zum Neuladen.
- Alle Reiter, Sensoren, Diagramme und Bedienelemente bleiben unverändert nutzbar; keine zusätzlichen Router-Abfragen. Beide Designs unterstützen schmale Bildschirme und den dunklen Systemmodus.
- Panel-Cache aktualisiert.

## 0.1.84 – Größeres Gesundheitsdiagramm
- Korrigiert den 24-Stunden-Verlauf der Glasfaser-Gesundheit: Diagrammhöhe 220–320 px statt der globalen 20-px-SVG-Icon-Höhe, volle verfügbare Breite und feste, gut lesbare Achsenbeschriftungen auf Desktop und Smartphone.
- Fünf Zeit- und Wertmarken, einzelne historische Messpunkte mit Zeit und Punktzahl beim Überfahren; fehlende Werte bleiben Lücken. Keine Änderung der Messung, Bewertung oder gespeicherten Historie.
- Panel-Cache aktualisiert.

## 0.1.83 – Glasfaser-Gesundheitsindex

- Neuer Gesundheitsindex von 0 bis 100 Punkten auf der Übersichts- und Diagnoseseite; fünf Einzelbewertungen mit Begründungen und Empfehlungen, Datenabdeckung sowie Status. Drei neue Sensoren: Gesundheitsindex, Datenabdeckung und Gesundheitsstatus.
- Gewichtung: optische Signalqualität 30 %, beobachtete Verbindungsstabilität 25 %, Paketfehler 15 %, ICMP-Latenz/-Paketverlust 20 %, Speedtest 10 %. Die Integration definiert diese Heuristik selbst, kein offizieller GPON-Standard und kein Nachweis eines Providerfehlers.
- Optik verwendet ausschließlich vorhandene validierte RX-/TX-Diagnosen (normal 100, Warnung 60, kritisch 0). Stabilität bewertet den expliziten Status und zieht für erkannte Neusynchronisierungen in den letzten 24 Stunden jeweils 20 Punkte ab; keine Hochrechnung auf unbeobachtete Zeiten. Paketfehler: Differenz zweier aufeinanderfolgender gültiger Zählerstände mit Verkehr, Fehler/(Pakete+Fehler) als Näherungswert; 20 Punkte Abzug je Prozentpunkt, begrenzt auf 0–100. Keine Wertung bei Zählerrückgang, erkanntem Reset, Messlücke oder fehlendem Verkehr.
- ICMP nur bei aktueller Probe (maximal 180 Sekunden alt), bewertet Verlust, Ping und Jitter; fehlende Antwort des Prüfziels ist kein Beweis für einen Internetausfall. Speedtest nur nach erfolgreicher Messung mit beiden Referenzwerten in den letzten 24 Stunden; Mittel der auf 100 % begrenzten Download-/Upload-Anteile.
- Fehlende oder veraltete Messbereiche werden aus der gewichteten Bewertung ausgeschlossen; die Datenabdeckung entspricht der Summe der ausgewerteten Gewichte. Unter 50 % keine Gesamtbewertung, außer bei bekanntem kritischem optischem Zustand bzw. explizit inaktiver Glasfaser. Eine optische Grenzwertverletzung begrenzt den Index auf 24 Punkte, inaktive Glasfaser auf 0. Teilbewertung wird separat kenntlich gemacht.
- Bewertungsskala: 90–100 sehr gut, 75–89 gut, 50–74 verbesserungswürdig, 25–49 schlecht, 0–24 kritisch. Konfigurierbare Warnschwelle (Standard unter 75) und kritische Schwelle (Standard unter 50) beeinflussen den Statussensor, nicht die Berechnung. Keine automatische Störungsmeldung anhand dieses Index.
- Lokal gespeicherter Verlauf mit höchstens 144 10-Minuten-Messpunkten (24 Stunden, letzter Wert je Intervall); Anzeige mit Datenabdeckung, fehlende Werte bleiben Lücken. Home-Assistant-Recorder kann den Sensor unabhängig davon aufzeichnen.
- Keine zusätzlichen Router-Abfragen, ICMP-Proben oder Speedtests. Panel-Cache aktualisiert.

## 0.1.82 – Speedtest-Serverauswahl

- Automatische oder manuelle Serverauswahl in den Integrationsoptionen; zusätzlich Auswahl im Speedtest-Reiter für den nächsten manuellen Test. Der konfigurierte Standard gilt für geplante Tests.
- Cloudflare ist weiterhin der einzige vorgegebene öffentliche Messserver. Bis zu drei eigene, ausdrücklich autorisierte HTTPS-Messserver können als Origin (z. B. `https://speed.example.com`) hinterlegt werden. Sie müssen die [Cloudflare Worker Speedtest API](https://github.com/cloudflare/worker-speedtest-template) implementieren: GET `/down?bytes=N` liefert exakt N Bytes, POST `/up` nimmt Testdaten an und bestätigt nach Empfang. Keine beliebigen Webseiten oder reinen Downloadserver verwenden.
- Automatik prüft die konfigurierten Kandidaten mit kleinen HTTP-Download-/Upload-Proben (höchstens 5 Sekunden pro Server) und wählt den erreichbaren Kandidaten mit der niedrigsten medianen HTTP-Latenz. Ohne eigene Server steht nur Cloudflare zur Wahl. Kein zweiter Volltest bei einer später fehlgeschlagenen Messung; Datenvolumen und Sperrzeit bleiben begrenzt.
- Neuer Sensor „Speedtest Messserver“ sowie Serverangabe pro erfolgreichem Test im Verlauf. Bestehende Messwerte bleiben erhalten; bisherige Messungen stammen von Cloudflare.
- Server werden nur bei aktiv ausgelöstem Speedtest kontaktiert, nicht bei Konfiguration oder Systemstart. Die Messziele sehen die öffentliche IP-Adresse; nur ausdrücklich zugelassene eigene Server hinzufügen. Zusätzliche Anbieter wie Telekom oder Hetzner sind mangels verifizierter, geeigneter Upload-Schnittstelle nicht fest eingebaut.
- Panel-Cache aktualisiert.

## 0.1.81 – Integrierter Speedtest

- Neuer Cockpit-Reiter **Speedtest** mit manuellem Start (Administrator), Download, Upload, HTTP-Latenz und HTTP-Jitter, Status, letzter erfolgreicher Messung und lokal gespeicherten letzten 20 erfolgreichen Tests.
- Acht neue Sensoren inklusive Vergleich zur von der FRITZ!Box gemeldeten maximalen Internet-Bandbreite (kein GPON-Leitungsraten-Vergleich). Bei fehlender Referenz bleibt der prozentuale Wert unbekannt; Werte über 100 % sind möglich.
- Standardmäßig keine automatischen Geschwindigkeitstests. Optional in den Integrationsoptionen aktivierbar (6–168 Stunden, Standard 24 Stunden; erste Messung nach Ablauf des Intervalls). Der manuelle HA-Dienst `fritzbox_gpon.run_speedtest` benötigt die Config-Entry-ID (`entry_id`) und Admin-Berechtigung. Keine parallelen Messungen, mindestens fünf Minuten Abstand; keine automatischen Wiederholungen bei Fehlern.
- Die Messung erfolgt vom Home-Assistant-Host über HTTPS zu [Cloudflare](https://github.com/cloudflare/speedtest) mit synthetischen Testdaten, bis zu 61 MB Download und 36 MB Upload je Test (zuzüglich Protokoll-Overhead), maximal 90 Sekunden. Cloudflare sieht die öffentliche IP-Adresse. Keine FRITZ!Box-Zugangsdaten oder Diagnoseberichte werden an den Messserver übermittelt.
- Die Messung verwendet eine einzelne HTTP-Verbindung mit ansteigenden Transfergrößen. Ergebnis ist eine Annäherung an die verfügbare Bandbreite, abhängig von Home-Assistant-Hardware, LAN, Netzlast und Messziel; besonders Gigabit-Anschlüsse können unterschätzt werden. HTTP-Latenz/Jitter sind keine ICMP-Werte. Kein rechtsverbindlicher Bandbreitennachweis.
- Ein fehlgeschlagener Test behält die letzten erfolgreichen Werte; Status zeigt den Fehler. Kein Speedtest beim Laden, bei Sensoraktualisierung, im Störungsfall oder bei deaktivierter Automatik. Panel-Cache aktualisiert.

## 0.1.79
- Diagnose-Reiter um Störungsmeldung erweitert: automatische lokale Berichte nach wiederholt beobachteter Störung, manuelle Meldung (nur Administratoren), Status, Warteschlange und Download des letzten Berichts.
- Standardmäßig lokale Berichte nach mindestens 5 Minuten bestätigter kritischer Diagnose. Dauer und optionale Warnungsstufen in den Integrationsoptionen konfigurierbar; keine automatische Meldung allein durch fehlende Messwerte. ICMP ohne Antwort ist kein Beweis für einen Internetausfall. Die Bestätigung benötigt wiederholte Beobachtungen der relevanten Datenquelle, nicht allein einen Zeitablauf.
- Freiwilliger automatischer Versand über ein explizit konfiguriertes Home-Assistant-Skript; standardmäßig deaktiviert und kein vorgegebener Empfänger. Manuelles Melden bei konfiguriertem Skript übergibt ebenfalls einen Bericht, andernfalls bleibt er lokal. Das Skript erhält die Variablen `message` (JSON-Bericht) und `report_id` (zufällige Bericht-ID zur Deduplizierung).
- Berichte enthalten Status, verfügbare aktuelle optische Messwerte und ICMP-Werte, Messstatistik und beobachtete Ereignisse; keine IP-Adressen, Router-/Kundenkennungen, Zugangsdaten oder Rohprotokolle. Lokales HA-Ereignis `fritzbox_gpon_fault_report` mit `report` bei Erstellung, auch ohne Versand.
- Pro bestätigter Störungsphase ein automatischer Bericht bis zur beobachteten Erholung der betreffenden Datenquelle. Manuelle Meldungen höchstens alle 5 Minuten. Bis zu 10 zu versendende Berichte werden lokal gespeichert; Wiederholungsversuche frühestens nach 5 Minuten, höchstens 24 Stunden ab Erstellung bei laufender Integration. Voller Speicher: neuer Bericht bleibt lokal; abgelaufene, nach Deaktivierung nicht mehr autorisierte oder auf ein anderes Skript konfigurierte ausstehende Meldungen werden verworfen. Bei Neustart wird eine nicht bestätigte Störung neu beobachtet.
- Eine erfolgreiche Skript-Ausführung ist keine Empfangsbestätigung des Anbieters; Fehler müssen im Skript weitergegeben werden, damit erneut versucht wird. Bei unklarer Zustellung/Neustart sind Duplikate trotz interner Deduplizierung möglich. Keine zusätzlichen FRITZ!Box-/ICMP-Abfragen; Panel-Cache aktualisiert.

### Störungsversand einrichten (optional)
1. Beim Internetanbieter einen zulässigen Empfangsweg für Störungsberichte klären. Die Integration besitzt keine Telekom-Ticketschnittstelle und sendet nichts an eine fest hinterlegte Adresse.
2. In Home Assistant ein eigenes Skript erstellen, das die Variable `message` mit dem gewünschten, bereinigten Bericht an den eingerichteten Empfänger übermittelt. Zum Beispiel für eine bereits vorhandene Notify-Entität (Platzhalter durch die eigene Entität ersetzen):
   ```yaml
   alias: GPON Störungsmeldung
   mode: queued
   fields:
     message:
       name: Diagnosebericht
       required: true
     report_id:
       name: Bericht-ID
   sequence:
     - action: notify.send_message
       target:
         entity_id: notify.eigener_empfaenger
       data:
         message: "{{ message }}"
   ```
3. In den GPON-Integrationsoptionen die tatsächliche Skript-ID (z. B. `script.gpon_storungsmeldung`) angeben. Automatischen Versand erst nach erfolgreichem manuellen Test und Prüfung des Empfängers aktivieren. Mit leerer Skript-ID wird nichts extern versandt. Für andere Benachrichtigungssysteme oder Webhooks kann das eigene Skript entsprechend angepasst werden.
4. Bei vollständigem Internetausfall kann auch der Versand scheitern. Die Integration versucht eine erneute Übergabe nach der Wartezeit, sofern das Skript einen Fehler meldet. Bei Bedarf kann ein separat angebundener Versandweg genutzt werden.

## 0.1.78
- Neuer Cockpit-Reiter „Diagnose“ mit Verbindungsdiagnose, ICMP-Qualitätswarnungen, Qualitätsstatistik, Statusereignissen und lokalem bereinigtem JSON-Export.
- Eine zusätzliche Verbindungsdiagnose und drei Problem-Binärsensoren für erhöhten durchschnittlichen Ping (ab 50 ms), Jitter (ab 15 ms) und Paketverlust (> 0 %). Die Diagnose unterscheidet FRITZ!Box-Glasfaserstatus, optische Grenzwerte und ICMP-Proben. Ein nicht erreichbares Prüfziel beweist keinen Internetausfall; fehlende Werte führen nicht zur Entwarnung.
- 18 zusätzliche Statistiksensoren für 24 Stunden, 7 Tage und 30 Tage: Anteil erreichbarer Messrunden, durchschnittlicher Paketverlust, Ping und Jitter, beobachtete Phasen ohne Antwort und geschätzte Zeit zwischen aufeinanderfolgenden Proben ohne Antwort. Stundenbasierte Zeitfenster können um bis zu eine Stunde abweichen; keine rückwirkenden Daten, keine Hochrechnung auf unbeobachtete Zeiten. Lücken von mehr als 150 Sekunden, Fehler und Neustarts werden nicht als durchgehender Ausfall gezählt. Historie wird beim Wechsel des ICMP-Prüfziels neu begonnen.
- Speichert kompakte Stundenaggregate (maximal 721 Stunden) und bis zu 20 Statusänderungen je Integration lokal in Home Assistant; Anzeige/Export der letzten 12. Der Export enthält ausschließlich ausgewählte Statuswerte, numerische Messstatistik und Ereigniszeitpunkte, keine IP-Adressen, IDs, Zugangsdaten oder Router-Rohprotokolle.
- Keine zusätzlichen FRITZ!Box- oder ICMP-Abfragen. Bestehende Sensoren und Tabs unverändert; Panel-Cache aktualisiert.

## 0.1.77
- Korrigiert den Button „Sensoren“: öffnet jetzt die native Home-Assistant-Gerätedetailseite der FRITZ!Box GPON mit Geräteinformationen, aktuellen Sensorwerten und Aktivität statt der gefilterten Entitätenliste.
- Geräte-ID aus der Home-Assistant-Geräteregistrierung anhand der GPON-Gerätekennung ermittelt. Fehlende oder mehrdeutige Zuordnung blendet den Button aus. Panel-Cache aktualisiert; bestehende Sensoren und Navigation unverändert.

## 0.1.76
- Neuer Button „Sensoren“ in der Kopfleiste des Cockpits: öffnet die native Home-Assistant-Entitätenliste, gefiltert nach der aktuell registrierten FRITZ!Box-GPON-Integration. Nur für Administratoren sichtbar, mit dynamischer Config-Entry-ID statt fest kodierter Entity-IDs.
- Mobile Navigation bleibt bei Live-Aktualisierungen erhalten. Panel-Cache aktualisiert; keine Änderungen an Sensoren oder Datenquellen.

## 0.1.75
- Ergänzt sieben Sensoren für aktuellen (letzte erfolgreiche Antwort), durchschnittlichen, minimalen und maximalen Ping, Jitter, Paketverlust und Qualitätsstatus sowie einen Erreichbarkeits-Binärsensor für das konfigurierte ICMP-Prüfziel. Werte gelten für die letzte Messrunde (5 Pakete); Jitter ist die mittlere absolute Laufzeitdifferenz aufeinanderfolgender erfolgreicher Antworten.
- Unabhängige asynchrone ICMP-Abfrage alle 60 Sekunden von Home Assistant aus, standardmäßig an 1.1.1.1 (Cloudflare). In den Integrationsoptionen kann eine andere numerische IPv4-/IPv6-Unicast-Adresse gesetzt oder die Überwachung deaktiviert werden. Kein FRITZ!Box-Passwort, keine Support-Daten und kein Nutzdatenverkehr werden an das Prüfziel gesendet. ICMP benötigt lokale Socket-Unterstützung; bei fehlender Berechtigung oder nicht gesendeten Paketen bleiben die Werte nicht verfügbar.
- Bewertungsregeln der Integration: Warnung bei einem Paketverlust über 0 %, durchschnittlichem Ping ab 50 ms oder Jitter ab 15 ms; kritisch ab 40 % Verlust, 100 ms Ping oder 30 ms Jitter. Bei 100 % Verlust lautet der Status „Keine Antwort“, Ping/Jitter sind nicht verfügbar; Jitter benötigt mindestens zwei Antworten. Eine Antwort belegt nur Erreichbarkeit des gewählten Ziels, ein fehlender ICMP-Reply keinen sicheren Internetausfall. Die Messung schließt auch das lokale Netzwerk ein.
- Neuer Qualitätsbereich im Internet-Reiter; Klick auf Ping, Jitter und Paketverlust öffnet das bestehende lokale Cockpit-Verlaufsdiagramm (Aufzeichnung bei geöffnetem Cockpit, getrennt nach Ziel). Home Assistant kann die Messwerte unabhängig davon in Recorder speichern. Panel-Cache aktualisiert; bestehende GPON-Sensoren unverändert.
- Abhängigkeit: [icmplib 3.0.4](https://github.com/ValentinBELYN/icmplib/releases/tag/v3.0.4).

## 0.1.74
- Ergänzt fünf Sensoren: RX-/TX-Signalreserve in dB (vorzeichenbehafteter kleinster Abstand zur unteren oder oberen optischen Leistungsgrenze), RX-/TX-Signalstatus und optischer Qualitätsstatus.
- Sechs Binärsensoren der Geräteklasse Problem für RX, TX und die gemeinsame Diagnose: Warnung (Reserve höchstens 1 dB, einschließlich kritisch) und kritisch (gemeldete Grenze erreicht oder überschritten). Die 1-dB-Vorwarnung ist eine Integrationsregel, kein FRITZ!OS-Alarm. Ein negativer Abstand bedeutet außerhalb des gültigen Bereichs.
- Nutzt die bereits ausgelesenen FRITZ!Box-Leistungsgrenzen aus WANFiber sowie aktuelle TR-064-Pegel oder explizit beschriftete Pegel aus fiberFiber/inetOv. Die stündlichen fiberStats-Verlaufswerte werden nicht für Live-Warnungen verwendet. Fehlende/ungültige Grenzwerte und Messwerte liefern keine Entwarnung; eine nachgewiesene Störung in einer Richtung bleibt trotzdem meldbar. Keine allgemeingültigen GPON-Grenzwerte oder OLT-Pegel geschätzt. [Dokumentation WANFiber](https://avm.de/fileadmin/user_upload/Global/Service/Schnittstellen/x_wanfiberSCPD.pdf).
- Erweitert den Optik-Reiter und die vorhandene optische Überwachung in Übersicht/Statistik um Reserve, Status, tatsächlich bewerteten Pegel und Grenzwerte. Keine zusätzlichen FRITZ!Box-Abfragen. Bestehende Sensoren, Entity-IDs und Datenquellen bleiben unverändert; Panel-Cache aktualisiert.

## 0.1.73
- Ergänzt 12 Datenverbrauchssensoren (Download, Upload und Gesamt für Tag, Kalenderwoche, Monat und Jahr). Sie erscheinen ausschließlich im Reiter „Internet“, in automatisch skalierten B/kB/MB/GB/TB.
- Nutzt die expliziten 64-Bit-Zähler aus dem optionalen IGD-Dienst WANCommonInterfaceConfig, Aktion GetAddonInfos (`NewX_AVM_DE_TotalBytesReceived64` / `NewX_AVM_DE_TotalBytesSent64`); keine unsichere 32-Bit-Rückfallberechnung. Fehlen die Felder, bleiben die entsprechenden Verbrauchssensoren nicht verfügbar. Quelle: [FRITZ! IGD2-Schnittstellendokumentation](https://fritz.com/fileadmin/user_upload/Global/Service/Schnittstellen/IGD2.pdf).
- Speichert den letzten Zählerstand und die aktuellen Kalendersummen pro Integration lokal in Home Assistant. Keine rückwirkenden Verbrauchsdaten: die erste Messung ist die Basis. Wochen beginnen montags in der eingestellten Home-Assistant-Zeitzone. Deltas über Kalendergrenzen werden nach Zeitanteil geschätzt und gekennzeichnet.
- Bei erkanntem Zählerrückgang bleiben zuvor gemessene Summen erhalten; das nicht rekonstruierbare Intervall wird ausgelassen und der Zeitraum als unvollständig markiert. Nicht erkannte Zählerneustarts und genaue Verkehrsmengen zwischen Abfragen sind nicht rekonstruierbar. Kein Abgleich mit Anbieterabrechnungen.
- Bestehende GPON-Sensoren, Datenquellen und Entity-IDs bleiben unverändert. Panel-Cache aktualisiert.

## 0.1.72
- Neuer Cockpit-Reiter „Internet“ direkt neben der Übersicht: maximale bereitgestellte Internet-Bandbreite (Download/Upload), Verlauf und 24-Stunden-Statistik, Internetanbieter, IPv4-/IPv6-Verbindungsdaten, IP-Adressen, IPv6-Präfix und Laufzeiten sowie DNS-Server an einem Ort.
- Internet-Bandbreite und WAN-/DNS-Daten werden nicht mehr in der Übersicht, Glasfaseransicht oder allgemeinen Statistik angezeigt. Physische GPON-Raten, Glasfaserdiagnose und optische Messwerte bleiben in den bisherigen Ansichten.
- Alle Sensoren, Entity-IDs, Datenquellen, Verlaufsdaten und die mobile Scrollposition der Navigation bleiben erhalten. Panel-Cache aktualisiert.

## 0.1.71
- Behebt das Zurückspringen der horizontalen Cockpit-Navigation beim Wischen auf Mobilgeräten. Die Reiterleiste bleibt bei Home-Assistant-Aktualisierungen erhalten; nur geänderte Inhalte werden neu aufgebaut.
- Reiterwechsel, Sensoraktualisierung und Verlaufsdialoge bleiben verfügbar. Bestehende Sensoren und Datenquellen bleiben unverändert; Panel-Cache aktualisiert.

## 0.1.70
- Ergänzt 18 Sensoren für den Internetanbieter, IPv4-/IPv6-Status, Verbindungsdauer und daraus berechneten Verbindungsbeginn (UTC), WAN-IP-Adressen, IPv6-Präfix, gültige und bevorzugte IPv6-Laufzeiten sowie je zwei IPv4-/IPv6-DNS-Server.
- Nutzt die expliziten Status- und Zeitfelder des tatsächlich aktiven WAN-Dienstes (TR-064), IP-/DNS-Angaben aus `netMoni` und die dokumentierten IPv6-/DNS-Aktionen des optionalen IGD-Dienstes. Fehlende, mehrdeutige oder nicht unterstützte Werte bleiben nicht verfügbar. Der aktuell für Standardanfragen ausgewählte DNS-Server wird nicht als solcher ausgewiesen, solange sein Auswahlfeld nicht verifiziert ist.
- Die Internet-Verbindungsdetails erscheinen auf der Übersicht und der Glasfaser-Seite. IP-Adressen bleiben im lokalen Home Assistant (einschließlich seines Recorders, sofern nicht ausgeschlossen); keine Rohantworten, Zugangsdaten oder Beispieladressen aus Nutzergeräten werden in den neuen Sensorattributen oder Tests abgelegt.
- Bestehende Sensoren und Entity-IDs bleiben unverändert; optionale Statusabfragen beeinträchtigen bei Fehlern nicht die GPON-Sensoren. Panel-Cache aktualisiert.

## 0.1.69
- Zeigt die maximale Internet-Bandbreite für Download und Upload als separate, prominente Kacheln auf der Cockpit-Übersicht und der Glasfaser-Seite. GPON-Leitungsraten bleiben eindeutig getrennt.
- Ergänzt die lokale Cockpit-Verlaufsanzeige und die 24-Stunden-Statistik für beide Internet-Bandbreitensensoren. Die Werte werden aus den registrierten Home-Assistant-Entitäten gelesen; fehlende Werte werden als „—“ angezeigt.
- Responsives Layout und aktualisierter Panel-Cache. Keine Änderungen an Sensor-IDs oder Datenquellen.

## 0.1.68
- Ergänzt zwei Sensoren für die maximal bereitgestellte Internet-Bandbreite (Download und Upload in Mbit/s): `internet_bandwidth_download` und `internet_bandwidth_upload`.
- Verwendet den dokumentierten TR-064-Dienst `WANCommonInterfaceConfig` und die Aktion `X_AVM-DE_GetOnlineMonitor` (`Newmax_ds` / `Newmax_us`, Byte/s), ausschließlich für eine eindeutig erkannte Glasfaser-Sync-Gruppe (`FIBER`). Die Werte werden in Mbit/s umgerechnet. Fehlende oder mehrdeutige Daten bleiben nicht verfügbar.
- Internet-Bandbreite, physische GPON-Verbindungsrate und aktueller Datendurchsatz bleiben getrennt. Es handelt sich nicht um einen Speedtest oder die vertragliche Nenngeschwindigkeit; der Abgleich mit der FRITZ!OS-Übersicht muss auf der jeweiligen Box geprüft werden.
- Cockpit um die beiden Werte erweitert; bestehende Sensoren und Entity-IDs unverändert. Panel-Cache aktualisiert.

## 0.1.67
- Ergänzt vier Sensoren aus der bereits abgefragten FRITZ!OS-Internetübersicht `inetOv`: Modem-Software-Version, Glasfaser-Internet-Verbindungsdauer (Sekunden), Glasfaser-Internetstatus und Leitungsstatus (`line.state`).
- Ergänzt den Binärsensor „Glasfaser-Internet aktiv“ für Automatisierungen. Er meldet nur explizite Zustände (`aktiv` / `inaktiv`); fehlende oder unbekannte Zustände bleiben unavailable. Dies ist der FRITZ!OS-Status, kein externer Internet-Erreichbarkeitstest.
- Verwendet explizite optische Messwerte, Wellenlängen, SFP-Details und Verbindungsraten aus `inetOv` als Fallback für bereits bestehende Sensoren. Bestehende Entity-IDs und primäre Quellen bleiben unverändert; OLT-Hersteller und -Version stammen weiterhin ausschließlich aus `infoRight`. Keine zusätzliche Webabfrage.
- Ergänzt die neuen Angaben im Glasfaser-Cockpit; Panel-Cache aktualisiert. Nicht dokumentierte Chart-Rohwerte werden nicht ausgewertet.

## 0.1.66
- Korrigiert das Auslesen der Netzbetreiber-Informationen anhand der tatsächlichen `inetOv`-JSON-Struktur (`infoRight.details` mit `text`/`value`). Hersteller/Modell (Huawei), Versionsnummer (10) und PON-ID werden aus dem Netzbetreiber-Bereich gelesen. SFP-Herstellerdaten aus `infoLeft` werden nicht als Netzbetreiber verwendet.

## 0.1.65
- Ergänzt die OLT-/Netzbetreiber-Informationen aus der FRITZ!OS-Internetübersicht in der Glasfaseransicht (Hersteller/Modell und Versionsnummer). Die Daten werden ausschließlich aus `connectionData.infoRight` gelesen; der SFP-Hersteller (z. B. ACAL BFi) wird ausdrücklich nicht als Netzbetreiber verwendet. Die vorhandene PON-ID bleibt separat sichtbar.

## 0.1.64
- Ergänzt einen eigenen Navigationspunkt „Glasfaser“ mit einer grafischen Darstellung der Verbindung zwischen FRITZ!Box, Glasfaserstrecke und Netzbetreiber. Empfangs-/Senderaten, optische Pegel, Wellenlängen sowie verfügbare SFP-/GPON-Anschlussdaten werden aus den vorhandenen Sensoren übernommen. Das Layout unterstützt helles und dunkles Design.

## 0.1.63
- Nimmt die Änderung des Sidebar-Symbols aus 0.1.62 zurück, da das verwendete Glasfaser-Symbol in Home Assistant nicht verfügbar ist. Das bisherige Sidebar-Symbol wird wieder verwendet.

## 0.1.62
- Ändert das Symbol des FRITZ!Box-GPON-Cockpits in der Home-Assistant-Seitenleiste auf das Glasfaser-Symbol (`mdi:fiber-optic`). Funktionalität, Sensoren und Messwerte bleiben unverändert.

## 0.1.61
- Behebt die wiederholten Recorder-Warnungen zu übergroßen GPON-Sensorattributen. Die vollständigen TR-064-Rohdaten werden nicht mehr bei jedem Sensorzustand dupliziert; Verlaufsattribute der Auslastungssensoren und Verbindungsereignisse werden für Home Assistant begrenzt. Die dauerhafte Verlaufsspeicherung bleibt davon getrennt erhalten; die Entity-IDs und Messwerte bleiben unverändert.

## 0.1.60
- Behebt einen Darstellungsfehler im Cockpit: Der RX-Wellenlängen-Sensor erhält jetzt seine fehlende Metadaten-Zuordnung. Zusätzlich werden nicht zugeordnete Sensoren beim Rendern sicher übersprungen, statt die gesamte Dashboard-Seite zu unterbrechen.

## 0.1.59
- Ergänzt die neuen SFP- und GPON-Diagnosesensoren im Cockpit. Die Übersicht sowie die Detailbereiche Optik, GPON und Statistik zeigen jetzt unter anderem SFP-Temperatur, Versorgungsspannung, Sendestrom, Steckverbinder, Verbindungsstatus, PON-ID, PLOAM-Status, Equalization Delay, GEM-Ports sowie OMCI-, Multicast- und Unicast-Zähler, FEC- und PON-Verschlüsselungsstatus getrennt nach Upstream/Downstream.

## 0.1.58
- Ergänzt zusätzliche Sensoren aus den FRITZ!OS-SFP-Eigenschaften und ausgehandelten GPON-Werten: Versorgungsspannung, Sendestrom, Steckverbinder, PON-ID, PLOAM-Status, Equalization Delay, GEM-/OMCI-/Multicast-/Unicast-Zähler sowie FEC- und PON-Verschlüsselungsstatus getrennt nach Upstream/Downstream. Vorhandene TR-064-Werte werden durch FRITZ!OS-Diagnosewerte ergänzt, wenn verfügbar.

## 0.1.57
- Ergänzt den Sensor „Glasfaser-Lasertemperatur“ in °C. Die Temperatur wird aus `data.lua?page=fiberFiber` und dem Feld `data.sfpProperties` (Eintrag „Interne Temperatur“) gelesen; fehlende oder nicht lesbare Werte bleiben unavailable.

## 0.1.56
- Trennt die Glasfaser-Auslastung im Cockpit in zwei eigenständige Diagramme: eigener Anteil (Download/Upload) und gesamte Segment-Auslastung (Download/Upload). Die bereits vorhandenen FRITZ!OS-Messreihen werden dafür getrennt dargestellt; die zugrunde liegenden Sensoren und Messwerte bleiben unverändert.

## 0.1.55
- Ergänzt den Abruf des strukturierten FRITZ!Box-Ereignisprotokolls über den TR-064-Dienst DeviceInfo. Neue Ereignisse werden anhand ihrer Merkmale erkannt und dauerhaft in Home Assistant gespeichert (maximal 1.000 Einträge); die letzten 200 Ereignisse und der Abrufstatus werden als Diagnoseattribute des Resynchronisierungs-Sensors bereitgestellt. Die tatsächliche Erkennung spezifischer GPON-Ausfallmeldungen muss anhand des Ereignisprotokolls der jeweiligen FRITZ!Box-Firmware validiert werden.

## 0.1.54
- Korrigiert die Verfügbarkeitsberechnung: Ausfallzeiten werden nur innerhalb des tatsächlich überwachten Zeitraums und des jeweiligen Statistikfensters berücksichtigt. Die aufsummierte Ausfallzeit wird gegen die beobachtete Zeit begrenzt; bei noch fehlender Beobachtungsdauer wird kein künstlicher Verfügbarkeitswert von 0 oder 100 % angezeigt.
- Ein fehlgeschlagener Startabruf beginnt nicht mehr fälschlich den Statistik-Zeitraum. Die Überwachung startet erst nach einem erfolgreichen TR-064-Datenabruf.

## 0.1.53
- Ergänzt auf der Statistikseite Verfügbarkeits- und Ausfallzeit-Auswertungen für 24 Stunden, 7 Tage und 30 Tage. Erfasst werden fehlgeschlagene Integrationsabfragen und die anschließende Wiedererreichbarkeit; Dauer und Verfügbarkeit sind deshalb Näherungswerte und keine sekundengenaue Messung des optischen Links. Laufende Unterbrechungen werden bis zur letzten Aktualisierung berücksichtigt. Bestehende Sensoren und Entity-IDs bleiben unverändert.

## 0.1.52
- Verbessert die Erkennung von GPON-Neusynchronisierungen: Neben einem steigenden Resynchronisierungszähler wird nun auch ein Rücksprung der Showtime-Dauer erkannt. Die Ereignisse enthalten die letzte erfolgreiche Beobachtung als zeitliche Einordnung. Der tatsächliche Ausfallbeginn und die Ausfalldauer sind mit den verfügbaren Polling-Werten weiterhin nicht exakt bestimmbar. Bestehende Sensoren und Entity-IDs bleiben unverändert.

## 0.1.51
- Ergänzt eine lokale, persistente Zeitleiste erkannter GPON-Wiederverbindungen anhand des FRITZ!Box-Resynchronisierungszählers (bis zu 30 Tage). Der Cockpit-Bereich zeigt Verbindungsstatus, Zeitpunkt der letzten erkannten Wiederverbindung und Ereignisse. Bestehende Sensoren und Entity-IDs bleiben erhalten; die Showtime-Dauer ist nun als Messwert statt als monoton steigender Zähler klassifiziert.


## Installation
1. Öffne [FRITZ!Box GPON in HACS / Marketplace](https://my.home-assistant.io/redirect/hacs_repository/?owner=mksp1996&repository=fritzbox-gpon&category=integration). Alternativ suche in HACS nach „FRITZ!Box GPON“ und installiere die Integration. Ein manuell hinzugefügtes Repository ist nach Aktualisierung des HACS-Katalogs nicht mehr erforderlich.
2. Starte Home Assistant neu.
3. Füge **FRITZ!Box GPON** unter Einstellungen → Geräte & Dienste hinzu. Verwende einen FRITZ!Box-Benutzer mit Zugriff auf die Weboberfläche und TR-064.

**Hinweis:** Diese Integration unterstützt einen FRITZ!Box-Konfigurationseintrag pro Home-Assistant-Instanz.

## Eigenständiges GPON-Cockpit
Ab Version 0.1.14 stellt die Integration eine eigene Frontend-Oberfläche bereit – kein Lovelace-Dashboard und keine Home-Assistant-Karten. Das **FRITZ!Box GPON**-Cockpit erscheint automatisch in der Seitenleiste. Es bietet eine eigene Navigation für Übersicht, Internet, Glasfaser, Optik, GPON und Statistik, ein responsives Kachel-Layout sowie Verlaufsdiagramme.

**Upgrade von älteren Versionen:** Ein früheres Lovelace-Dashboard unter `/fritzbox-gpon` bleibt erhalten. Wenn du es nicht mehr benötigst, kannst du es selbst unter **Einstellungen → Dashboards** entfernen. Das aktuelle Cockpit unter `/fritzbox-gpon-cockpit` ist davon unabhängig.

Die Oberfläche liest die tatsächlich registrierten Sensoren aus der Home-Assistant-Entity-Registry und zeigt deren Live-Zustände an. Umbenannte Sensoren werden über ihre registrierten Entity-IDs berücksichtigt. Die Oberfläche wird zusammen mit der Integration ausgeliefert und bei einem HACS-Update aktualisiert.

## Glasfaser-Auslastung
Version 0.1.7 liest `http://<fritzbox>/api/v0/monitor/segment/0`, den internen Endpunkt der FRITZ!OS-Netzauslastungsseite. Sensoren stellen den letzten Messwert für die gesamte Downstream-/Upstream-Auslastung und den eigenen Anteil bereit. Historische Werte, Messintervall und Zeitstempel des letzten Samples stehen als Attribute zur Verfügung. Das beobachtete Messintervall beträgt 60 Sekunden. FRITZ!OS liefert Prozentwerte (z. B. 1,3 für 1,3 %), daher werden sie nicht mit 100 multipliziert.

Der Endpunkt ist intern und undokumentiert; AVM kann ihn ändern. Die Integration verwendet die Web-Login-Challenge-Response, um eine temporäre SID zu erhalten, und sendet diese als `Authorization: AVM-SID ...`. Wenn die Webanmeldung ausschließlich HTTPS verwendet oder sich Endpunkt/Authentifizierung ändern, können die Auslastungssensoren nicht verfügbar sein; die bestehenden TR-064-Sensoren funktionieren unabhängig davon weiter.

## Versionshinweise
- **0.1.35:** Korrigiert die Skalierung der Glasfaser-Auslastungswerte im Verlauf. Werte in Hundertstel-Prozent werden beim Einlesen, Speichern und Wiederherstellen normalisiert; bereits gespeicherte fehlerhafte Verlaufspunkte werden beim nächsten Laden repariert.
- **0.1.8:** Ergänzt aussagekräftige Warnmeldungen bei Fehlern beim Login bzw. Abruf der internen Glasfaser-Monitor-API.
- **0.1.9:** Korrigiert die FRITZ!OS-Webanmeldung. Für PBKDF2 wird der von AVM dokumentierte Response-Wert `salt2$hash2` verwendet; der Legacy-Fallback nutzt MD5 statt SHA-256.
- **0.1.10:** Korrigiert die Einheitenanzeige der Glasfaser-Verbindungsraten auf Gbit/s (2,5 Gbit/s Download und 1,25 Gbit/s Upload).
- **0.1.11:** Ergänzt die frühere Lovelace-Dashboard-Vorlage.
- **0.1.12:** Erstellt das bisherige Lovelace-Dashboard automatisch.
- **0.1.13:** Ermittelt die tatsächlichen Entity-IDs dynamisch aus der Home-Assistant-Entity-Registry.
- **0.1.14:** Ergänzt das eigenständige FRITZ!Box-artige GPON-Cockpit als Custom Panel.
- **0.1.15:** Behebt die Kollision zwischen altem Lovelace-Dashboard und neuem Custom Panel. Das alte Integrations-Dashboard wird entfernt; das eigenständige Cockpit erhält den eindeutigen Pfad `/fritzbox-gpon-cockpit`.
- **0.1.16:** Entfernt das alte Lovelace-Dashboard anhand seines URL-Pfads unabhängig vom geänderten Titel und registriert das eigenständige Cockpit ausschließlich unter `/fritzbox-gpon-cockpit`.
- **0.1.17:** Ergänzt ein Netzwerk-Symbol für den Seitenleisteneintrag und versieht das Glasfaser-Auslastungsdiagramm mit einer dynamischen Prozentachse, Gitternetzlinien und farblich passender Legende.

- **0.1.18:** Verbessert die Lesbarkeit der Prozentachse im Glasfaser-Auslastungsdiagramm auf Smartphones und schmalen Displays, indem die Beschriftung außerhalb des SVG-Diagramms als eigene Skala dargestellt wird.

- **0.1.19:** Ergänzt ein dunkles Farbschema, das automatisch der Hell-/Dunkel-Einstellung des Betriebssystems bzw. Browsers folgt.

- **0.1.20:** Ergänzt eine Zeitraum-Auswahl für das Glasfaser-Auslastungsdiagramm (15 Minuten, 1 Stunde, 6 Stunden, 24 Stunden und gesamter verfügbarer Verlauf). Die Auswahl verwendet das von FRITZ!OS gemeldete Messintervall.

- **0.1.21:** Verhindert, dass regelmäßige Sensoraktualisierungen das geöffnete Zeitraum-Auswahlmenü im Cockpit neu rendern und dadurch schließen.

- **0.1.22:** Speichert Glasfaser-Auslastungsmessungen dauerhaft (bis zu sieben Tage) und versieht sie mit Zeitstempeln. Die Diagramm-Zeiträume filtern nun echte Messpunkte statt nur den kurzen FRITZ!OS-Puffer umzubenennen. Bereits vorhandene FRITZ!OS-Verlaufsdaten werden als Startbestand übernommen; längere Zeiträume wachsen ab Installation durch laufende Messungen.

- **0.1.23:** Richtet die X-Achse des Auslastungsdiagramms am ausgewählten Zeitfenster aus. Bei noch unvollständiger Historie wird der vorhandene Verlauf im korrekten zeitlichen Abschnitt angezeigt, statt auf die gesamte Diagrammbreite gestreckt zu werden.

- **0.1.24:** Nimmt die fehlerhafte X-Achsen-Änderung aus 0.1.23 zurück und stellt die vorherige Diagrammdarstellung wieder her. Die dauerhafte Verlaufsspeicherung und Zeitraum-Auswahl bleiben erhalten.
- **0.1.34:** Entfernt den fest eingetragenen RX-Wellenlängenwert. RX wird nur noch angezeigt, wenn die FRITZ!Box selbst ein entsprechendes Empfangs-Wellenlängenfeld liefert; TX wird weiterhin aus `NewTXWaveLength` gelesen.
- **0.1.33:** Benennt den Wellenlängensensor eindeutig in Senderichtung (TX) um und ergänzt die Empfangswellenlänge (RX). Bei erkanntem GPON-Modus wird die standardisierte RX-Wellenlänge von 1490 nm als abgeleiteter Wert bereitgestellt; sie wird nicht als separat gemessener TR-064-Wert ausgegeben.
- **0.1.32:** Korrigiert den TR-064-Feldnamen `NewTXWaveLength` und ergänzt einen Fallback auf die FRITZ!OS-Seite `data.lua?page=fiberStats`, wenn aktuelle RX-/TX-Pegel über TR-064 fehlen oder als 0 geliefert werden. Die Weboberfläche liefert stündliche optische Pegel in Zehntel-dBm; Werte können daher gegenüber Live-Messungen verzögert sein.
- **0.1.30:** Stellt den Funktionsstand von Version 0.1.24 erneut her und veröffentlicht ihn unter einer höheren Versionsnummer, damit HACS das Rollback als Update erkennt.
