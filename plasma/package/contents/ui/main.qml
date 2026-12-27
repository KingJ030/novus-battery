
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import org.kde.plasma.plasmoid
import org.kde.plasma.workspace.dbus as DBus

PlasmoidItem {
    id: root

    preferredRepresentation: fullRepresentation

    Plasmoid.title: "Novus Battery"
    Plasmoid.icon: batteryIcon

    property int batteryPercentage: 0
    property bool charging: false
    property bool connected: false
    property bool refreshing: false
    property bool stale: false
    property string errorMessage: "Connecting..."
    property double lastUpdate: 0

    readonly property color batteryColor:
    stale ? "#6b7078" :
    batteryPercentage <= 20 ? "#e05252" :
    batteryPercentage <= 50 ? "#e5b94c" :
    "#50b879"

    readonly property string batteryIcon:
    !connected ? "battery-missing" :
    batteryPercentage <= 10 ? "battery-level-010" :
    batteryPercentage <= 20 ? "battery-level-020" :
    batteryPercentage <= 40 ? "battery-level-040" :
    batteryPercentage <= 60 ? "battery-level-060" :
    batteryPercentage <= 80 ? "battery-level-080" :
    "battery-level-100"

    function refreshBattery(force) {
        if (refreshing)
            return

            refreshing = true

            const reply = DBus.SessionBus.asyncCall({
                "service": "org.novus.Battery",
                "path": "/org/novus/Battery",
                "iface": "org.novus.Battery",
                "member": force ? "Refresh" : "GetStatus",
                "arguments": []
            })

            reply.finished.connect(function() {
                if (reply.isError) {
                    root.connected = false
                    root.errorMessage = "Daemon unavailable"
                } else {
                    try {
                        const status = JSON.parse(reply.value)

                        root.batteryPercentage = status.percentage ?? 0
                        root.charging = status.charging && !status.stale
                        root.stale = status.stale
                        root.connected = status.connected
                        root.errorMessage = status.error || ""
                        root.lastUpdate = status.last_update * 1000
                    } catch (e) {
                        root.errorMessage = "Invalid response"
                    }
                }

                root.refreshing = false
                reply.destroy()
            })
    }

    Component.onCompleted: refreshBattery()

    Timer {
        interval: 5000
        running: true
        repeat: true
        onTriggered: root.refreshBattery()
    }

    fullRepresentation: Item {
        Layout.preferredWidth: 260
        Layout.preferredHeight: 165

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 14
            spacing: 8

            RowLayout {
                Layout.fillWidth: true
                spacing: 4

                Label {
                    text: "Novus Wireless"
                    font.bold: true
                    font.pixelSize: 15
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignLeft
                }

                Label {
                    text: root.charging ? "⚡" : ""
                    visible: root.charging
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 4

                Label {
                    text: root.connected
                    ? root.batteryPercentage + "%"
                    : "--"
                    font.pixelSize: 30
                    font.bold: true
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignLeft
                }

                Label {
                    text: !root.connected
                    ? "Disconnected"
                    : root.stale ? "Last reading"
                    : root.charging ? "Charging" : "On battery"
                    opacity: 0.75
                    horizontalAlignment: Text.AlignRight
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 10
                Layout.minimumHeight: 10
                radius: 5
                color: Qt.darker(root.batteryColor, 2.5)

                Rectangle {
                    width: parent.width * Math.max(0, Math.min(100, root.batteryPercentage)) / 100
                    height: parent.height
                    radius: 5
                    color: root.batteryColor

                    Behavior on width {
                        NumberAnimation { duration: 250 }
                    }
                }
            }

            Item {
                Layout.fillHeight: true
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Label {
                    Layout.fillWidth: true
                    text: root.lastUpdate > 0
                    ? "Updated: " + new Date(root.lastUpdate).toLocaleTimeString()
                    : root.errorMessage
                    opacity: 0.65
                    font.pixelSize: 11
                    elide: Text.ElideRight
                }

                Button {
                    text: root.refreshing ? "..." : "Refresh"
                    enabled: !root.refreshing
                    Layout.alignment: Qt.AlignRight
                    onClicked: root.refreshBattery(true)
                }
            }
        }
    }
}
