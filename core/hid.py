"""HID communication with Dark Project Novus Wireless."""

import glob
import os
import select
import time

VID = 0x3554
PIDS = {0xFB09, 0xFB0A, 0xF553}

BODY = bytes([0x08, 0x04]) + bytes(14)
REQUEST = BODY + bytes([(0x55 - sum(BODY)) & 0xFF])


def find_nodes():
    """Find matching hidraw nodes."""
    for sys_path in glob.glob("/sys/class/hidraw/hidraw*"):
        try:
            with open(f"{sys_path}/device/uevent") as f:
                info = dict(
                    line.strip().split("=", 1)
                    for line in f
                    if "=" in line
                )

            _, vid, pid = (
                int(value, 16)
                for value in info["HID_ID"].split(":")
            )

            with open(f"{sys_path}/device/report_descriptor", "rb") as f:
                desc = f.read()

        except (OSError, KeyError, ValueError):
            continue

        if vid == VID and pid in PIDS and b"\x06\x02\xff" in desc:
            yield "/dev/" + os.path.basename(sys_path)


def query(node):
    """Query one HID node. Return (percentage, state) or None."""
    fd = os.open(node, os.O_RDWR | os.O_NONBLOCK)

    try:
        os.write(fd, REQUEST)
        end = time.monotonic() + 1.0

        while (left := end - time.monotonic()) > 0:
            if not select.select([fd], [], [], left)[0]:
                break

            response = os.read(fd, 64)

            if (
                len(response) >= 17
                and response[0] == 0x08
                and response[1] == 0x04
                and response[2] == 0
                and sum(response[:17]) & 0xFF == 0x55
                and 1 <= response[6] <= 100
            ):
                return response[6], response[7]

    finally:
        os.close(fd)

    return None


def read_battery():
    """Return (percentage, state, error)."""
    error = "receiver not found"

    for node in find_nodes():
        try:
            result = query(node)

        except PermissionError:
            error = f"no permission on {node} (udev rule)"
            continue

        except OSError as exc:
            error = str(exc)
            continue

        if result:
            return (*result, None)

        error = "no reply (mouse asleep?)"

    return None, 0, error
