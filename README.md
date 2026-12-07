# FRITZ!Box GPON

## Installation
1. Installiere **FRITZ!Box GPON** über HACS.
2. Starte Home Assistant neu.
3. Füge **FRITZ!Box GPON** unter Einstellungen → Geräte & Dienste hinzu. Verwende einen FRITZ!Box-Benutzer mit Zugriff auf die Weboberfläche und TR-064.

## Dashboard
Die Integration legt automatisch ein eigenes Lovelace-Dashboard **FRITZ!Box GPON** in der Seitenleiste an. Die Dashboard-Vorlage verwendet interne Schlüssel der Integration; beim Einrichten werden diese über die Home-Assistant-Entity-Registry auf die tatsächlich registrierten Entity-IDs aufgelöst. Dadurch funktionieren auch vom Benutzer umbenannte Sensoren und abweichende Entity-IDs. Bei Version 0.1.13 wird ein bereits angelegtes Dashboard einmalig migriert, damit die bisher fest eingetragenen und möglicherweise nicht passenden Entity-IDs ersetzt werden. Persönliche Änderungen werden bei späteren Neustarts nicht erneut überschrieben.

Das Dashboard zeigt Verbindungsraten, Glasfaser-Auslastung, optische Signalwerte, GPON-/SFP-Informationen sowie Datenverkehrs- und Stabilitätsstatistiken. Die YAML-Vorlage liegt unter `custom_components/fritzbox_gpon/dashboard.yaml`.

## Glasfaser-Auslastung
Version 0.1.7 liest `http://<fritzbox>/api/v0/monitor/segment/0`, den internen Endpunkt der FRITZ!OS-Netzauslastungsseite. Sensoren stellen den letzten Messwert für die gesamte Downstream-/Upstream-Auslastung und den eigenen Anteil bereit. Historische Werte, Messintervall und Zeitstempel des letzten Samples stehen als Attribute zur Verfügung. Das beobachtete Messintervall beträgt 60 Sekunden. FRITZ!OS liefert Prozentwerte (z. B. 1,3 für 1,3 %), daher werden sie nicht mit 100 multipliziert.

Der Endpunkt ist intern und undokumentiert; AVM kann ihn ändern. Die Integration verwendet die Web-Login-Challenge-Response, um eine temporäre SID zu erhalten, und sendet diese als `Authorization: AVM-SID ...`. Wenn die Webanmeldung ausschließlich HTTPS verwendet oder sich Endpunkt/Authentifizierung ändern, können die Auslastungssensoren nicht verfügbar sein; die bestehenden TR-064-Sensoren funktionieren unabhängig davon weiter.

## Versionshinweise
- **0.1.8:** Ergänzt aussagekräftige Warnmeldungen bei Fehlern beim Login bzw. Abruf der internen Glasfaser-Monitor-API.
- **0.1.9:** Korrigiert die FRITZ!OS-Webanmeldung. Für PBKDF2 wird der von AVM dokumentierte Response-Wert `salt2$hash2` verwendet; der Legacy-Fallback nutzt MD5 statt SHA-256.
- **0.1.10:** Korrigiert die Einheitenanzeige der Glasfaser-Verbindungsraten auf Gbit/s (2,5 Gbit/s Download und 1,25 Gbit/s Upload).
- **0.1.11:** Ergänzt die Lovelace-Dashboard-Vorlage mit Verbindungsraten, Auslastungsverläufen, optischen Signalwerten, GPON-/SFP-Details und Statistiken.
- **0.1.12:** Erstellt das FRITZ!Box-GPON-Dashboard beim Einrichten der Integration automatisch als eigenes Dashboard in der Home-Assistant-Seitenleiste.
- **0.1.13:** Ermittelt die tatsächlichen Entity-IDs dynamisch aus der Home-Assistant-Entity-Registry. Migriert das bestehende Dashboard einmalig und unterstützt dadurch auch umbenannte Sensoren und abweichende Entity-IDs.
