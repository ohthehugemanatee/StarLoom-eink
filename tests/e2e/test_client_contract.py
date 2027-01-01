from datetime import UTC, datetime

import pytest

from starloom_eink.homeassistant import HomeAssistantError, fetch_children
from starloom_eink.starloom import ChildStats

from .conftest import NOW

pytestmark = pytest.mark.e2e


def test_fetch_children_matches_seed(homeassistant_url, token):
    assert fetch_children(homeassistant_url, token, ["Alice", "Bob"]) == [
        ChildStats("Alice", 6, datetime.fromtimestamp(NOW - 60, UTC), datetime.fromtimestamp(NOW - 30, UTC), "Make bed"),
        ChildStats("Bob", 0, None, None),
    ]


@pytest.mark.parametrize("name,reason", [("Carol", "unavailable"), ("Nobody", "HTTP 404")])
def test_child_without_a_total_raises(homeassistant_url, token, name, reason):
    with pytest.raises(HomeAssistantError, match=reason):
        fetch_children(homeassistant_url, token, [name])


def test_bad_token_raises(homeassistant_url, token):
    with pytest.raises(HomeAssistantError, match="HTTP 401"):
        fetch_children(homeassistant_url, "wrong", ["Alice"])
