import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from starloom_eink.palette import PALETTE


@dataclass(frozen=True)
class Settings:
    homeassistant_url: str
    homeassistant_token: str = field(repr=False)
    children: list[str]
    tz: ZoneInfo
    date_format: str
    child_colors: dict[str, str]

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "Settings":
        for name in ("HOMEASSISTANT_URL", "HOMEASSISTANT_TOKEN", "CHILDREN"):
            if not env.get(name):
                raise ValueError(f"{name} is required")
        children = [name.strip() for name in env["CHILDREN"].split(",")]
        if not all(children) or len(children) > 4:
            raise ValueError("CHILDREN must be 1-4 comma-separated names")
        try:
            tz = ZoneInfo(env.get("TZ", "Europe/Berlin"))
        except (ZoneInfoNotFoundError, ValueError) as e:
            raise ValueError(f"TZ: {e}") from None
        try:
            colors = json.loads(env.get("CHILD_COLORS", "{}"))
        except json.JSONDecodeError as e:
            raise ValueError(f"CHILD_COLORS: {e}") from None
        if not isinstance(colors, dict) or not set(colors.values()) <= PALETTE.keys():
            raise ValueError(f"CHILD_COLORS must map names to one of {sorted(PALETTE)}")
        return cls(
            homeassistant_url=env["HOMEASSISTANT_URL"],
            homeassistant_token=env["HOMEASSISTANT_TOKEN"],
            children=children,
            tz=tz,
            date_format=env.get("DATE_FORMAT", "%d.%m."),
            child_colors=colors,
        )
