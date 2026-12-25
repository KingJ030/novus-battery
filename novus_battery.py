#!/usr/bin/env python3
"""Battery level for Dark Project Novus Wireless (CompX, report 0x08).

  novus_battery.py          tray icon (needs python-pyqt6)
  novus_battery.py --once   print one reading
  novus_battery.py --json   one JSON line, for Waybar
"""
import glob
import json
import os
import select
import sys
import time

VID = 0x3554
PIDS = {0xFB09, 0xFB0A, 0xF553}  # cable, receiver, alternate receiver
BODY = bytes([0x08, 0x04]) + bytes(14)
REQUEST = BODY + bytes([(0x55 - sum(BODY)) & 0xFF])


def find_nodes():
    """hidraw nodes of the vendor interface (usage page 0xFF02)."""
    for sys_path in glob.glob("/sys/class/hidraw/hidraw*"):
        try:
            with open(f"{sys_path}/device/uevent") as f:
                info = dict(l.strip().split("=", 1) for l in f if "=" in l)
            _, vid, pid = (int(x, 16) for x in info["HID_ID"].split(":"))
            with open(f"{sys_path}/device/report_descriptor", "rb") as f:
                desc = f.read()
        except (OSError, KeyError, ValueError):
            continue
        if vid == VID and pid in PIDS and b"\x06\x02\xff" in desc:
            yield "/dev/" + os.path.basename(sys_path)


def query(node):
    fd = os.open(node, os.O_RDWR | os.O_NONBLOCK)
    try:
        os.write(fd, REQUEST)
        end = time.monotonic() + 1.0
        while (left := end - time.monotonic()) > 0:
            if not select.select([fd], [], [], left)[0]:
                break
            r = os.read(fd, 64)
            if (len(r) >= 17 and r[0] == 0x08 and r[1] == 0x04 and r[2] == 0
                    and sum(r[:17]) & 0xFF == 0x55 and 1 <= r[6] <= 100):
                return r[6], r[7]  # state: 0 battery, 1 charging, 2 full
    finally:
        os.close(fd)
    return None


def read_battery():
    """Return (percent, charging, error)."""
    error = "receiver not found"
    for node in find_nodes():
        try:
            result = query(node)
        except PermissionError:
            error = f"no permission on {node} (udev rule)"
            continue
        except OSError as e:
            error = str(e)
            continue
        if result:
            return (*result, None)
        error = "no reply (mouse asleep?)"
    return None, 0, error


CONFIG = os.path.expanduser("~/.config/novus_battery.json")


def load_config():
    cfg = {"interval": 60, "low": 20}
    try:
        with open(CONFIG) as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG, "w") as f:
        json.dump(cfg, f)


def alerts(pct, state, low, sent):
    """Return the messages to show now; `sent` remembers what was shown."""
    if state:  # on cable: re-arm the low alerts
        sent -= {"low", "critical"}
        if pct == 100 and "full" not in sent:
            sent.add("full")
            return ["Mouse fully charged"]
        return []
    sent.discard("full")
    if pct > low:
        sent -= {"low", "critical"}
    elif pct <= 10 and "critical" not in sent:
        sent |= {"low", "critical"}
        return [f"Battery critical: {pct}%"]
    elif "low" not in sent:
        sent.add("low")
        return [f"Battery low: {pct}%"]
    return []


def draw_icon(value, state, low, stale=False):
    """Battery shape, filled to the level, with the number on top."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap

    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    body = QRectF(2, 10, 55, 44)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#e0e0e0"))
    p.drawRoundedRect(QRectF(57, 23, 6, 18), 2, 2)  # terminal
    p.setBrush(QColor("#30343a"))
    p.drawRoundedRect(body, 8, 8)
    if value is not None:
        color = ("#6b7078" if stale else "#2e9d46" if state
                 else "#d32f2f" if value <= low else "#2979c9")
        clip = QPainterPath()
        clip.addRoundedRect(body, 8, 8)
        p.save()
        p.setClipPath(clip)
        p.fillRect(QRectF(body.x(), body.y(), body.width() * value / 100, body.height()),
                   QColor(color))
        p.restore()
    p.setPen(QPen(QColor("#e0e0e0"), 3))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(body, 8, 8)
    font = QFont()
    font.setPixelSize(26 if value == 100 else 34)
    font.setBold(True)
    p.setFont(font)
    p.setPen(QColor("#ffffff"))
    p.drawText(body, Qt.AlignmentFlag.AlignCenter, "?" if value is None else str(value))
    p.end()
    return pix


def tray():
    import fcntl
    lock = open(f"/run/user/{os.getuid()}/novus_battery.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return

    from PyQt6.QtCore import Qt, QTimer
    from PyQt6.QtGui import QActionGroup, QIcon
    from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    cfg = load_config()
    icon = QSystemTrayIcon()
    timer = QTimer()
    last = [None, ""]  # value and time, kept while the mouse sleeps
    sent = set()

    def update():
        pct, state, error = read_battery()
        if pct is not None:
            last[:] = pct, time.strftime("%H:%M")
            for text in alerts(pct, state, cfg["low"], sent):
                icon.showMessage("Novus", text)
        value = last[0]
        pix = draw_icon(value, state, cfg["low"], stale=pct is None)
        icon.setIcon(QIcon(pix))
        tip = "Novus: " + ("unknown" if value is None else f"{value}%")
        if state == 1:
            tip += " (charging)"
        if error:
            if value is not None:
                tip += f" - last reading at {last[1]}"
            tip += f" - {error}"
        icon.setToolTip(tip)

    def choices(menu, title, key, options):
        sub = menu.addMenu(title)
        group = QActionGroup(sub)
        for label, number in options:
            action = sub.addAction(label)
            action.setCheckable(True)
            action.setChecked(cfg[key] == number)
            group.addAction(action)

            def pick(_checked, number=number):
                cfg[key] = number
                save_config(cfg)
                timer.setInterval(cfg["interval"] * 1000)
                sent.clear()
                update()

            action.triggered.connect(pick)

    menu = QMenu()
    menu.addAction("Refresh now", update)
    choices(menu, "Interval", "interval",
            [("30 seconds", 30), ("1 minute", 60), ("5 minutes", 300)])
    choices(menu, "Alert at", "low", [("15%", 15), ("20%", 20), ("30%", 30)])
    menu.addSeparator()
    menu.addAction("Quit", app.quit)
    icon.setContextMenu(menu)

    icon.setIcon(QIcon.fromTheme("input-mouse"))
    icon.show()
    update()
    timer.timeout.connect(update)
    timer.start(cfg["interval"] * 1000)
    sys.exit(app.exec())


if __name__ == "__main__":
    if "--once" in sys.argv or "--json" in sys.argv:
        pct, state, error = read_battery()
        charging = state == 1
        if "--json" in sys.argv:
            text = "?" if pct is None else f"{pct}%"
            print(json.dumps({"text": f"🖱 {text}", "tooltip": error or ("charging" if charging else "battery")}))
        else:
            print(error if pct is None else f"{pct}%{' charging' if charging else ''}")
    else:
        tray()
