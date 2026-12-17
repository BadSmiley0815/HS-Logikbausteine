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
