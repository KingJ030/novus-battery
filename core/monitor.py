"""Central battery monitor for Novus Battery."""

import threading
import time

from core.hid import read_battery
from core.config import load_config
from core.alerts import alerts


class BatteryMonitor:
    def __init__(self):
        self.config = load_config()
        self.lock = threading.Lock()

        self.status = {
            "percentage": None,
            "state": 0,
            "charging": False,
            "connected": False,
            "stale": False,
            "error": "Not initialized",
            "last_update": None,
        }

        self.sent_alerts = set()
        self.callbacks = []
        self.running = False
        self.thread = None

    def get_status(self):
        with self.lock:
            return dict(self.status)

    def add_callback(self, callback):
        self.callbacks.append(callback)

    def update(self):
        percentage, state, error = read_battery()

        with self.lock:
            if percentage is not None:
                self.status.update({
                    "percentage": percentage,
                    "state": state,
                    "charging": state == 1,
                    "connected": True,
                    "stale": False,
                    "error": None,
                    "last_update": time.time(),
                })
            else:
                self.status.update({
                    "error": error,
                    "stale": True,
                })

            status = dict(self.status)

        if percentage is not None:
            messages = alerts(
                percentage,
                state,
                self.config["low"],
                self.sent_alerts,
            )
        else:
            messages = []

        for callback in self.callbacks:
            callback(status, messages)

        return status

    def set_config(self, **kwargs):
        self.config.update(kwargs)

        from core.config import save_config
        save_config(self.config)

    def _run(self):
        while self.running:
            self.update()
            time.sleep(self.config["interval"])

    def start(self):
        if self.running:
            return

        self.running = True
        self.thread = threading.Thread(
            target=self._run,
            daemon=True,
        )
        self.thread.start()

    def stop(self):
        self.running = False
