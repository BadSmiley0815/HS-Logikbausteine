# 14786 Kamera-Bewegung Licht (TCP) – Version 1.0

**ID 14786 · Version 1.0 · HSL3**

Licht auf zwei Seiten (z. B. vorne/hinten) nach Bewegung von bis zu 8 Kameras (z. B. AXIS Object Analytics, Text per TCP) und Helligkeit – Nachlauf, Sperre, Handbetrieb über Status, Dimmwert und Grundhelligkeit.

## Baustein

![Baustein](bilder/baustein.png)

## Ablauf

Kamera → Text per TCP → Baustein → Licht. Die Kamera braucht keine Anmeldung am HomeServer, der HomeServer keine Zugangsdaten der Kamera.

```
<Objekt>;<Kennung>;1        z. B.  CAM;einfahrt;1
```

- **Objekt** = E2, **Kennung** = Eingang der Kamera, Groß-/Kleinschreibung und Zeilenende egal.
- Die Kamera wiederholt das Telegramm, solange ihre Regel aktiv ist (z. B. alle 5 s). Bleibt es aus, endet die Bewegung nach E4 (z. B. 15 s). `;0` beendet sie sofort, ist aber nicht nötig.
- Der Baustein lauscht direkt auf dem Port (Vorgabe **8096**), ohne Weiterleitung über den HomeServer. Den Port nicht ins Internet freigeben; mit E3 lassen sich die erlaubten Absender eingrenzen.

## Verhalten

| Fall | Licht der Seite |
|---|---|
| Bewegung und dunkel | EIN bzw. Dimmwert „Bewegung“ |
| keine Bewegung mehr | AUS nach Ablauf der Nachlaufzeit; neue Bewegung startet sie neu |
| Grundhelligkeit > 0 und dunkel | dauerhaft auf diesem Wert, bei Bewegung heller; mit E8 abschaltbar (z. B. nachts) |
| von Hand eingeschaltet (Status 1) | Automatik greift nicht ein, bis der Status wieder 0 ist |
| von Hand ausgeschaltet, während die Automatik an hatte | bleibt aus, bis die Bewegung einmal zu Ende war |
| Sperre = 1 | Automatik-Licht aus, Handlicht bleibt; Bewegung wird weiter angezeigt |
| HS-Neustart | kein AUS; vorher automatisch eingeschaltetes Licht wird übernommen |

**Grenze:** Ein Druck auf EIN, während die Automatik das Licht schon eingeschaltet hat, ändert den Status nicht und ist nicht erkennbar – das Licht geht nach der Nachlaufzeit aus.

## Einrichten

1. Je Kamera einen Platz belegen: Kennung und Seite (1, 2 oder 3 = beide).
2. Helligkeit, Schwelle und Hysterese; je Seite Nachlaufzeit und **Status-KO** des Aktorkanals.
3. Ausgang „Licht“ (Schaltaktor) **oder** „Dimmwert“ (Dimmaktor) verbinden.
4. In der Axis-Kamera: Empfänger TCP (Adresse des HomeServers, Port E1); Regel mit dem Szenario der AXIS Object Analytics als Bedingung und „Benachrichtigung über TCP senden“, solange die Regel aktiv ist.
5. Prüfen: Ausgang „Letztes Telegramm“ zeigt Uhrzeit, Absender und Kennung – auch bei falscher Kennung.

Von Hand testen (PowerShell): `$c=[Net.Sockets.TcpClient]::new('<HS>',8096); $b=[Text.Encoding]::ASCII.GetBytes("CAM;einfahrt;1"); $c.GetStream().Write($b,0,$b.Length); $c.Close()`

## Stand der Prüfung

Version 1.0: Logik in simulierter Zeit und TCP-Empfang mit echten Verbindungen unter Python 3.9 geprüft (`Quellen/test/test_14786.py`). **Noch nicht an einem echten HomeServer und nicht mit einer echten Kamera geprüft.**

## Eingänge

- E1 TCP-Port [Zahl]
- E2 Objekt-Kennung im Telegramm [Text]
- E3 Erlaubte Absender-IPs, leer=alle [Text]
- E4 Bewegung Timeout nach letztem Telegramm [s Zahl]
- E5 Helligkeit, -1=ohne Sensor [Lux Zahl]
- E6 Schwelle dunkel [Lux Zahl]
- E7 Hysterese [Lux Zahl]
- E8 Grundhelligkeit Freigabe [1 Bit]
- E9 Seite 1 Nachlaufzeit [s Zahl]
- E10 Seite 1 Sperre Automatik [1 Bit]
- E11 Seite 1 Licht Status/Rückmeldung [1 Bit]
- E12 Seite 1 Dimmwert bei Bewegung [% Zahl]
- E13 Seite 1 Grundhelligkeit bei dunkel, 0=aus [% Zahl]
- E14 Seite 2 Nachlaufzeit [s Zahl]
- E15 Seite 2 Sperre Automatik [1 Bit]
- E16 Seite 2 Licht Status/Rückmeldung [1 Bit]
- E17 Seite 2 Dimmwert bei Bewegung [% Zahl]
- E18 Seite 2 Grundhelligkeit bei dunkel, 0=aus [% Zahl]
- E19 Kamera 1 Kennung [Text]
- E20 Kamera 1 Seite 1, 2, 3=beide [Zahl]
- E21 Kamera 2 Kennung [Text]
- E22 Kamera 2 Seite 1, 2, 3=beide [Zahl]
- E23 Kamera 3 Kennung [Text]
- E24 Kamera 3 Seite 1, 2, 3=beide [Zahl]
- E25 Kamera 4 Kennung [Text]
- E26 Kamera 4 Seite 1, 2, 3=beide [Zahl]
- E27 Kamera 5 Kennung [Text]
- E28 Kamera 5 Seite 1, 2, 3=beide [Zahl]
- E29 Kamera 6 Kennung [Text]
- E30 Kamera 6 Seite 1, 2, 3=beide [Zahl]
- E31 Kamera 7 Kennung [Text]
- E32 Kamera 7 Seite 1, 2, 3=beide [Zahl]
- E33 Kamera 8 Kennung [Text]
- E34 Kamera 8 Seite 1, 2, 3=beide [Zahl]

## Ausgänge

- A1 Seite 1 Licht [1 Bit]
- A2 Seite 2 Licht [1 Bit]
- A3 Seite 1 Dimmwert [1 Byte %]
- A4 Seite 2 Dimmwert [1 Byte %]
- A5 Seite 1 Bewegung [1 Bit]
- A6 Seite 2 Bewegung [1 Bit]
- A7 Kamera 1 Bewegung [1 Bit]
- A8 Kamera 2 Bewegung [1 Bit]
- A9 Kamera 3 Bewegung [1 Bit]
- A10 Kamera 4 Bewegung [1 Bit]
- A11 Kamera 5 Bewegung [1 Bit]
- A12 Kamera 6 Bewegung [1 Bit]
- A13 Kamera 7 Bewegung [1 Bit]
- A14 Kamera 8 Bewegung [1 Bit]
- A15 Dunkel [1 Bit]
- A16 Seite 1 Handbetrieb [1 Bit]
- A17 Seite 2 Handbetrieb [1 Bit]
- A18 Status [Text]
- A19 Letztes Telegramm [Text]

## Dateien

- `14786_kameralicht.hslz` – Import im Experten: Logikbausteine → Importieren
- `Quellen/DE-log14786.html` – ausführliche Hilfe (im Experten über die Bausteinhilfe)
- `Quellen/src/…py`, `Quellen/config.json` – Quellcode; die `.hsl` erzeugt der Gira-Generator (HSL3 SDK, nicht enthalten)

iKOs bei Bedarf per CSV-Import anlegen: Kommunikationsobjekte → Extras → Datenabgleich → CSV-Datei synchronisieren/importieren.

[← zur Übersicht](../README.md)
