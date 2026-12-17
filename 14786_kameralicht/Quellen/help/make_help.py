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
    "lux": "Von der Wetterstation. Unbelegt (-1) = immer dunkel. Ein KO mit Wert 0 gilt als dunkel, bis der erste Messwert kommt.",
    "thr": "Darunter gilt es als dunkel.",
    "hyst": "Hell erst ab Schwelle + Hysterese. Größer wählen als der Anteil, den das eigene Licht am Sensor ausmacht.",
    "base_ok": "0 schaltet die Grundhelligkeit beider Seiten ab, z. B. nachts per Zeitschaltuhr. Bewegung schaltet weiter.",
    "run": "Läuft ab Ende der Bewegung; neue Bewegung startet sie neu.",
    "lock": "1 = Automatik aus; Licht, das die Automatik eingeschaltet hat, geht aus. Handlicht bleibt.",
    "state": "Status-KO des Aktorkanals, nicht das Schalt-KO. Nötig für den Handbetrieb.",
    "dim": "Wert am Dimmwert-Ausgang bei Bewegung.",
    "base": "Wert bei Dunkelheit ohne Bewegung. 0 = keine Grundhelligkeit.",
    "id": "Genau der mittlere Teil des Telegramms. Leer = Platz unbenutzt.",
    "side": "Welche Seite die Kamera schaltet. 3 = beide.",
}
INFO_EN = {
    "port": "The block listens directly on this port (no HTTP, no forwarding). Use each port only once per HomeServer.",
    "prefix": "First part of the telegram, case-insensitive. Other telegrams are discarded.",
    "ips": "Comma separated addresses, or a network start with trailing dot, e.g. <code>192.0.2.</code>",
    "timeout": "2–3× the camera's send interval, e.g. 15 s for 5 s.",
    "lux": "From the weather station. Unconnected (-1) = always dark. An object with value 0 counts as dark until the first reading.",
    "thr": "Below this it is dark.",
    "hyst": "Bright only from threshold + hysteresis. Choose it larger than the share of the own light at the sensor.",
    "base_ok": "0 switches off the basic brightness of both sides. Motion still switches.",
    "run": "Starts at the end of motion; new motion restarts it.",
    "lock": "1 = automatic off; light switched on by the automatic goes off. Manual light stays.",
    "state": "Status object of the actuator channel, not the switching object. Needed for manual mode.",
    "dim": "Value at the dim output on motion.",
    "base": "Value when dark without motion. 0 = no basic brightness.",
    "id": "Exactly the middle part of the telegram. Empty = unused.",
    "side": "Which side the camera switches. 3 = both.",
}
OUT_DE = {
    "light": "1, solange der Dimmwert größer 0 ist (auch bei Grundhelligkeit).",
    "val": "0–100 %. Für dimmbare Kanäle statt des 1-Bit-Ausgangs.",
    "mot": "Unabhängig von Helligkeit und Sperre.",
    "hand": "1 = von Hand eingeschaltet, Automatik wartet bis Status 0.",
    "status": "z. B. „Bereit Port 8096, 5 Kamera(s), dunkel, S1 an, S2 aus“.",
    "last": "Uhrzeit, Absender, Kennung – auch unbekannte und ungültige. Hilft bei der Inbetriebnahme.",
}
OUT_EN = {
    "light": "1 while the dim value is above 0 (also for basic brightness).",
    "val": "0–100 %. For dimmable channels instead of the 1 bit output.",
    "mot": "Independent of brightness and lock.",
    "hand": "1 = switched on manually, automatic waits for status 0.",
    "status": "Ready/port, cameras, dark/bright, state per side (German).",
    "last": "Time, sender, identifier – also unknown and invalid ones. Useful for commissioning.",
}

T = {
    "de": dict(
        title="Kamera-Bewegung Licht (TCP)",
        intro="Kameras melden Bewegung als Text per TCP direkt an den HomeServer. Der Baustein schaltet damit das Licht auf zwei Seiten "
              "(z. B. vorne/hinten), abhängig von der Helligkeit. Bis zu 8 Kameras.",
        sections=[
            ("Telegramm", [
                "<code>&lt;Objekt&gt;;&lt;Kennung&gt;;1</code>, z. B. <code>CAM;einfahrt;1</code> – Objekt = E2, Kennung = Eingang der Kamera.",
                "Die Kamera wiederholt das Telegramm, solange die Regel aktiv ist. Eine Aus-Meldung braucht es nicht: ohne Telegramm endet die Bewegung nach E4. "
                "Wer mag, sendet <code>;0</code> – dann endet sie sofort.",
                "Zeilenende ist egal. Es gibt keine Anmeldung; mit E3 nimmt der Baustein nur Telegramme bestimmter Adressen an. Den Port nicht ins Internet freigeben.",
            ]),
            ("Licht je Seite", [
                "<b>EIN</b> bei Bewegung und dunkel. <b>AUS</b>, wenn nach dem Ende der Bewegung die Nachlaufzeit abgelaufen ist. "
                "Das Licht brennt nach dem letzten Telegramm also Timeout + Nachlaufzeit.",
                "<b>Von Hand eingeschaltet</b> (Status wird 1, ohne dass die Automatik geschaltet hat): Die Automatik schaltet nicht aus, bis der Status wieder 0 ist.",
                "<b>Von Hand ausgeschaltet</b>, während die Automatik an hatte: bleibt aus, bis die Bewegung auf dieser Seite einmal zu Ende war.",
                "Ein Druck auf EIN, während die Automatik das Licht schon eingeschaltet hat, ändert den Status nicht und ist deshalb nicht erkennbar – das Licht geht nach der Nachlaufzeit aus.",
                "<b>HS-Neustart:</b> Der Baustein sendet kein AUS. Licht, das vorher die Automatik eingeschaltet hatte, übernimmt er (Nachlauf neu), anderes gilt als Handlicht.",
            ]),
            ("Einrichtung Axis-Kamera", [
                "Empfänger vom Typ TCP mit HomeServer-Adresse und Port E1 anlegen.",
                "Regel: Bedingung = Szenario der AXIS Object Analytics, Aktion = Benachrichtigung über TCP senden, solange die Regel aktiv ist, alle 5 s; Nachricht = Telegramm.",
            ]),
        ],
        warn="Stand 1.0: mit simulierten Kameras geprüft, noch nicht an einem echten HomeServer. Zuerst prüfen, ob der Port von den Kameras aus erreichbar ist (Ausgang „Letztes Telegramm“).",
        th_in=("Eingang", "Start", "Hinweis"), th_out=("Ausgang", "Hinweis"), h_in="Eingänge", h_out="Ausgänge", h_ver="Versionen",
        versions=[("1.0", "erste Version")]),
    "en": dict(
        title="Camera motion light (TCP)",
        intro="Cameras report motion as text via TCP directly to the HomeServer. The block switches the light on two sides "
              "(e.g. front/back) depending on brightness. Up to 8 cameras.",
        sections=[
            ("Telegram", [
                "<code>&lt;site&gt;;&lt;identifier&gt;;1</code>, e.g. <code>CAM;driveway;1</code> – site = I2, identifier = input of the camera.",
                "The camera repeats the telegram while its rule is active. No off message is needed: motion ends after I4. Optional <code>;0</code> ends it at once.",
                "Line ending does not matter. There is no login; I3 restricts the senders. Do not expose the port to the internet.",
            ]),
            ("Light per side", [
                "<b>ON</b> on motion while dark. <b>OFF</b> when the run-on time after the end of motion has elapsed.",
                "<b>Switched on manually</b> (status becomes 1 without the automatic): not switched off until the status is 0 again.",
                "<b>Switched off manually</b> while the automatic was on: stays off until motion on that side has ended once.",
                "Pressing ON while the automatic already switched the light on does not change the status and cannot be detected.",
                "<b>HS restart:</b> no OFF is sent. Light previously switched on by the automatic is taken over, other light counts as manual.",
            ]),
            ("Axis camera setup", [
                "Create a TCP recipient with the HomeServer address and port I1.",
                "Rule: condition = AXIS Object Analytics scenario, action = send notification through TCP while the rule is active, every 5 s; message = telegram.",
            ]),
        ],
        warn="Version 1.0: tested with simulated cameras, not yet on a real HomeServer. First check that the cameras can reach the port (output “Last telegram”).",
        th_in=("Input", "Init", "Note"), th_out=("Output", "Note"), h_in="Inputs", h_out="Outputs", h_ver="Versions",
        versions=[("1.0", "first version")]),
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
