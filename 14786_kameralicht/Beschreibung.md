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
