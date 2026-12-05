from dataclasses import dataclass
from pathlib import Path
from yaml import safe_load
from .md_notif import *


@dataclass(frozen=True)  # Immutable profile config
class Profile:
    name: str
    columns: int
    startRow: int
    maxEmptyRows: int
    referenceColumn: int
    materialColumn: int
    countColumn: int
    week_order: list[str]


class ProfileRegistry:
    def __init__(self):
        self._profiles: list[Profile] = []

    def register(self, profile: Profile) -> Profile:
        if profile in self._profiles:
            msg_warning(f"Profile '{profile.name}' is already registered!")
            return profile
        self._profiles.append(profile)
        msg_info(f"Profile '{profile.name}' loaded")
        return profile

    def get_all(self) -> list[Profile]:
        return self._profiles


def loadProfilesYaml(path: Path, registry: ProfileRegistry):
    if not path.exists():
        msg_error(f"Config file not found: {path}")
        return

    with open(path, "r", encoding="utf-8") as file:
        config = safe_load(file) or {}

    for profile_dict in config.get("profiles", []):
        profile = Profile(**profile_dict)
        registry.register(profile)


registry = ProfileRegistry()
CONFIG_PATH = Path(__file__).resolve().parent.parent / "profiles.yaml"
loadProfilesYaml(CONFIG_PATH, registry)