# ---------------------------------------------------------------------------
# 14786 Kamera-Bewegung Licht (TCP)  -  Gira HomeServer HSL3
# (c) BadSmiley0815 / Elektro Rausch - GPL-3.0
#
# Kameras (z. B. Axis mit AXIS Object Analytics) melden Bewegung als Text per
# TCP direkt an den Baustein:  <Objekt>;<Kennung>;1   z. B.  CAM;einfahrt;1
#   - bis zu 8 Kameras, jede Seite 1, Seite 2 oder beiden zugeordnet
#   - keine Aus-Meldung noetig: aktiv, solange Telegramme kommen (Timeout)
#   - Licht je Seite: EIN bei Bewegung UND dunkel, AUS nach Nachlaufzeit
#   - Helligkeit mit Schwelle + Hysterese, Sperre je Seite
#   - Handbetrieb ueber Status-Eingang: Automatik schaltet Handlicht nicht aus
#   - Dimmwerte: Bewegung und (optional) Grundhelligkeit
# Code bewusst ASCII; Umlaute nur in den Labels (build.py).
# ---------------------------------------------------------------------------
import collections
import re
import selectors
import socket
import threading
import time

BLOCK_ID = 14786
BLOCK_VERSION = "1.0"
CAMS = 8
DEF_PORT = 8096
DEF_PREFIX = "CAM"
GRACE = 5.0          # s nach eigenem Schaltbefehl: Status darf nachlaufen
RESUME = 60.0        # s nach HS-Start: Automatik-Licht von vorher uebernehmen
MAX_CONN = 32
IDLE_CLOSE = 300.0   # s ohne Daten -> Verbindung schliessen
RETRY = 30.0         # s bis zum naechsten Versuch bei belegtem Port

# (identifier, Init, Label DE (ASCII, build.py setzt Umlaute), Label EN)
GENERAL_INPUTS = [
    ("port", DEF_PORT, "E1 TCP-Port [Zahl]", "I1 TCP port [number]"),
    ("prefix", DEF_PREFIX, "E2 Objekt-Kennung im Telegramm [Text]", "I2 Site prefix in telegram [text]"),
    ("ips", "", "E3 Erlaubte Absender-IPs, leer=alle [Text]", "I3 Allowed sender IPs, empty=all [text]"),
    ("timeout", 15, "E4 Bewegung Timeout nach letztem Telegramm [s Zahl]", "I4 Motion timeout after last telegram [s number]"),
    ("lux", -1, "E5 Helligkeit, -1=ohne Sensor [Lux Zahl]", "I5 Brightness, -1=no sensor [lux number]"),
    ("thr", 20, "E6 Schwelle dunkel [Lux Zahl]", "I6 Dark threshold [lux number]"),
    ("hyst", 10, "E7 Hysterese [Lux Zahl]", "I7 Hysteresis [lux number]"),
    ("base_ok", 1, "E8 Grundhelligkeit Freigabe [1 Bit]", "I8 Basic brightness enable [1 bit]"),
]
SIDE_INPUTS = [
    ("run", 180, "Nachlaufzeit [s Zahl]", "run-on time [s number]"),
    ("lock", 0, "Sperre Automatik [1 Bit]", "lock automatic [1 bit]"),
    ("state", 0, "Licht Status/Rueckmeldung [1 Bit]", "light status/feedback [1 bit]"),
    ("dim", 100, "Dimmwert bei Bewegung [% Zahl]", "dim value on motion [% number]"),
    ("base", 0, "Grundhelligkeit bei dunkel, 0=aus [% Zahl]", "basic brightness when dark, 0=off [% number]"),
]
CAM_INPUTS = [
    ("id", "", "Kennung [Text]", "identifier [text]"),
    ("side", 1, "Seite 1, 2, 3=beide [Zahl]", "side 1, 2, 3=both [number]"),
]
STORES = [("auto1", 0), ("auto2", 0)]     # Licht war von der Automatik eingeschaltet


def _build_lists():
    ins = list(GENERAL_INPUTS)
    for s in (1, 2):
        for ident, init, lde, len_ in SIDE_INPUTS:
            n = len(ins) + 1
            ins.append(("s%d_%s" % (s, ident), init, "E%d Seite %d %s" % (n, s, lde), "I%d Side %d %s" % (n, s, len_)))
    for c in range(1, CAMS + 1):
        for ident, init, lde, len_ in CAM_INPUTS:
            n = len(ins) + 1
            ins.append(("c%d_%s" % (c, ident), init, "E%d Kamera %d %s" % (n, c, lde), "I%d Camera %d %s" % (n, c, len_)))
    raw = [("s1_light", 0, "Seite 1 Licht [1 Bit]", "Side 1 light [1 bit]"),
           ("s2_light", 0, "Seite 2 Licht [1 Bit]", "Side 2 light [1 bit]"),
           ("s1_val", 0, "Seite 1 Dimmwert [1 Byte %]", "Side 1 dim value [1 byte %]"),
           ("s2_val", 0, "Seite 2 Dimmwert [1 Byte %]", "Side 2 dim value [1 byte %]"),
           ("s1_mot", 0, "Seite 1 Bewegung [1 Bit]", "Side 1 motion [1 bit]"),
           ("s2_mot", 0, "Seite 2 Bewegung [1 Bit]", "Side 2 motion [1 bit]")]
    raw += [("c%d_mot" % c, 0, "Kamera %d Bewegung [1 Bit]" % c, "Camera %d motion [1 bit]" % c) for c in range(1, CAMS + 1)]
    raw += [("dark", 0, "Dunkel [1 Bit]", "Dark [1 bit]"),
            ("s1_hand", 0, "Seite 1 Handbetrieb [1 Bit]", "Side 1 manual mode [1 bit]"),
            ("s2_hand", 0, "Seite 2 Handbetrieb [1 Bit]", "Side 2 manual mode [1 bit]"),
            ("status", "", "Status [Text]", "Status [text]"),
            ("last", "", "Letztes Telegramm [Text]", "Last telegram [text]")]
    outs = [(i, v, "A%d %s" % (n + 1, d), "O%d %s" % (n + 1, e)) for n, (i, v, d, e) in enumerate(raw)]
    return ins, outs


INPUTS, OUTPUTS = _build_lists()
TEXT_OUTPUTS = ("status", "last")
LIGHT_OUTPUTS = ("s1_light", "s2_light", "s1_val", "s2_val")


# ------------------------------------------------------------------ Helfer
def _text(v):
    if v is None:
        return ""
    if isinstance(v, bytes):
        try:
            return v.decode("utf-8")
        except UnicodeDecodeError:
            return v.decode("iso-8859-15", "replace")
    return str(v)


def _f(v, default=0.0):
    try:
        x = float(_text(v).strip().replace(",", ".")) if isinstance(v, (bytes, str)) else float(v)
        return x if x == x and abs(x) != float("inf") else float(default)
    except (TypeError, ValueError):
        return float(default)


def _bit(v):
    return _f(v, 0) >= 0.5


def _pct(v):
    return int(round(min(100.0, max(0.0, _f(v, 0)))))


def ip_allowed(ip, rules):
    """rules: "192.0.2.10, 192.0.2.11" oder Netzanfang "192.0.2."; leer = alle."""
    items = [r for r in re.split(r"[,;\s]+", rules) if r]
    return not items or any(ip == r or (r.endswith(".") and ip.startswith(r)) for r in items)


class Parser(object):
    """Sucht Telegramme im Datenstrom - mit oder ohne Zeilenende, auch
    aneinandergehaengt oder auf mehrere Pakete verteilt."""

    def __init__(self, prefix):
        self.rx = re.compile(re.escape(prefix) + r"\s*;\s*([^;\r\n\x00]{1,40}?)\s*;\s*([01])", re.I)
        self.buf = ""

    def feed(self, data):
        self.buf += _text(data)
        out, end = [], 0
        for m in self.rx.finditer(self.buf):
            out.append((m.group(1).strip().lower(), int(m.group(2))))
            end = m.end()
        self.buf = self.buf[end:].lstrip("\r\n\x00 ")[-256:]
        return out

    def rest(self):
        t, self.buf = self.buf.strip(), ""
        return t


# ------------------------------------------------------------------ Logik
class Side(object):
    def __init__(self):
        self.on = False          # Automatik hat das Licht eingeschaltet
        self.until = None        # Ende Nachlauf
        self.cmd = None          # Zeit des letzten eigenen Schaltwechsels
        self.seen = False        # Status 1 seit eigenem EIN gesehen
        self.hand = False        # von Hand eingeschaltet
        self.block = False       # von Hand ausgeschaltet: bis Bewegungsende nichts
        self.base_block = False  # ... und keine Grundhelligkeit bis zum naechsten Dunkelwerden
        self.resume = False      # Licht war vor dem HS-Start von der Automatik an
        self.val = 0


class Engine(object):
    """Reine Logik, Zeit (monoton, s) wird von aussen uebergeben."""

    def __init__(self):
        self.p = {i[0]: i[1] for i in INPUTS}
        self.cam_last = {}       # Kennung -> Zeit des letzten Telegramms
        self.dark = None
        self.sides = {1: Side(), 2: Side()}
        self.t0 = None

    def set_inputs(self, vals):
        self.p.update(vals)

    def cams(self):
        out = []
        for c in range(1, CAMS + 1):
            ident = _text(self.p["c%d_id" % c]).strip().lower()
            if ident:
                out.append((c, ident, int(_f(self.p["c%d_side" % c], 1))))
        return out

    def telegram(self, ident, val, now):
        """Rueckgabe False = Kennung nicht eingetragen."""
        if not any(i == ident for _c, i, _s in self.cams()):
            return False
        if val:
            self.cam_last[ident] = now
        else:
            self.cam_last.pop(ident, None)     # ;0 = sofort beendet (optional)
        return True

    def _update_dark(self):
        lux, thr, hyst = _f(self.p["lux"], -1), _f(self.p["thr"], 20), max(0.0, _f(self.p["hyst"], 10))
        if lux < 0 or lux < thr:
            self.dark = True
        elif lux >= thr + hyst or self.dark is None:
            self.dark = False

    def _side(self, n, motion, now):
        s, p = self.sides[n], lambda k: self.p["s%d_%s" % (n, k)]
        state, lock = _bit(p("state")), _bit(p("lock"))
        settled = s.cmd is None or now - s.cmd >= GRACE
        # Licht war vor dem Neustart von der Automatik an: uebernehmen statt als Hand werten
        if s.resume:
            if now - self.t0 > RESUME:
                s.resume = False
            elif state and not s.on:
                s.resume, s.on, s.seen, s.cmd = False, True, True, now
                s.until = now + max(0.0, _f(p("run"), 180))
                s.val = _pct(p("dim"))
        # Handbetrieb aus dem Status ableiten
        if s.on:
            if state:
                s.seen = True
            elif s.seen and settled:                     # von Hand ausgeschaltet
                s.on, s.until, s.seen = False, None, False
                s.block = s.base_block = True
        elif s.hand:
            s.hand = state
        elif state and settled:
            s.hand = True
        # Bewegung
        if s.block and not motion:
            s.block = False
        if motion and self.dark and not (lock or s.hand or s.block):
            s.until = now + max(0.0, _f(p("run"), 180))
        if lock or s.hand or (s.until is not None and now >= s.until and not (motion and self.dark)):
            s.until = None
        # Grundhelligkeit
        base = _pct(p("base")) if self.dark and _bit(self.p["base_ok"]) else 0
        if not base:
            s.base_block = False
        if lock or s.hand or s.base_block:
            base = 0
        want = max(base, _pct(p("dim"))) if s.until is not None else base
        if (want > 0) != s.on:
            s.on, s.cmd, s.seen = want > 0, now, False
        s.val = want

    def tick(self, now):
        if self.t0 is None:
            self.t0 = now
        self._update_dark()
        tmo = max(1.0, _f(self.p["timeout"], 15))
        out, mot = {"c%d_mot" % c: 0 for c in range(1, CAMS + 1)}, {1: False, 2: False}
        for c, ident, side in self.cams():
            t = self.cam_last.get(ident)
            if t is not None and now - t < tmo:
                out["c%d_mot" % c] = 1
                for n in (1, 2):
                    if side == n or side == 3:
                        mot[n] = True
        for n in (1, 2):
            self._side(n, mot[n], now)
            s = self.sides[n]
            out["s%d_mot" % n] = int(mot[n])
            out["s%d_light" % n] = int(s.on)
            out["s%d_val" % n] = s.val
            out["s%d_hand" % n] = int(s.hand)
        out["dark"] = int(bool(self.dark))
        return out


# ------------------------------------------------------------------ TCP-Server
class Server(object):
    """Ein Thread fuer alle Verbindungen; meldet (ip, kennung, wert) bzw.
    (ip, None, text) fuer Unlesbares an on_msg."""

    def __init__(self, port, prefix, ips, on_msg):
        self.prefix, self.ips, self.on_msg = prefix, ips, on_msg
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind(("0.0.0.0", port))
            self.sock.listen(16)
            self.sock.setblocking(False)
        except OSError:
            self.sock.close()
            raise
        self.port = self.sock.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def alive(self):
        return self._thread.is_alive()

    def stop(self):
        self._stop.set()
        self._thread.join(2.0)

    def _run(self):
        sel, conns = selectors.DefaultSelector(), {}
        sel.register(self.sock, selectors.EVENT_READ)

        def close(c):
            ip, par, _t = conns.pop(c)
            sel.unregister(c)
            c.close()
            rest = par.rest()
            if rest:
                self.on_msg(ip, None, rest)

        try:
            while not self._stop.is_set():
                for key, _ev in sel.select(0.5):
                    c = key.fileobj
                    if c is self.sock:
                        self._accept(sel, conns)
                        continue
                    try:
                        data = c.recv(4096)
                    except (BlockingIOError, InterruptedError):
                        continue
                    except OSError:
                        data = b""
                    if not data:
                        close(c)
                        continue
                    conns[c][2] = time.monotonic()
                    for ident, val in conns[c][1].feed(data):
                        self.on_msg(conns[c][0], ident, val)
                now = time.monotonic()
                for c in [c for c, v in conns.items() if now - v[2] > IDLE_CLOSE]:
                    close(c)
        finally:
            for c in list(conns):
                c.close()
            self.sock.close()
            sel.close()

    def _accept(self, sel, conns):
        try:
            c, addr = self.sock.accept()
        except OSError:
            return
        if not ip_allowed(addr[0], self.ips):
            c.close()
            self.on_msg(addr[0], None, "Absender nicht erlaubt")
            return
        if len(conns) >= MAX_CONN:
            c.close()
            return
        c.setblocking(False)
        conns[c] = [addr[0], Parser(self.prefix), time.monotonic()]
        sel.register(c, selectors.EVENT_READ)


# ------------------------------------------------------------------ Baustein
class LogicModule:

    def __init__(self, hsl3):
        self.fw = hsl3
        self.debug = self.fw.create_debug_section()
        self.eng = Engine()
        self.srv = None
        self.srv_key = None
        self.srv_err = ""
        self.retry_at = 0.0
        self.queue = collections.deque(maxlen=200)
        self.lock = threading.Lock()
        self.pending = False
        self.last_txt = ""
        # Licht-Ausgaenge gelten beim Start als 0: nach einem HS-Neustart kein AUS senden
        self.sent = {k: 0.0 for k in LIGHT_OUTPUTS}
        self.stored = {}

    def on_init(self, inputs, store):
        self.debug.set("Baustein", "%d v%s" % (BLOCK_ID, BLOCK_VERSION))
        for n in (1, 2):
            self.stored[n] = int(_bit(store.value("auto%d" % n)))
            self.eng.sides[n].resume = bool(self.stored[n])
        self._read(inputs)
        self._run()
        self.fw.set_timer("tick", 1)

    def on_calc(self, inputs):
        self._read(inputs)
        self._run()

    def on_timer(self, timer):
        try:
            self._check_server()
            self._run()
        finally:
            self.fw.set_timer("tick", 1)

    def _read(self, inputs):
        self.eng.set_inputs({i[0]: inputs.value(i[0]) for i in INPUTS})
        self._check_server()

    # ------------------------------------------------------------ Server
    def _check_server(self):
        p = self.eng.p
        port = int(_f(p["port"], DEF_PORT))
        port = port if 0 < port < 65536 else DEF_PORT
        key = (port, _text(p["prefix"]).strip(" ;") or DEF_PREFIX, _text(p["ips"]).strip())
        now = time.monotonic()
        if key == self.srv_key and (self.srv is not None and self.srv.alive() or self.srv is None and now < self.retry_at):
            return
        if self.srv is not None:
            self.srv.stop()
            self.srv = None
        self.srv_key = key
        try:
            self.srv = Server(key[0], key[1], key[2], self._on_msg)
            self.srv_err = ""
        except OSError as e:
            self.srv_err = "Port %d nicht frei (%s)" % (key[0], e.errno)
            self.retry_at = now + RETRY

    def _on_msg(self, ip, ident, val):          # laeuft im Server-Thread
        with self.lock:
            self.queue.append((ip, ident, val, time.monotonic()))
            if self.pending:
                return
            self.pending = True
        try:
            self.fw.run_in_context(self._drain, ())
        except Exception:
            with self.lock:
                self.pending = False

    def _drain(self):
        with self.lock:
            items = list(self.queue)
            self.queue.clear()
            self.pending = False
        for ip, ident, val, t in items:
            if ident is None:
                txt = "%s ungueltig: %s" % (ip, val[:40])
            elif self.eng.telegram(ident, val, t):
                txt = "%s %s;%d" % (ip, ident, val)
            else:
                txt = "%s unbekannte Kennung: %s" % (ip, ident)
            self.last_txt = time.strftime("%H:%M:%S ") + txt
            self.debug.set("Letztes Telegramm", self.last_txt)
        self._run()

    # ------------------------------------------------------------ Ausgaenge
    def _status(self, out):
        if self.srv_err:
            return self.srv_err
        n = len(self.eng.cams())
        t = ["Bereit Port %d" % self.srv.port, "%d Kamera(s)" % n if n else "keine Kamera eingetragen",
             "dunkel" if out["dark"] else "hell"]
        for s in (1, 2):
            t.append("S%d %s" % (s, "Hand" if out["s%d_hand" % s] else "gesperrt" if _bit(self.eng.p["s%d_lock" % s])
                                 else "an" if out["s%d_light" % s] else "aus"))
        return ", ".join(t)

    def _run(self):
        try:
            out = self.eng.tick(time.monotonic())
            out["status"], out["last"] = self._status(out), self.last_txt
        except Exception as e:      # nie den HS-Logikthread abwuergen
            self.debug.log("Fehler: %r" % (e,))
            return
        for ident, _i, _d, _e in OUTPUTS:
            v = out[ident]
            v = _text(v).encode("ascii", "replace")[:120] if ident in TEXT_OUTPUTS else float(v)
            if self.sent.get(ident) != v:
                self.sent[ident] = v
                self.fw.set_output(ident, v)
        for n in (1, 2):
            s = self.eng.sides[n]
            a = int(s.on or s.resume)
            if a != self.stored[n]:
                self.stored[n] = a
                self.fw.set_store("auto%d" % n, a)
        self.debug.set("Status", out["status"])
