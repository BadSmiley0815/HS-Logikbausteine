"""Hilfe-Seiten DE/EN fuer 14786 (Ein-/Ausgangstabellen aus dem Quelltext)."""
import html
import os

CSS = ("body{font:14px/1.5 Arial,sans-serif;margin:16px;max-width:900px}table{border-collapse:collapse;width:100%}"
       "td,th{border:1px solid #ccc;padding:4px 6px;text-align:left;vertical-align:top}th{background:#eef}"
       "code{background:#f3f3f3;padding:0 3px}.w{background:#fff6e0;border-left:4px solid #e0a000;padding:6px 10px}")

INFO_DE = {
    "port": "Der Baustein lauscht direkt auf diesem Port (kein HTTP, keine Weiterleitung). Jeder Port nur einmal je HomeServer.",
    "prefix": "Erster Teil des Telegramms. Groß-/Kleinschreibung egal. Andere Telegramme werden verworfen.",
    "ips": "Adressen mit Komma getrennt, oder Netzanfang mit Punkt am Ende, z. B. <code>192.0.2.</code>",
    "timeout": "2–3× Sendeintervall der Kamera, z. B. 15 s bei 5 s.",
    "lux": "Von der Wetterstation. Es zählt der höchste gültige Wert von Helligkeit 1 bis 3. -1 = nicht vorhanden; alle -1 = immer dunkel. Ein KO mit Wert 0 gilt als dunkel, bis der erste Messwert kommt.",
    "lux2": "Weiterer Sensor, wie Helligkeit 1.",
    "lux3": "Weiterer Sensor, wie Helligkeit 1.",
    "lux_tmo": "Ein Sensor ohne Telegramm in dieser Zeit wird ignoriert, bis er wieder sendet. Sind alle still, gilt es als dunkel. Sensoren zyklisch senden lassen, sonst 0. Feste Werte zum Testen laufen ebenfalls ab.",
    "thr": "Darunter gilt es als dunkel.",
    "hyst": "Hell erst ab Schwelle + Hysterese. Größer wählen als der Anteil, den das eigene Licht am Sensor ausmacht.",
    "base_ok": "0 schaltet die Grundhelligkeit aller Gruppen ab, z. B. nachts per Zeitschaltuhr. Bewegung schaltet weiter.",
    "run": "Läuft ab Ende der Bewegung; neue Bewegung startet sie neu.",
    "lock": "1 = wie Modus SPERRE für das Gruppenlicht und das eigene Licht der Kameras, deren kleinste Gruppe diese ist: Zustand eingefroren, es wird weder EIN noch AUS gesendet.",
    "state": "Status-KO des Aktorkanals, nicht das Schalt-KO. Nötig für den Handbetrieb.",
    "dim": "Wert am Dimmwert-Ausgang bei Bewegung.",
    "base": "Wert bei Dunkelheit ohne Bewegung. 0 = keine Grundhelligkeit.",
    "id": "Genau der mittlere Teil des Telegramms. Leer = Platz unbenutzt.",
    "grp": "Werte der gewünschten Gruppen addieren, z. B. 3 = G1+G2, 6 = G2+G3, 15 = alle. 0 = nur das eigene Kameralicht. Das eigene Kameralicht nimmt Nachlauf, Dimmwert, Grundhelligkeit und Sperre der kleinsten eingetragenen Gruppe; bei 0 die Werte der Gruppe 1 ohne deren Sperre.",
    "fallback": "EIN und AUS fallen nach dieser Zeit auf AUTO zurück. Kommazahl möglich. SPERRE fällt nicht zurück.",
    "mode": "Aus der QC-Szene. Die Rückmeldung der Kamera darf auf demselben KO liegen. Andere Werte werden ignoriert.",
}
INFO_EN = {
    "port": "The block listens directly on this port (no HTTP, no forwarding). Use each port only once per HomeServer.",
    "prefix": "First part of the telegram, case-insensitive. Other telegrams are discarded.",
    "ips": "Comma separated addresses, or a network start with trailing dot, e.g. <code>192.0.2.</code>",
    "timeout": "2–3× the camera's send interval, e.g. 15 s for 5 s.",
    "lux": "From the weather station. The highest valid value of brightness 1 to 3 counts. -1 = not present; all -1 = always dark. An object with value 0 counts as dark until the first reading.",
    "lux2": "Further sensor, like brightness 1.",
    "lux3": "Further sensor, like brightness 1.",
    "lux_tmo": "A sensor without a telegram for this time is ignored until it sends again. If all are silent it counts as dark. Let sensors send cyclically, otherwise use 0. Fixed test values expire as well.",
    "thr": "Below this it is dark.",
    "hyst": "Bright only from threshold + hysteresis. Choose it larger than the share of the own light at the sensor.",
    "base_ok": "0 switches off the basic brightness of all groups. Motion still switches.",
    "run": "Starts at the end of motion; new motion restarts it.",
    "lock": "1 = like mode LOCK for the group light and for the own light of cameras whose lowest group this is: state frozen, neither ON nor OFF is sent.",
    "state": "Status object of the actuator channel, not the switching object. Needed for manual mode.",
    "dim": "Value at the dim output on motion.",
    "base": "Value when dark without motion. 0 = no basic brightness.",
    "id": "Exactly the middle part of the telegram. Empty = unused.",
    "grp": "Add the values of the wanted groups, e.g. 3 = G1+G2, 6 = G2+G3, 15 = all. 0 = only the camera's own light. The own light uses run-on, dim value, basic brightness and lock of the lowest group entered; with 0 the values of group 1 without its lock.",
    "fallback": "ON and OFF return to AUTO after this time. Decimals allowed. LOCK does not return.",
    "mode": "From the QC scene. The camera's feedback may use the same object. Other values are ignored.",
}
OUT_DE = {
    "light": "1, solange der Dimmwert größer 0 ist (auch bei Grundhelligkeit).",
    "val": "0–100 %. Für dimmbare Kanäle statt des 1-Bit-Ausgangs.",
    "mot": "Unabhängig von Helligkeit und Sperre.",
    "hand": "1 = von Hand eingeschaltet, Automatik wartet bis Status 0.",
    "fb": "Gewählter Modus; nach dem Rückfall wieder 0. Wird auch beim HS-Start gesendet.",
    "auto": "1, solange AUTO gilt, auch nach dem Rückfall. Für Status-LEDs: je Kamera ist genau einer der drei Ausgänge 1, bei SPERRE keiner. Gesendet nur bei Änderung und einmal beim HS-Start.",
    "ein": "1, solange EIN gewählt ist.",
    "aus": "1, solange AUS gewählt ist.",
    "lux_used": "Höchster gültiger Wert, mit dem gerade gerechnet wird.",
    "status": "z. B. „Bereit Port 8096, 5 Kamera(s), dunkel, G1 an, G2 aus, G3 aus, G4 aus“.",
    "last": "Uhrzeit, Absender, Kennung – auch unbekannte und ungültige. Hilft bei der Inbetriebnahme.",
}
OUT_EN = {
    "light": "1 while the dim value is above 0 (also for basic brightness).",
    "val": "0–100 %. For dimmable channels instead of the 1 bit output.",
    "mot": "Independent of brightness and lock.",
    "hand": "1 = switched on manually, automatic waits for status 0.",
    "fb": "Selected mode; 0 again after the fallback. Also sent at HS start.",
    "auto": "1 while AUTO applies, also after the fallback. For status LEDs: exactly one of the three outputs per camera is 1, none in LOCK. Sent on change only and once at HS start.",
    "ein": "1 while ON is selected.",
    "aus": "1 while OFF is selected.",
    "lux_used": "Highest valid value currently in use.",
    "status": "Ready/port, cameras, dark/bright, state per group (German).",
    "last": "Time, sender, identifier – also unknown and invalid ones. Useful for commissioning.",
}

T = {
    "de": dict(
        title="Kamera-Bewegung Licht (TCP)",
        intro="Kameras melden Bewegung als Text per TCP direkt an den HomeServer. Der Baustein schaltet damit Licht je Kamera und in vier Lichtgruppen "
              "(z. B. Haustür, Einfahrt, Garten), abhängig von der Helligkeit, mit Modus EIN/AUS/AUTO/SPERRE je Kamera. Bis zu 8 Kameras.",
        sections=[
            ("Telegramm", [
                "<code>&lt;Objekt&gt;;&lt;Kennung&gt;;1</code>, z. B. <code>CAM;einfahrt;1</code> – Objekt = E2, Kennung = Eingang der Kamera.",
                "Die Kamera wiederholt das Telegramm, solange die Regel aktiv ist. Eine Aus-Meldung braucht es nicht: ohne Telegramm endet die Bewegung nach E4. "
                "Wer mag, sendet <code>;0</code> – dann endet sie sofort.",
                "Zeilenende ist egal. Es gibt keine Anmeldung; mit E3 nimmt der Baustein nur Telegramme bestimmter Adressen an. Den Port nicht ins Internet freigeben.",
            ]),
            ("Modus je Kamera", [
                "<b>0 AUTO:</b> Helligkeit und Bewegung schalten. <b>1 EIN:</b> dauerhaft an mit dem Dimmwert „Bewegung“. <b>2 AUS:</b> dauerhaft aus. "
                "<b>3 SPERRE:</b> der aktuelle Zustand bleibt, es wird weder EIN noch AUS gesendet. Die Bewegung wird immer gemeldet.",
                "EIN und AUS fallen nach E12 auf AUTO zurück, SPERRE nicht. Derselbe Modus noch einmal gewählt startet die Zeit nicht neu.",
                "Beim Wechsel auf AUTO wird das Licht sofort nach Helligkeit und Bewegung neu bewertet, ein Handbetrieb ist damit beendet.",
                "<b>Gruppenlicht:</b> an, sobald eine Kamera der Gruppe auf EIN steht; sonst lösen nur Kameras auf AUTO aus. Stehen alle auf AUS, ist es aus.",
                "<b>HS-Neustart:</b> Modus und Restzeit bleiben erhalten; ist die Zeit inzwischen abgelaufen, gilt AUTO.",
                "EIN und AUS werden beim Wechsel einmal gesendet. Wird danach am Taster geschaltet, hält der Baustein nicht dagegen.",
            ]),
            ("Licht je Gruppe und je Kamera (AUTO)", [
                "Eine Kamera darf mehrere Gruppen schalten. Eine Gruppe ist aktiv, solange <b>mindestens eine</b> ihrer Kameras Bewegung meldet.",
                "<b>EIN</b> bei Bewegung und dunkel. <b>AUS</b>, wenn nach dem Ende der Bewegung die Nachlaufzeit abgelaufen ist. "
                "Das Licht brennt nach dem letzten Telegramm also Timeout + Nachlaufzeit.",
                "<b>Von Hand eingeschaltet</b> (Status wird 1, ohne dass die Automatik geschaltet hat): Die Automatik schaltet nicht aus, bis der Status wieder 0 ist.",
                "<b>Von Hand ausgeschaltet</b>, während die Automatik an hatte: bleibt aus, bis die Bewegung einmal zu Ende war.",
                "Ein Druck auf EIN, während die Automatik das Licht schon eingeschaltet hat, ändert den Status nicht und ist deshalb nicht erkennbar – das Licht geht nach der Nachlaufzeit aus.",
                "<b>HS-Neustart:</b> Der Baustein sendet kein AUS. Licht, das vorher die Automatik eingeschaltet hatte, übernimmt er (Nachlauf neu), anderes gilt als Handlicht.",
            ]),
            ("Einrichtung Axis-Kamera", [
                "Empfänger vom Typ TCP mit HomeServer-Adresse und Port E1 anlegen.",
                "Regel: Bedingung = Szenario der AXIS Object Analytics, Aktion = Benachrichtigung über TCP senden, solange die Regel aktiv ist, alle 5 s; Nachricht = Telegramm.",
            ]),
        ],
        warn="Stand 1.4: mit simulierten Kameras geprüft, noch nicht an einem echten HomeServer. Zuerst prüfen, ob der Port von den Kameras aus erreichbar ist (Ausgang „Letztes Telegramm“).",
        th_in=("Eingang", "Start", "Hinweis"), th_out=("Ausgang", "Hinweis"), h_in="Eingänge", h_out="Ausgänge", h_ver="Versionen",
        versions=[("1.4", "Vier Lichtgruppen statt zwei Seiten; der Kamera-Eingang „Seite“ heißt „Gruppen“ und ist eine Bitmaske (1 = G1, 2 = G2, 4 = G3, 8 = G4). Nummern geändert: Baustein im Logikblatt löschen, neu einsetzen und neu verbinden."),
                  ("1.3", "Je Kamera drei 1-Bit-Ausgänge „Modus AUTO/EIN/AUS aktiv“ für Status-LEDs, hinten angehängt (A45–A68). E1–E54 und A1–A44 unverändert."),
                  ("1.2", "Ein- und Ausgänge gruppiert: zentral, Seite 1, Seite 2, dann je Kamera ein Block. Nummern geändert: Baustein im Logikblatt löschen, neu einsetzen und neu verbinden. Funktion wie 1.1."),
                  ("1.1", "Modus AUTO/EIN/AUS/SPERRE je Kamera mit Rückfall auf AUTO und Rückmeldung, eigenes Licht je Kamera und drei Helligkeitssensoren mit Maximum und Ausfallzeit. Geändert: Sperre je Seite friert den Zustand ein, bisher schaltete sie Automatik-Licht aus."),
                  ("1.0", "erste Version")]),
    "en": dict(
        title="Camera motion light (TCP)",
        intro="Cameras report motion as text via TCP directly to the HomeServer. The block switches light per camera and in four light groups "
              "(e.g. door, driveway, garden) depending on brightness, with a mode ON/OFF/AUTO/LOCK per camera. Up to 8 cameras.",
        sections=[
            ("Telegram", [
                "<code>&lt;site&gt;;&lt;identifier&gt;;1</code>, e.g. <code>CAM;driveway;1</code> – site = I2, identifier = input of the camera.",
                "The camera repeats the telegram while its rule is active. No off message is needed: motion ends after I4. Optional <code>;0</code> ends it at once.",
                "Line ending does not matter. There is no login; I3 restricts the senders. Do not expose the port to the internet.",
            ]),
            ("Mode per camera", [
                "<b>0 AUTO:</b> brightness and motion. <b>1 ON:</b> permanently on with the motion dim value. <b>2 OFF:</b> permanently off. "
                "<b>3 LOCK:</b> the current state stays, neither ON nor OFF is sent. Motion is always reported.",
                "ON and OFF return to AUTO after I12, LOCK does not. Selecting the same mode again does not restart the time.",
                "On return to AUTO the light is re-evaluated at once; manual mode ends.",
                "<b>Group light:</b> on as soon as one camera of the group is ON; otherwise only cameras in AUTO trigger it. Off if all are OFF.",
                "<b>HS restart:</b> mode and remaining time are kept; if the time has elapsed meanwhile, AUTO applies.",
                "ON and OFF are sent once at the change. Later wall switch operation is not overridden.",
            ]),
            ("Light per group and per camera (AUTO)", [
                "A camera may switch several groups. A group is active while <b>at least one</b> of its cameras reports motion.",
                "<b>ON</b> on motion while dark. <b>OFF</b> when the run-on time after the end of motion has elapsed.",
                "<b>Switched on manually</b> (status becomes 1 without the automatic): not switched off until the status is 0 again.",
                "<b>Switched off manually</b> while the automatic was on: stays off until motion in that group has ended once.",
                "Pressing ON while the automatic already switched the light on does not change the status and cannot be detected.",
                "<b>HS restart:</b> no OFF is sent. Light previously switched on by the automatic is taken over, other light counts as manual.",
            ]),
            ("Axis camera setup", [
                "Create a TCP recipient with the HomeServer address and port I1.",
                "Rule: condition = AXIS Object Analytics scenario, action = send notification through TCP while the rule is active, every 5 s; message = telegram.",
            ]),
        ],
        warn="Version 1.4: tested with simulated cameras, not yet on a real HomeServer. First check that the cameras can reach the port (output “Last telegram”).",
        th_in=("Input", "Init", "Note"), th_out=("Output", "Note"), h_in="Inputs", h_out="Outputs", h_ver="Versions",
        versions=[("1.4", "four light groups instead of two sides; the camera input “side” is now “groups”, a bit mask (1 = G1, 2 = G2, 4 = G3, 8 = G4). Numbers changed: delete the block on the logic sheet, insert it again and reconnect."),
                  ("1.3", "three 1 bit outputs per camera “mode AUTO/ON/OFF active” for status LEDs, appended at the end (O45–O68). I1–I54 and O1–O44 unchanged."),
                  ("1.2", "inputs and outputs grouped: general, side 1, side 2, then one group per camera. Numbers changed: delete the block on the logic sheet, insert it again and reconnect. Function as 1.1."),
                  ("1.1", "mode AUTO/ON/OFF/LOCK per camera with fallback to AUTO and feedback, separate light per camera and three brightness sensors with maximum and failure time. Changed: the side lock now freezes the state, it used to switch automatic light off."),
                  ("1.0", "first version")]),
}


def write(M, de, folder, version):
    for lang, t in T.items():

        lab = (lambda r: html.escape(de(r[2]))) if lang == "de" else (lambda r: html.escape(r[3]))
        ii, oo = (INFO_DE, OUT_DE) if lang == "de" else (INFO_EN, OUT_EN)
        o = ["<!DOCTYPE html><html lang='%s'><head><meta charset='utf-8'><title>14786 %s</title><style>%s</style></head><body>" % (lang, t["title"], CSS),
             "<h1>14786 %s</h1><p><b>ID 14786 &middot; Version %s</b></p><p>%s</p><p class='w'>%s</p>" % (t["title"], version, t["intro"], t["warn"])]
        for h, items in t["sections"]:
            o.append("<h2>%s</h2><ul>%s</ul>" % (h, "".join("<li>%s</li>" % i for i in items)))
        key = lambda k: k.split("_", 1)[1] if k[0] in "sc" and k[1].isdigit() else k
        o.append("<h2>%s</h2><table><tr>%s</tr>" % (t["h_in"], "".join("<th>%s</th>" % c for c in t["th_in"])))
        o += ["<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (lab(r), html.escape(str(r[1])), ii.get(key(r[0]), "")) for r in M.INPUTS]
        o.append("</table><h2>%s</h2><table><tr>%s</tr>" % (t["h_out"], "".join("<th>%s</th>" % c for c in t["th_out"])))
        o += ["<tr><td>%s</td><td>%s</td></tr>" % (lab(r), oo.get(key(r[0]), "")) for r in M.OUTPUTS]
        o.append("</table><h2>%s</h2><ul>%s</ul></body></html>" % (t["h_ver"], "".join("<li><b>%s</b> – %s</li>" % v for v in t["versions"])))
        with open(os.path.join(folder, "%s-log14786.html" % lang.upper()), "w", encoding="utf-8") as f:
            f.write("\n".join(o))
