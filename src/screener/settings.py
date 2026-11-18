from __future__ import annotations
import os
from pathlib import Path
from typing import Any
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


class Settings:
    def __init__(self, raw: dict):
        self.raw = raw

    @classmethod
    def load(cls, path: str | None = None) -> "Settings":
        load_dotenv(ROOT / ".env")
        p = Path(path or os.getenv("SCREENER_CONFIG") or ROOT / "config" / "settings.yaml")
        if not p.is_absolute():
            p = ROOT / p
        with open(p, encoding="utf-8") as f:
            return cls(yaml.safe_load(f))

    def get(self, dotted: str, default: Any = None) -> Any:
        cur: Any = self.raw
        for k in dotted.split("."):
            if not isinstance(cur, dict) or k not in cur:
                return default
            cur = cur[k]
        return cur

    @property
    def db_path(self) -> Path:
        p = Path(os.getenv("SCREENER_DB") or "data/screener.db")
        return p if p.is_absolute() else ROOT / p

    @staticmethod
    def secret(name: str) -> str:
        """Khoa bi mat CHI doc tu bien moi truong, khong ghi vao ma nguon/log/bao cao."""
        return os.getenv(name, "")
