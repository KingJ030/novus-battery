#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -c "import PyQt6" 2>/dev/null || { echo "Install PyQt6 first (Arch: sudo pacman -S python-pyqt6)"; exit 1; }
install -Dm755 novus_battery.py "$HOME/.local/bin/novus_battery.py"
sudo install -Dm644 70-novus-battery.rules /etc/udev/rules.d/70-novus-battery.rules
sudo udevadm control --reload
sudo udevadm trigger
mkdir -p "$HOME/.config/autostart"
cat > "$HOME/.config/autostart/novus-battery.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Novus Battery
Exec=/usr/bin/python3 "$HOME/.local/bin/novus_battery.py"
DESKTOP
echo "Done. Start now: setsid -f python3 ~/.local/bin/novus_battery.py"
