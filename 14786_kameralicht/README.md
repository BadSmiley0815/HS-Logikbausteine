# 14786 Kamera-Bewegung Licht (TCP) – Version 1.1

**ID 14786 · Version 1.1 · HSL3**

Licht je Kamera und auf zwei Seiten (z. B. vorne/hinten) nach Bewegung von bis zu 8 Kameras (z. B. AXIS Object Analytics, Text per TCP) und Helligkeit – Modus AUTO/EIN/AUS/SPERRE je Kamera mit Rückfall, Nachlauf, Handbetrieb über Status, Dimmwert und Grundhelligkeit.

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

Jede Kamera hat ein eigenes Licht (A20–A35), dazu kommen die gemeinsamen Lichter je Seite (A1–A4). Beide folgen im Modus AUTO derselben Logik:

| Fall | Licht |
|---|---|
| Bewegung und dunkel | EIN bzw. Dimmwert „Bewegung“ |
| keine Bewegung mehr | AUS nach Ablauf der Nachlaufzeit; neue Bewegung startet sie neu |
| Grundhelligkeit > 0 und dunkel | dauerhaft auf diesem Wert, bei Bewegung heller; mit E8 abschaltbar (z. B. nachts) |
| von Hand eingeschaltet (Status 1) | Automatik greift nicht ein, bis der Status wieder 0 ist |
| von Hand ausgeschaltet, während die Automatik an hatte | bleibt aus, bis die Bewegung einmal zu Ende war |
| Sperre der Seite = 1 | wie Modus SPERRE für die Seite und ihre Kameras |
| HS-Neustart | kein AUS; vorher automatisch eingeschaltetes Licht wird übernommen |

**Grenze:** Ein Druck auf EIN, während die Automatik das Licht schon eingeschaltet hat, ändert den Status nicht und ist nicht erkennbar – das Licht geht nach der Nachlaufzeit aus.

### Modus je Kamera (E36–E43, Rückmeldung A36–A43)

| Wert | Modus | Wirkung |
|---|---|---|
| 0 | AUTO | Helligkeit und Bewegung schalten |
| 1 | EIN | dauerhaft an mit Dimmwert „Bewegung“ |
| 2 | AUS | dauerhaft aus |
| 3 | SPERRE | aktueller Zustand bleibt, es wird weder EIN noch AUS gesendet |

- Die Bewegung wird in jedem Modus gemeldet.
- EIN und AUS fallen nach E35 (Vorgabe 12 h, 0 = nie) auf AUTO zurück, SPERRE nicht. Derselbe Modus noch einmal gewählt startet die Zeit nicht neu.
- Beim Wechsel auf AUTO wird sofort neu bewertet, ein Handbetrieb ist beendet.
- Nach einem HS-Neustart gelten Modus und Restzeit weiter; ist die Zeit abgelaufen, gilt AUTO.
- Gemeinsames Seitenlicht: an, sobald eine Kamera der Seite auf EIN steht; sonst lösen nur Kameras auf AUTO aus.
- Modus-Eingang und Rückmeldung dürfen auf demselben KO liegen.
- EIN und AUS werden beim Wechsel einmal gesendet. Wird danach am Taster geschaltet, hält der Baustein nicht dagegen.

### Helligkeit

- Bis zu drei Sensoren: E5, E52, E53. Es zählt der **höchste gültige Wert** (A44): dunkel erst, wenn alle unter der Schwelle E6 liegen, hell ab E6 + E7.
- -1 = nicht vorhanden. Sendet ein Sensor länger als E54 (Vorgabe 120 min, 0 = keine Überwachung) kein Telegramm, rechnet der Baustein mit den übrigen weiter, bis er wieder sendet.
- Sind alle -1 oder ausgefallen, gilt es wie ohne Sensor als dunkel. Die Sensoren sollten deshalb zyklisch senden.

## Einrichten

1. Je Kamera einen Platz belegen: Kennung und Seite (1, 2 oder 3 = beide).
2. Helligkeit (1 bis 3 Sensoren), Schwelle und Hysterese; je Seite Nachlaufzeit und **Status-KO** des Aktorkanals.
3. Ausgang „Licht“ (Schaltaktor) **oder** „Dimmwert“ (Dimmaktor) verbinden, je Kamera oder je Seite. Je Kamera zusätzlich den Lichtstatus (E44–E51).
4. In der Axis-Kamera: Empfänger TCP (Adresse des HomeServers, Port E1); Regel mit dem Szenario der AXIS Object Analytics als Bedingung und „Benachrichtigung über TCP senden“, solange die Regel aktiv ist.
5. Prüfen: Ausgang „Letztes Telegramm“ zeigt Uhrzeit, Absender und Kennung – auch bei falscher Kennung.

Von Hand testen (PowerShell): `$c=[Net.Sockets.TcpClient]::new('<HS>',8096); $b=[Text.Encoding]::ASCII.GetBytes("CAM;einfahrt;1"); $c.GetStream().Write($b,0,$b.Length); $c.Close()`

## Stand der Prüfung

Version 1.1: Logik in simulierter Zeit und TCP-Empfang mit echten Verbindungen unter Python 3.9 geprüft (`Quellen/test/test_14786.py`). **Noch nicht an einem echten HomeServer und nicht mit einer echten Kamera geprüft.**

## Eingänge

- E1 TCP-Port [Zahl]
- E2 Objekt-Kennung im Telegramm [Text]
- E3 Erlaubte Absender-IPs, leer=alle [Text]
- E4 Bewegung Timeout nach letztem Telegramm [s Zahl]
- E5 Helligkeit 1, -1=ohne Sensor [Lux Zahl]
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
- E35 Rückfallzeit EIN/AUS auf AUTO, 0=nie [h Zahl]
- E36 Kamera 1 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E37 Kamera 2 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E38 Kamera 3 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E39 Kamera 4 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E40 Kamera 5 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E41 Kamera 6 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E42 Kamera 7 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E43 Kamera 8 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E44 Kamera 1 Licht Status/Rückmeldung [1 Bit]
- E45 Kamera 2 Licht Status/Rückmeldung [1 Bit]
- E46 Kamera 3 Licht Status/Rückmeldung [1 Bit]
- E47 Kamera 4 Licht Status/Rückmeldung [1 Bit]
- E48 Kamera 5 Licht Status/Rückmeldung [1 Bit]
- E49 Kamera 6 Licht Status/Rückmeldung [1 Bit]
- E50 Kamera 7 Licht Status/Rückmeldung [1 Bit]
- E51 Kamera 8 Licht Status/Rückmeldung [1 Bit]
- E52 Helligkeit 2, -1=ohne Sensor [Lux Zahl]
- E53 Helligkeit 3, -1=ohne Sensor [Lux Zahl]
- E54 Helligkeit Ausfall ohne Telegramm nach, 0=nie [min Zahl]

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
- A20 Kamera 1 Licht [1 Bit]
- A21 Kamera 2 Licht [1 Bit]
- A22 Kamera 3 Licht [1 Bit]
- A23 Kamera 4 Licht [1 Bit]
- A24 Kamera 5 Licht [1 Bit]
- A25 Kamera 6 Licht [1 Bit]
- A26 Kamera 7 Licht [1 Bit]
- A27 Kamera 8 Licht [1 Bit]
- A28 Kamera 1 Dimmwert [1 Byte %]
- A29 Kamera 2 Dimmwert [1 Byte %]
- A30 Kamera 3 Dimmwert [1 Byte %]
- A31 Kamera 4 Dimmwert [1 Byte %]
- A32 Kamera 5 Dimmwert [1 Byte %]
- A33 Kamera 6 Dimmwert [1 Byte %]
- A34 Kamera 7 Dimmwert [1 Byte %]
- A35 Kamera 8 Dimmwert [1 Byte %]
- A36 Kamera 1 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A37 Kamera 2 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A38 Kamera 3 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A39 Kamera 4 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A40 Kamera 5 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A41 Kamera 6 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A42 Kamera 7 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A43 Kamera 8 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A44 Helligkeit verwendet, -1=kein Sensor [Lux Zahl]

## Dateien

- `14786_kameralicht.hslz` – Import im Experten: Logikbausteine → Importieren
- `Quellen/DE-log14786.html` – ausführliche Hilfe (im Experten über die Bausteinhilfe)
- `Quellen/src/…py`, `Quellen/config.json` – Quellcode; die `.hsl` erzeugt der Gira-Generator (HSL3 SDK, nicht enthalten)

iKOs bei Bedarf per CSV-Import anlegen: Kommunikationsobjekte → Extras → Datenabgleich → CSV-Datei synchronisieren/importieren.

[← zur Übersicht](../README.md)
