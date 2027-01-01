import re
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime

import httpx

CORRECTION = ("Increment ", "Correction: ")


class HomeAssistantError(Exception):
    pass


@dataclass(frozen=True)
class ChildStats:
    name: str
    balance: int
    last_award: datetime | None
    last_spend: datetime | None
    last_award_note: str = ""


def _note(name: str) -> str:
    late = re.fullmatch(r"Late: (.*) \(\d{4}-\d\d-\d\d\)", name)
    text = late[1] if late else name
    # Panel font has no emoji.
    kept = (c for c in text if c < "\u2190" or unicodedata.category(c) not in {"So", "Sk", "Cf", "Mn"})
    return " ".join("".join(kept).split())


def _child(name: str, state: str, entries: list[list]) -> ChildStats:
    award = spend = None
    for at, amount, _balance, source, item in sorted(entries, key=lambda e: e[0]):
        if amount > 0 and source != "rewards" and not item.startswith(CORRECTION):
            award = (at, item)
        elif amount < 0 and (source == "rewards" or item.startswith("Goal: ")):
            spend = at
    return ChildStats(
        name=name,
        balance=int(float(state)),
        last_award=datetime.fromtimestamp(award[0], UTC) if award else None,
        last_spend=datetime.fromtimestamp(spend, UTC) if spend else None,
        last_award_note=_note(award[1]) if award else "",
    )


def fetch_children(
    base_url: str, token: str, names: list[str], client: httpx.Client | None = None
) -> list[ChildStats]:
    if client is None:
        with httpx.Client(timeout=10) as owned:
            return fetch_children(base_url, token, names, owned)

    def read(entity_id: str) -> dict:
        res = client.get(
            f"{base_url.rstrip('/')}/api/states/{entity_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        if res.status_code != 200:
            raise HomeAssistantError(f"{entity_id}: HTTP {res.status_code}")
        entity = res.json()
        if entity["state"] in ("unavailable", "unknown"):
            raise HomeAssistantError(f"{entity_id}: {entity['state']}")
        return entity

    children = []
    for name in names:
        stars = read(f"sensor.{name.lower()}_choreops_stars")
        ledger_id = f"sensor.{name.lower()}_star_ledger"
        entries = read(ledger_id)["attributes"].get("entries")
        if entries is None:
            raise HomeAssistantError(f"{ledger_id}: no entries")
        children.append(_child(name, stars["state"], entries))
    return children
