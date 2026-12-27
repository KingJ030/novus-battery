"""D-Bus service for Novus Battery."""

import json
import sys

from PyQt6.QtCore import QObject, QTimer, pyqtClassInfo, pyqtSignal, pyqtSlot
from PyQt6.QtDBus import QDBusConnection

from core.monitor import BatteryMonitor

SERVICE_NAME = "org.novus.Battery"
OBJECT_PATH = "/org/novus/Battery"


@pyqtClassInfo("D-Bus Interface", SERVICE_NAME)
class BatteryService(QObject):
    batteryChanged = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.monitor = BatteryMonitor()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(self.monitor.config["interval"] * 1000)

        self.update()

    def update(self):
        status = self.monitor.update()
        self.batteryChanged.emit(json.dumps(status))

    @pyqtSlot(result=str)
    def GetStatus(self):
        return json.dumps(self.monitor.get_status())

    @pyqtSlot(result=str)
    def Refresh(self):
        self.update()
        return json.dumps(self.monitor.get_status())


def main():
    from PyQt6.QtCore import QCoreApplication

    app = QCoreApplication(sys.argv)
    connection = QDBusConnection.sessionBus()

    if not connection.isConnected():
        print("Cannot connect to session D-Bus.")
        return 1

    if not connection.registerService(SERVICE_NAME):
        print("Cannot register D-Bus service:", SERVICE_NAME)
        return 1

    service = BatteryService()

    flags = (
        QDBusConnection.RegisterOption.ExportAllSlots
        | QDBusConnection.RegisterOption.ExportAllSignals
    )

    if not connection.registerObject(OBJECT_PATH, service, flags):
        print("Cannot register D-Bus object:", OBJECT_PATH)
        return 1

    print(f"{SERVICE_NAME} is running.")
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
