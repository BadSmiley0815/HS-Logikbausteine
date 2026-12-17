# 14786 Kamera-Bewegung Licht (TCP) – Version 1.4

**ID 14786 · Version 1.4 · HSL3**

Licht je Kamera und in vier Lichtgruppen nach Bewegung von bis zu 8 Kameras (z. B. AXIS Object Analytics, Text per TCP) und Helligkeit – Modus AUTO/EIN/AUS/SPERRE je Kamera mit Rückfall, Nachlauf, Handbetrieb über Status, Dimmwert und Grundhelligkeit.

## Baustein

![Baustein](bilder/baustein.png)

## Aufbau

Ein- und Ausgänge sind gruppiert: zuerst alles Zentrale, dann je Lichtgruppe und je Kamera ein Block. Die Modus-Ausgänge für Status-LEDs liegen als ein Block am Ende.

| Gruppe | Eingänge | Ausgänge |
|---|---|---|
| Zentral | E1–E12 | A1–A4 |
| Gruppe 1 … 4 | je 5 ab E13 (E13–E17, E18–E22, E23–E27, E28–E32) | je 4 ab A5 (A5–A8, A9–A12, A13–A16, A17–A20) |
| Kamera 1 … 8 | je 4 ab E33 (E33–E36, E37–E40, … E61–E64) | je 4 ab A21 (A21–A24, A25–A28, … A49–A52) |
| Modus aktiv, Kamera 1 … 8 | – | je 3 ab A53: AUTO, EIN, AUS (A53–A55, A56–A58, … A74–A76) |

**Umstieg von 1.3 und älter:** Die Nummern haben sich geändert. Den Baustein im Logikblatt löschen, neu einsetzen und neu verbinden.

## Ablauf

Kamera → Text per TCP → Baustein → Licht. Die Kamera braucht keine Anmeldung am HomeServer, der HomeServer keine Zugangsdaten der Kamera.

```
<Objekt>;<Kennung>;1        z. B.  CAM;einfahrt;1
```

- **Objekt** = E2, **Kennung** = Eingang der Kamera, Groß-/Kleinschreibung und Zeilenende egal.
- Die Kamera wiederholt das Telegramm, solange ihre Regel aktiv ist (z. B. alle 5 s). Bleibt es aus, endet die Bewegung nach E4 (z. B. 15 s). `;0` beendet sie sofort, ist aber nicht nötig.
- Der Baustein lauscht direkt auf dem Port (Vorgabe **8096**), ohne Weiterleitung über den HomeServer. Den Port nicht ins Internet freigeben; mit E3 lassen sich die erlaubten Absender eingrenzen.

## Verhalten

Jede Kamera hat ein eigenes Licht (Ausgänge „Kamera n Licht“ und „Dimmwert“), dazu kommen vier Lichtgruppen (A6/A7, A10/A11, A14/A15, A18/A19). Beide folgen im Modus AUTO derselben Logik:

| Fall | Licht |
|---|---|
| Bewegung und dunkel | EIN bzw. Dimmwert „Bewegung“ |
| keine Bewegung mehr | AUS nach Ablauf der Nachlaufzeit; neue Bewegung startet sie neu |
| Grundhelligkeit > 0 und dunkel | dauerhaft auf diesem Wert, bei Bewegung heller; mit E11 abschaltbar (z. B. nachts) |
| von Hand eingeschaltet (Status 1) | Automatik greift nicht ein, bis der Status wieder 0 ist |
| von Hand ausgeschaltet, während die Automatik an hatte | bleibt aus, bis die Bewegung einmal zu Ende war |
| Sperre der Gruppe = 1 | wie Modus SPERRE für das Gruppenlicht und die Kameras, deren kleinste Gruppe diese ist |
| HS-Neustart | kein AUS; vorher automatisch eingeschaltetes Licht wird übernommen |

**Grenze:** Ein Druck auf EIN, während die Automatik das Licht schon eingeschaltet hat, ändert den Status nicht und ist nicht erkennbar – das Licht geht nach der Nachlaufzeit aus.

### Lichtgruppen

Der Eingang „Gruppen“ jeder Kamera ist die Summe der gewünschten Gruppen:

| Gruppe | G1 | G2 | G3 | G4 |
|---|---|---|---|---|
| Wert | 1 | 2 | 4 | 8 |

- Beispiele: 3 = G1+G2, 6 = G2+G3, 15 = alle, 0 = nur das eigene Kameralicht.
- Eine Gruppe ist aktiv, solange **mindestens eine** ihrer Kameras Bewegung meldet. Nachlauf, Dimmwert, Grundhelligkeit, Sperre und Handbetrieb hat jede Gruppe für sich.
- Das eigene Kameralicht nimmt Nachlauf, Dimmwert, Grundhelligkeit und Sperre der **kleinsten** eingetragenen Gruppe; bei 0 die Werte der Gruppe 1, aber nicht deren Sperre.
- Eine Kamera mit zwei Szenarien (z. B. Person links, Fahrzeug rechts) belegt zwei Plätze mit zwei Kennungen.

### Modus je Kamera

| Wert | Modus | Wirkung |
|---|---|---|
| 0 | AUTO | Helligkeit und Bewegung schalten |
| 1 | EIN | dauerhaft an mit Dimmwert „Bewegung“ |
| 2 | AUS | dauerhaft aus |
| 3 | SPERRE | aktueller Zustand bleibt, es wird weder EIN noch AUS gesendet |

- Die Bewegung wird in jedem Modus gemeldet.
- EIN und AUS fallen nach E12 (Vorgabe 12 h, 0 = nie) auf AUTO zurück, SPERRE nicht. Derselbe Modus noch einmal gewählt startet die Zeit nicht neu.
- Beim Wechsel auf AUTO wird sofort neu bewertet, ein Handbetrieb ist beendet.
- Nach einem HS-Neustart gelten Modus und Restzeit weiter; ist die Zeit abgelaufen, gilt AUTO.
- Gruppenlicht: an, sobald eine Kamera der Gruppe auf EIN steht; sonst lösen nur Kameras auf AUTO aus.
- Ausgänge „Modus AUTO/EIN/AUS aktiv“ (je 1 Bit, z. B. für Status-LEDs): je Kamera ist genau einer 1, bei SPERRE keiner. Gesendet wird nur bei Änderung – auch beim Rückfall auf AUTO – und einmal beim HS-Start. Beim Wechsel geht zuerst der alte auf 0, dann der neue auf 1.
- Modus-Eingang und Rückmeldung dürfen auf demselben KO liegen.
- EIN und AUS werden beim Wechsel einmal gesendet. Wird danach am Taster geschaltet, hält der Baustein nicht dagegen.

### Helligkeit

- Bis zu drei Sensoren: E5, E6, E7. Es zählt der **höchste gültige Wert** (A4): dunkel erst, wenn alle unter der Schwelle E9 liegen, hell ab E9 + E10.
- -1 = nicht vorhanden. Sendet ein Sensor länger als E8 (Vorgabe 120 min, 0 = keine Überwachung) kein Telegramm, rechnet der Baustein mit den übrigen weiter, bis er wieder sendet.
- Sind alle -1 oder ausgefallen, gilt es wie ohne Sensor als dunkel. Die Sensoren sollten deshalb zyklisch senden.

## Einrichten

1. Je Kamera einen Platz belegen: Kennung und Gruppen (Summe aus 1, 2, 4, 8).
2. Helligkeit (1 bis 3 Sensoren), Schwelle und Hysterese; je Gruppe Nachlaufzeit und **Status-KO** des Aktorkanals.
3. Ausgang „Licht“ (Schaltaktor) **oder** „Dimmwert“ (Dimmaktor) verbinden, je Kamera oder je Gruppe. Je Kamera zusätzlich den Lichtstatus.
4. In der Axis-Kamera: Empfänger TCP (Adresse des HomeServers, Port E1); Regel mit dem Szenario der AXIS Object Analytics als Bedingung und „Benachrichtigung über TCP senden“, solange die Regel aktiv ist.
5. Prüfen: Ausgang „Letztes Telegramm“ zeigt Uhrzeit, Absender und Kennung – auch bei falscher Kennung.

Von Hand testen (PowerShell): `$c=[Net.Sockets.TcpClient]::new('<HS>',8096); $b=[Text.Encoding]::ASCII.GetBytes("CAM;einfahrt;1"); $c.GetStream().Write($b,0,$b.Length); $c.Close()`

## Stand der Prüfung

Version 1.4: Logik in simulierter Zeit und TCP-Empfang mit echten Verbindungen unter Python 3.9 geprüft (`Quellen/test/test_14786.py`). Am HomeServer in Betrieb genommen (17.12.2026).

## Eingänge

- E1 TCP-Port [Zahl]
- E2 Objekt-Kennung im Telegramm [Text]
- E3 Erlaubte Absender-IPs, leer=alle [Text]
- E4 Bewegung Timeout nach letztem Telegramm [s Zahl]
- E5 Helligkeit 1, -1=ohne Sensor [Lux Zahl]
- E6 Helligkeit 2, -1=ohne Sensor [Lux Zahl]
- E7 Helligkeit 3, -1=ohne Sensor [Lux Zahl]
- E8 Helligkeit Ausfall ohne Telegramm nach, 0=nie [min Zahl]
- E9 Schwelle dunkel [Lux Zahl]
- E10 Hysterese [Lux Zahl]
- E11 Grundhelligkeit Freigabe [1 Bit]
- E12 Rückfallzeit EIN/AUS auf AUTO, 0=nie [h Zahl]
- E13 Gruppe 1 Nachlaufzeit [s Zahl]
- E14 Gruppe 1 Sperre Automatik [1 Bit]
- E15 Gruppe 1 Licht Status/Rückmeldung [1 Bit]
- E16 Gruppe 1 Dimmwert bei Bewegung [% Zahl]
- E17 Gruppe 1 Grundhelligkeit bei dunkel, 0=aus [% Zahl]
- E18 Gruppe 2 Nachlaufzeit [s Zahl]
- E19 Gruppe 2 Sperre Automatik [1 Bit]
- E20 Gruppe 2 Licht Status/Rückmeldung [1 Bit]
- E21 Gruppe 2 Dimmwert bei Bewegung [% Zahl]
- E22 Gruppe 2 Grundhelligkeit bei dunkel, 0=aus [% Zahl]
- E23 Gruppe 3 Nachlaufzeit [s Zahl]
- E24 Gruppe 3 Sperre Automatik [1 Bit]
- E25 Gruppe 3 Licht Status/Rückmeldung [1 Bit]
- E26 Gruppe 3 Dimmwert bei Bewegung [% Zahl]
- E27 Gruppe 3 Grundhelligkeit bei dunkel, 0=aus [% Zahl]
- E28 Gruppe 4 Nachlaufzeit [s Zahl]
- E29 Gruppe 4 Sperre Automatik [1 Bit]
- E30 Gruppe 4 Licht Status/Rückmeldung [1 Bit]
- E31 Gruppe 4 Dimmwert bei Bewegung [% Zahl]
- E32 Gruppe 4 Grundhelligkeit bei dunkel, 0=aus [% Zahl]
- E33 Kamera 1 Kennung [Text]
- E34 Kamera 1 Gruppen Summe aus 1=G1 2=G2 4=G3 8=G4, 0=keine [Zahl]
- E35 Kamera 1 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E36 Kamera 1 Licht Status/Rückmeldung [1 Bit]
- E37 Kamera 2 Kennung [Text]
- E38 Kamera 2 Gruppen Summe aus 1=G1 2=G2 4=G3 8=G4, 0=keine [Zahl]
- E39 Kamera 2 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E40 Kamera 2 Licht Status/Rückmeldung [1 Bit]
- E41 Kamera 3 Kennung [Text]
- E42 Kamera 3 Gruppen Summe aus 1=G1 2=G2 4=G3 8=G4, 0=keine [Zahl]
- E43 Kamera 3 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E44 Kamera 3 Licht Status/Rückmeldung [1 Bit]
- E45 Kamera 4 Kennung [Text]
- E46 Kamera 4 Gruppen Summe aus 1=G1 2=G2 4=G3 8=G4, 0=keine [Zahl]
- E47 Kamera 4 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E48 Kamera 4 Licht Status/Rückmeldung [1 Bit]
- E49 Kamera 5 Kennung [Text]
- E50 Kamera 5 Gruppen Summe aus 1=G1 2=G2 4=G3 8=G4, 0=keine [Zahl]
- E51 Kamera 5 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E52 Kamera 5 Licht Status/Rückmeldung [1 Bit]
- E53 Kamera 6 Kennung [Text]
- E54 Kamera 6 Gruppen Summe aus 1=G1 2=G2 4=G3 8=G4, 0=keine [Zahl]
- E55 Kamera 6 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E56 Kamera 6 Licht Status/Rückmeldung [1 Bit]
- E57 Kamera 7 Kennung [Text]
- E58 Kamera 7 Gruppen Summe aus 1=G1 2=G2 4=G3 8=G4, 0=keine [Zahl]
- E59 Kamera 7 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E60 Kamera 7 Licht Status/Rückmeldung [1 Bit]
- E61 Kamera 8 Kennung [Text]
- E62 Kamera 8 Gruppen Summe aus 1=G1 2=G2 4=G3 8=G4, 0=keine [Zahl]
- E63 Kamera 8 Modus 0=AUTO 1=EIN 2=AUS 3=SPERRE [Zahl]
- E64 Kamera 8 Licht Status/Rückmeldung [1 Bit]

## Ausgänge

- A1 Status [Text]
- A2 Letztes Telegramm [Text]
- A3 Dunkel [1 Bit]
- A4 Helligkeit verwendet, -1=kein Sensor [Lux Zahl]
- A5 Gruppe 1 Bewegung [1 Bit]
- A6 Gruppe 1 Licht [1 Bit]
- A7 Gruppe 1 Dimmwert [1 Byte %]
- A8 Gruppe 1 Handbetrieb [1 Bit]
- A9 Gruppe 2 Bewegung [1 Bit]
- A10 Gruppe 2 Licht [1 Bit]
- A11 Gruppe 2 Dimmwert [1 Byte %]
- A12 Gruppe 2 Handbetrieb [1 Bit]
- A13 Gruppe 3 Bewegung [1 Bit]
- A14 Gruppe 3 Licht [1 Bit]
- A15 Gruppe 3 Dimmwert [1 Byte %]
- A16 Gruppe 3 Handbetrieb [1 Bit]
- A17 Gruppe 4 Bewegung [1 Bit]
- A18 Gruppe 4 Licht [1 Bit]
- A19 Gruppe 4 Dimmwert [1 Byte %]
- A20 Gruppe 4 Handbetrieb [1 Bit]
- A21 Kamera 1 Bewegung [1 Bit]
- A22 Kamera 1 Licht [1 Bit]
- A23 Kamera 1 Dimmwert [1 Byte %]
- A24 Kamera 1 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A25 Kamera 2 Bewegung [1 Bit]
- A26 Kamera 2 Licht [1 Bit]
- A27 Kamera 2 Dimmwert [1 Byte %]
- A28 Kamera 2 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A29 Kamera 3 Bewegung [1 Bit]
- A30 Kamera 3 Licht [1 Bit]
- A31 Kamera 3 Dimmwert [1 Byte %]
- A32 Kamera 3 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A33 Kamera 4 Bewegung [1 Bit]
- A34 Kamera 4 Licht [1 Bit]
- A35 Kamera 4 Dimmwert [1 Byte %]
- A36 Kamera 4 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A37 Kamera 5 Bewegung [1 Bit]
- A38 Kamera 5 Licht [1 Bit]
- A39 Kamera 5 Dimmwert [1 Byte %]
- A40 Kamera 5 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A41 Kamera 6 Bewegung [1 Bit]
- A42 Kamera 6 Licht [1 Bit]
- A43 Kamera 6 Dimmwert [1 Byte %]
- A44 Kamera 6 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A45 Kamera 7 Bewegung [1 Bit]
- A46 Kamera 7 Licht [1 Bit]
- A47 Kamera 7 Dimmwert [1 Byte %]
- A48 Kamera 7 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A49 Kamera 8 Bewegung [1 Bit]
- A50 Kamera 8 Licht [1 Bit]
- A51 Kamera 8 Dimmwert [1 Byte %]
- A52 Kamera 8 Modus-Rückmeldung 0/1/2/3 [Zahl]
- A53 Kamera 1 Modus AUTO aktiv [1 Bit]
- A54 Kamera 1 Modus EIN aktiv [1 Bit]
- A55 Kamera 1 Modus AUS aktiv [1 Bit]
- A56 Kamera 2 Modus AUTO aktiv [1 Bit]
- A57 Kamera 2 Modus EIN aktiv [1 Bit]
- A58 Kamera 2 Modus AUS aktiv [1 Bit]
- A59 Kamera 3 Modus AUTO aktiv [1 Bit]
- A60 Kamera 3 Modus EIN aktiv [1 Bit]
- A61 Kamera 3 Modus AUS aktiv [1 Bit]
- A62 Kamera 4 Modus AUTO aktiv [1 Bit]
- A63 Kamera 4 Modus EIN aktiv [1 Bit]
- A64 Kamera 4 Modus AUS aktiv [1 Bit]
- A65 Kamera 5 Modus AUTO aktiv [1 Bit]
- A66 Kamera 5 Modus EIN aktiv [1 Bit]
- A67 Kamera 5 Modus AUS aktiv [1 Bit]
- A68 Kamera 6 Modus AUTO aktiv [1 Bit]
- A69 Kamera 6 Modus EIN aktiv [1 Bit]
- A70 Kamera 6 Modus AUS aktiv [1 Bit]
- A71 Kamera 7 Modus AUTO aktiv [1 Bit]
- A72 Kamera 7 Modus EIN aktiv [1 Bit]
- A73 Kamera 7 Modus AUS aktiv [1 Bit]
- A74 Kamera 8 Modus AUTO aktiv [1 Bit]
- A75 Kamera 8 Modus EIN aktiv [1 Bit]
- A76 Kamera 8 Modus AUS aktiv [1 Bit]

## Dateien

- `14786_kameralicht.hslz` – Import im Experten: Logikbausteine → Importieren
- `Quellen/DE-log14786.html` – ausführliche Hilfe (im Experten über die Bausteinhilfe)
- `Quellen/src/…py`, `Quellen/config.json` – Quellcode; die `.hsl` erzeugt der Gira-Generator (HSL3 SDK, nicht enthalten)

iKOs bei Bedarf per CSV-Import anlegen: Kommunikationsobjekte → Extras → Datenabgleich → CSV-Datei synchronisieren/importieren.

[← zur Übersicht](../README.md)
