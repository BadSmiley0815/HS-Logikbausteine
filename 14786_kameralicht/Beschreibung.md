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
