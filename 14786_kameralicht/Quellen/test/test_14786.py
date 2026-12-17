"""Tests 14786: Logik mit simulierter Zeit, Parser, echter TCP-Server,
LogicModule mit Fake-Framework. Aufruf: python test_14786.py"""
import importlib.util
import os
import socket
import sys
import threading
import time

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "hsl3_14786_kameralicht.py")
spec = importlib.util.spec_from_file_location("m", SRC)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
ok = True


def check(name, cond, info=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  %s" % (info,)))
    ok &= bool(cond)


class Sim(object):
    """Engine im Sekundentakt; echo=True: Aktor meldet Status nach 1 s zurueck."""

    def __init__(self, echo=True, **kw):
        self.e, self.now, self.echo, self.out = M.Engine(), 1000.0, echo, {}
        self.e.set_inputs(dict({"c1_id": "vorn", "c1_side": 1, "c2_id": b"Hinten", "c2_side": 2, "c3_id": "beide", "c3_side": 3,
                                "lux": 5, "s1_run": 60, "s2_run": 30}, **kw))
        self.act = {1: 0, 2: 0}

    def set(self, **kw):
        self.e.set_inputs(kw)

    def hand(self, n, v):
        self.act[n] = v
        self.set(**{"s%d_state" % n: v})

    def run(self, sec, cam=None, every=5):
        for i in range(int(sec)):
            if cam and i % every == 0:
                self.e.telegram(cam, 1, self.now)
            old = dict(self.out)
            self.out = self.e.tick(self.now)
            for n in (1, 2):
                k = "s%d_light" % n
                if self.echo and self.out[k] != old.get(k, 0):
                    self.act[n] = self.out[k]
            self.now += 1
            if self.echo:
                self.set(s1_state=self.act[1], s2_state=self.act[2])
        return self.out


s = Sim()
o = s.run(3)
check("Ruhe: alles aus, dunkel", not any(v for k, v in o.items() if k != "dark") and o["dark"] == 1, o)
o = s.run(20, "vorn")
check("Bewegung vorn: Licht 1 an, 100 %, Licht 2 aus", (o["s1_light"], o["s1_val"], o["s1_mot"], o["c1_mot"], o["s2_light"], o["s2_mot"]) == (1, 100, 1, 1, 0, 0), o)
o = s.run(9)
check("Timeout: 14 s nach letztem Telegramm noch Bewegung", o["s1_mot"] == 1, o)
o = s.run(2)
check("Timeout: danach Bewegung aus, Licht an", (o["s1_mot"], o["s1_light"]) == (0, 1), o)
o = s.run(50)
check("Nachlauf laeuft noch", o["s1_light"] == 1)
s.run(5, "vorn")
o = s.run(65)
check("Nachtrigger verlaengert", o["s1_light"] == 1)
o = s.run(15)
check("Nachlauf zu Ende: aus, kein Handbetrieb", (o["s1_light"], o["s1_val"], o["s1_hand"]) == (0, 0, 0), o)
o = s.run(10)
check("bleibt aus, kein Handbetrieb durch spaeten Status", (o["s1_light"], o["s1_hand"]) == (0, 0), o)
o = s.run(5, "beide")
check("Seite 3: beide Lichter", (o["s1_light"], o["s2_light"], o["c3_mot"]) == (1, 1, 1), o)
check("unbekannte Kennung abgelehnt", s.e.telegram("fremd", 1, s.now) is False)
s = Sim()
s.run(2, "hinten")
check("Kennung als bytes und Grossschreibung", s.out["s2_light"] == 1, s.out)
s.e.telegram("hinten", 0, s.now)
check(";0 beendet Bewegung sofort, Nachlauf bleibt", (lambda q: (q["s2_mot"], q["s2_light"]))(s.run(1)) == (0, 1))

s = Sim(lux=25)
check("Hysterese: Start zwischen den Schwellen = hell", s.run(1)["dark"] == 0)
check("hell: Bewegung ja, Licht nein", (lambda q: (q["s1_mot"], q["s1_light"]))(s.run(5, "vorn")) == (1, 0))
s.set(lux=19.9)
check("unter Schwelle dunkel", s.run(1)["dark"] == 1)
s.set(lux=29.9)
check("in der Hysterese bleibt dunkel", s.run(1)["dark"] == 1)
s.set(lux=30)
check("ab Schwelle + Hysterese hell", s.run(1)["dark"] == 0)
check("Licht geht trotz Bewegung nach dem Hellwerden aus", s.run(90, "vorn")["s1_light"] == 0)
check("ohne Sensor immer dunkel", Sim(lux=-1).run(1)["dark"] == 1)

s = Sim(s1_lock=1)
o = s.run(10, "beide")
check("Sperre wirkt nur auf ihre Seite, Bewegung bleibt sichtbar", (o["s1_light"], o["s1_mot"], o["s2_light"]) == (0, 1, 1), o)
s = Sim()
s.run(10, "vorn")
s.set(s1_lock=1)
check("Sperre schaltet Automatik-Licht aus", s.run(1)["s1_light"] == 0)

s = Sim()
s.run(3)
s.hand(1, 1)
o = s.run(2)
check("Hand EIN erkannt, Ausgang bleibt 0", (o["s1_hand"], o["s1_light"]) == (1, 0), o)
seen = set()
for _ in range(300):
    seen.add(s.run(1, "vorn" if _ < 60 else None, 1)["s1_light"])
check("Handlicht: Automatik schaltet weder ein noch aus", seen == {0} and s.out["s1_hand"] == 1)
s.hand(1, 0)
check("Hand AUS beendet Handbetrieb", s.run(2)["s1_hand"] == 0)
check("danach Automatik wieder aktiv", s.run(3, "vorn")["s1_light"] == 1)
s.run(10, "vorn")
s.hand(1, 0)
o = s.run(30, "vorn")
check("von Hand aus waehrend Bewegung: bleibt aus", (o["s1_light"], o["s1_mot"]) == (0, 1), o)
s.run(20)
check("nach Bewegungsende schaltet neue Bewegung wieder", s.run(3, "vorn")["s1_light"] == 1)

s = Sim(echo=False)
s.run(5, "vorn")
check("ohne Status-Eingang: an und nach Nachlauf aus", s.out["s1_light"] == 1 and s.run(80)["s1_light"] == 0)

s = Sim(s1_base=30)
o = s.run(8)
check("Grundhelligkeit 30 %", (o["s1_val"], o["s1_light"], o["s2_val"], o["s1_hand"]) == (30, 1, 0, 0), o)
check("Bewegung hebt auf 100 %", s.run(5, "vorn")["s1_val"] == 100)
check("nach Nachlauf zurueck auf 30 %", s.run(90)["s1_val"] == 30)
s.set(base_ok=0)
check("Freigabe weg: aus", s.run(8)["s1_light"] == 0)
check("ohne Freigabe schaltet Bewegung trotzdem", s.run(3, "vorn")["s1_val"] == 100)
s.set(base_ok=1)
s.run(90)
s.hand(1, 0)
check("Grundlicht von Hand aus: bleibt aus", s.run(60)["s1_val"] == 0)
s.set(lux=100); s.run(3); s.set(lux=5)
check("... bis zum naechsten Dunkelwerden", s.run(3)["s1_val"] == 30)

s = Sim()
s.e.sides[1].resume = True
s.run(3)
s.hand(1, 1)
o = s.run(3)
check("Neustart: Automatik-Licht uebernommen", (o["s1_light"], o["s1_hand"]) == (1, 0), o)
check("... und nach Nachlauf aus", s.run(70)["s1_light"] == 0)

P = M.Parser("CAM")
check("Parser: Zeilenende, Leerzeichen, Gross/klein", P.feed(b"CAM;Einfahrt;1\r\ncam ; tuer ; 1\n") == [("einfahrt", 1), ("tuer", 1)])
check("Parser: aneinander ohne Trennung", P.feed(b"CAM;a;1CAM;b;1CAM;c;0") == [("a", 1), ("b", 1), ("c", 0)])
check("Parser: verteilt", P.feed(b"CAM;ein") == [] and P.feed(b"fahrt;1") == [("einfahrt", 1)])
check("Parser: fremdes Objekt", P.feed(b"XY;a;1") == [] and P.rest() == "XY;a;1")
P.feed(b"x" * 100000)
check("Parser: Puffer begrenzt", len(P.buf) <= 256)
check("IP-Filter", M.ip_allowed("192.0.2.7", "") and M.ip_allowed("192.0.2.7", "192.0.2.") and M.ip_allowed("192.0.2.7", "192.0.2.1, 192.0.2.7")
      and not M.ip_allowed("192.0.2.70", "192.0.2.7") and not M.ip_allowed("10.0.0.1", "192.0.2."))
check("Zahlen robust", M._f(b"12,5") == 12.5 and M._f("x", 7) == 7 and M._f(float("nan"), 3) == 3)


# ---- LogicModule mit echtem TCP
class Slots(dict):
    def value(self, k):
        return self[k]

    def changed(self, k):
        return True


class Dbg(object):
    def __init__(self): self.d, self.l = {}, []
    def set(self, k, v): self.d[k] = v
    def log(self, m): self.l.append(m)


class FW(object):
    def __init__(self): self.out, self.calls, self.store, self.dbg, self.lock = {}, [], {}, Dbg(), threading.RLock()
    def create_debug_section(self): return self.dbg
    def set_timer(self, k, s): pass
    def set_store(self, k, v): self.store[k] = v
    def run_in_context(self, f, a):
        with self.lock: f(*a)

    def set_output(self, k, v):
        assert isinstance(v, (int, float, bytes)), (k, v)
        self.out[k] = v
        self.calls.append((k, v))


def free_port():
    q = socket.socket(); q.bind(("127.0.0.1", 0)); p = q.getsockname()[1]; q.close()
    return p


def send(port, data, hold=0.0):
    c = socket.create_connection(("127.0.0.1", port), 2); c.sendall(data); time.sleep(hold); c.close()


def wait(f, t=4):
    e = time.time() + t
    while time.time() < e:
        if f():
            return True
        time.sleep(0.02)
    return False


port = free_port()
vals = Slots({i[0]: (i[1].encode() if isinstance(i[1], str) else i[1]) for i in M.INPUTS})
vals.update(port=port, c1_id=b"einfahrt", c2_id=b"garten", c2_side=2, lux=3.0)
fw = FW(); m = M.LogicModule(fw)
m.on_init(vals, Slots(auto1=0, auto2=0))
check("Start: Status bereit, kein AUS an die Lichter gesendet", fw.out["status"].startswith(b"Bereit Port %d, 2 Kamera(s), dunkel" % port)
      and not [c for c in fw.calls if c[0] in M.LIGHT_OUTPUTS], fw.calls)
send(port, b"CAM;einfahrt;1")
check("TCP: Licht 1 an, Dimmwert 100, gemerkt", wait(lambda: fw.out.get("s1_light") == 1.0 and fw.store.get("auto1") == 1) and fw.out["s1_val"] == 100.0)
keep = socket.create_connection(("127.0.0.1", port), 2)
keep.sendall(b"CAM;gar"); time.sleep(0.1); keep.sendall(b"ten;1\n")
check("TCP: stehende Verbindung, geteiltes Telegramm", wait(lambda: fw.out.get("s2_light") == 1.0))
send(port, b"CAM;fremd;1")
check("TCP: unbekannte Kennung im Klartext", wait(lambda: b"unbekannte Kennung: fremd" in fw.out["last"]), fw.out["last"])
send(port, b"GET / HTTP/1.1\r\n\r\n")
check("TCP: Unsinn wird gemeldet, Server lebt", wait(lambda: b"ungueltig: GET" in fw.out["last"]) and m.srv.alive(), fw.out["last"])
many = [threading.Thread(target=send, args=(port, b"CAM;einfahrt;1\n" * 50, 0.1)) for _ in range(20)]
[t.start() for t in many]; [t.join() for t in many]
send(port, b"CAM;garten;1")
check("TCP: 20 gleichzeitig, danach normal", wait(lambda: b"garten;1" in fw.out["last"]) and not fw.dbg.l, fw.dbg.l)
vals["ips"] = b"192.0.2."; m.on_calc(vals)
send(port, b"CAM;garten;1")
check("TCP: fremder Absender abgewiesen", wait(lambda: b"Absender nicht erlaubt" in fw.out["last"]), fw.out["last"])
keep.close()
p2 = free_port(); vals.update(port=p2, ips=b""); m.on_calc(vals)
send(p2, b"CAM;einfahrt;1")
check("Portwechsel im Betrieb", wait(lambda: b"einfahrt;1" in fw.out["last"]) and (b"Port %d" % p2) in fw.out["status"])
try:
    send(port, b"x"); gone = False
except OSError:
    gone = True
check("alter Port geschlossen", gone)
real = M.Server


def busy(*a):
    raise OSError(98, "belegt")


M.Server = busy; vals["port"] = p2 + 1; m.on_calc(vals)
check("belegter Port im Status, Logik laeuft weiter", b"nicht frei" in fw.out["status"], fw.out["status"])
M.Server = real; m.retry_at = 0; vals["port"] = p2 + 1; m.on_timer(None)
check("neuer Versuch nach Wartezeit", fw.out["status"].startswith(b"Bereit"), fw.out["status"])
m.srv.stop()
print("Alle Tests bestanden" if ok else "FEHLER")
sys.exit(0 if ok else 1)
