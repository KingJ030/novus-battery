"""Configuration management for Novus Battery."""

import json
import os

CONFIG = os.path.expanduser("~/.config/novus_battery.json")


def load_config():
    cfg = {
        "interval": 60,
        "low": 20,
    }

    try:
        with open(CONFIG) as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass

    return cfg


def save_config(cfg):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)

    with open(CONFIG, "w") as f:
        json.dump(cfg, f, indent=4)
