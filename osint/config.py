import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load(path=None):
    path = Path(path or os.environ.get("OSINT_CONFIG", ROOT / "config" / "dyads.yaml"))
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    countries = cfg["countries"]
    for dyad_id, d in cfg["dyads"].items():
        for side in ("a", "b"):
            if d[side] not in countries:
                raise ValueError(f"{dyad_id}: unknown country {d[side]}")
        d.setdefault("wiki", [])
        d.setdefault("polymarket", [])
    return cfg


def db_path():
    return Path(os.environ.get("OSINT_DB", ROOT / "data" / "osint.db"))
