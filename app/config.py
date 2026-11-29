import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    secret_key: str = ""
    session_https_only: bool = False

    @classmethod
    def from_env(cls):
        return cls(
            secret_key=os.getenv("SECRET_KEY", ""),
            session_https_only=os.getenv("SESSION_HTTPS_ONLY", "false").strip().lower() in ("1", "true", "yes")
        )