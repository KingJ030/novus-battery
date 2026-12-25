# Novus Battery

Tray battery indicator for the **Dark Project Novus Wireless** mouse on Linux.

<img width="42" height="31" alt="image" src="https://github.com/user-attachments/assets/d222a2c4-f9ad-41d4-8b1b-4c8ceffa3254" />

<img width="151" height="170" alt="menu" src="https://github.com/user-attachments/assets/613ef7b8-8cab-4dce-8495-1787f6b5cac1" />

<img width="238" height="169" alt="menu interval" src="https://github.com/user-attachments/assets/4b063d5b-2a67-4388-9009-1d8ffe5fab99" />


## Features
- Battery icon with percentage; green while on cable, red when low
- Notifications for low, critical (10%) and full
- Right-click menu: refresh, interval, alert threshold

## Install
Requires Python 3.8+ and PyQt6 (Arch/CachyOS: `sudo pacman -S python-pyqt6`).

    ./install.sh

## Supported IDs
| USB ID | Mode | Status |
| --- | --- | --- |
| 3554:fb0a | 2.4 GHz receiver | tested |
| 3554:fb09 | cable | tested |
| 3554:f553 | alternate receiver | untested |

Tested on CachyOS with KDE Plasma.

## Command line
`--once` prints one reading, `--json` prints a line for Waybar.

## How it works
Sends the read-only CompX battery query (report `0x08`, command `0x04`) over hidraw.
Unofficial project, not affiliated with Dark Project.
