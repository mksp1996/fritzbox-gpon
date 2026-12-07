# FRITZ!Box GPON

## Installation
1. Copy `custom_components/fritzbox_gpon` into Home Assistant's `custom_components` directory.
2. Restart Home Assistant.
3. Add **FRITZ!Box GPON** from Settings → Devices & services. Use a FRITZ!Box user that can log into the web interface and access TR-064.

## Dashboard
Die Integration enthält ab Version 0.1.11 eine Lovelace-Dashboard-Vorlage unter `custom_components/fritzbox_gpon/dashboard.yaml`. Nach dem HACS-Update die Datei öffnen und den YAML-Inhalt in ein neues Dashboard im YAML-Modus übernehmen. Die Ansicht gruppiert Verbindungsraten, Glasfaser-Auslastung, optische Signalwerte, GPON-/SFP-Informationen sowie Datenverkehr und Stabilität. Falls du Entity-IDs in Home Assistant umbenannt hast, müssen die entsprechenden IDs in der YAML-Vorlage angepasst werden.

## Glasfaser-Auslastung
Version 0.1.7 reads `http://<fritzbox>/api/v0/monitor/segment/0`, the internal endpoint used by the FRITZ!OS Netzauslastung page. Sensors expose the latest sample for total downstream/upstream utilization and your own share, plus the upstream theoretical maximum if returned. Historical arrays, sample interval, and last sample timestamp are available as attributes. The observed sample interval is 60 seconds. Values are returned in percentage units by FRITZ!OS (for example, 1.3 means 1.3%), so they are not multiplied by 100.

The endpoint is internal and undocumented; AVM may change it. The integration uses the web login challenge-response to obtain a temporary SID and sends it as `Authorization: AVM-SID ...`. If web login uses HTTPS only, or the endpoint/authentication changes, the utilization sensors may be unavailable; the existing TR-064 sensors continue independently.

Version 0.1.8: ergänzt aussagekräftige Warnmeldungen für Fehler beim Login bzw. Abruf der internen Glasfaser-Monitor-API, damit die Ursache für nicht verfügbare Auslastungssensoren in den Home-Assistant-Protokollen sichtbar ist.

Version 0.1.9: korrigiert die FRITZ!OS-Webanmeldung. Für PBKDF2 wird der von AVM dokumentierte Response-Wert `salt2$hash2` verwendet; der Legacy-Fallback nutzt MD5 statt SHA-256.

Version 0.1.10: korrigiert die Einheitenanzeige der Glasfaser-Verbindungsraten. Download und Upload werden nun als 2,5 Gbit/s bzw. 1,25 Gbit/s statt als 2.500.000 bit/s bzw. 1.250.000 bit/s angezeigt.

Version 0.1.11: ergänzt eine Dashboard-Vorlage für Home Assistant mit Verbindungsraten, Auslastungsverläufen, optischen Signalwerten, GPON-/SFP-Details und Statistiken zu Datenverkehr und Verbindungsstabilität.
