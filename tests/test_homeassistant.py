from datetime import UTC, datetime

import httpx
import pytest

from starloom_eink.homeassistant import HomeAssistantError, fetch_children
from starloom_eink.starloom import ChildStats

TOKEN = "secret_token_value"
BASE = "http://ha.test:8123"
T = 1798700000


def entities(state="6.0", entries=()):
    return {
        "sensor.alice_choreops_stars": {"state": state, "attributes": {}},
        "sensor.alice_star_ledger": {"state": str(T), "attributes": {"entries": list(entries)}},
    }


def fetch(states, names=("Alice",), seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        entity = states.get(request.url.path.removeprefix("/api/states/"))
        return httpx.Response(200, json=entity) if entity else httpx.Response(404, text=TOKEN)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        return fetch_children(BASE + "/", TOKEN, list(names), client)


def test_total_award_and_spend():
    [child] = fetch(entities(entries=[
        [T, 1.0, 9.0, "chores", "Get dressed"],
        [T + 10, 1.0, 10.0, "chores", "Make bed"],
        [T + 20, -4.0, 6.0, "rewards", "Sweets"],
    ]))
    assert child == ChildStats(
        name="Alice",
        balance=6,
        last_award=datetime.fromtimestamp(T + 10, UTC),
        last_spend=datetime.fromtimestamp(T + 20, UTC),
        last_award_note="Make bed",
    )


def test_names_give_order_and_requests_carry_the_token():
    states = entities()
    states |= {k.replace("alice", "bob"): v for k, v in entities(state="0.0").items()}
    seen = []
    children = fetch(states, ("Bob", "Alice"), seen)
    assert [(c.name, c.balance) for c in children] == [("Bob", 0), ("Alice", 6)]
    assert all(r.method == "GET" and r.headers["authorization"] == f"Bearer {TOKEN}" for r in seen)


def test_empty_ledger():
    assert fetch(entities()) == [ChildStats("Alice", 6, None, None)]


@pytest.mark.parametrize("entry", [
    [T + 9, 2.0, 8.0, "manual", "Increment 2.0 Stars"],
    [T + 9, 2.0, 8.0, "manual", "Correction: miscounted"],
    [T + 9, 4.0, 8.0, "rewards", "Sweets"],
    [T + 9, -1.0, 5.0, "manual", "Decrement 1.0 Stars"],
    [T + 9, -1.0, 5.0, "manual", "Not listening after a warning"],
    [T + 9, -1.0, 5.0, "manual", ""],
])
def test_corrections_and_refunds_are_neither_award_nor_spend(entry):
    [child] = fetch(entities(entries=[
        [T, 1.0, 7.0, "chores", "Make bed"], [T + 1, -1.0, 6.0, "rewards", "Sweets"], entry,
    ]))
    assert child.last_award == datetime.fromtimestamp(T, UTC)
    assert child.last_spend == datetime.fromtimestamp(T + 1, UTC)


def test_goal_purchase_is_a_spend():
    [child] = fetch(entities(entries=[[T, -50.0, 6.0, "manual", "Goal: Kite"]]))
    assert child.last_spend == datetime.fromtimestamp(T, UTC)


@pytest.mark.parametrize("item,note", [
    ("🍽️ Bum in seat", "Bum in seat"),
    ("Practice 🎹⚽🕺🏼", "Practice"),
    ("Late: Make bed (2026-12-30)", "Make bed"),
    ("Bonus: Helped Zoë – twice", "Bonus: Helped Zoë – twice"),
])
def test_note_text(item, note):
    [child] = fetch(entities(entries=[[T, 1.0, 6.0, "manual", item]]))
    assert child.last_award_note == note


@pytest.mark.parametrize("entity", ["sensor.alice_choreops_stars", "sensor.alice_star_ledger"])
@pytest.mark.parametrize("broken", [
    None,
    {"state": "unavailable", "attributes": {}},
    {"state": "unknown", "attributes": {}},
])
def test_unreadable_entity_raises_without_token(entity, broken):
    with pytest.raises(HomeAssistantError, match=entity) as exc:
        fetch({**entities(), entity: broken})
    assert TOKEN not in str(exc.value)


def test_ledger_without_entries_raises():
    states = entities()
    states["sensor.alice_star_ledger"]["attributes"] = {}
    with pytest.raises(HomeAssistantError, match="no entries"):
        fetch(states)
