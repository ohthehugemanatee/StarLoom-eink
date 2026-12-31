from zoneinfo import ZoneInfo

import pytest

from starloom_eink.config import Settings

BASE = {"HOMEASSISTANT_URL": "http://ha:8123", "HOMEASSISTANT_TOKEN": "ha_secret", "CHILDREN": "Anna, Bob"}


def test_defaults():
    s = Settings.from_env(BASE)
    assert s.homeassistant_url == "http://ha:8123"
    assert s.homeassistant_token == "ha_secret"
    assert s.children == ["Anna", "Bob"]
    assert s.tz == ZoneInfo("Europe/Berlin")
    assert s.date_format == "%d.%m."
    assert s.child_colors == {}


def test_overrides():
    env = {**BASE, "TZ": "UTC", "DATE_FORMAT": "%d/%m", "CHILD_COLORS": '{"Anna": "green"}'}
    s = Settings.from_env(env)
    assert s.tz == ZoneInfo("UTC")
    assert s.date_format == "%d/%m"
    assert s.child_colors == {"Anna": "green"}


@pytest.mark.parametrize("missing", ["HOMEASSISTANT_URL", "HOMEASSISTANT_TOKEN", "CHILDREN"])
def test_required(missing):
    env = {k: v for k, v in BASE.items() if k != missing}
    with pytest.raises(ValueError, match=missing):
        Settings.from_env(env)


@pytest.mark.parametrize(
    "var,value",
    [
        ("TZ", "Mars/Olympus"),
        ("CHILD_COLORS", "{not json"),
        ("CHILD_COLORS", '{"Anna": "purple"}'),
        ("CHILD_COLORS", '["green"]'),
        ("CHILDREN", "Anna,,Bob"),
        ("CHILDREN", "A,B,C,D,E"),
    ],
)
def test_invalid(var, value):
    with pytest.raises(ValueError, match=var):
        Settings.from_env({**BASE, var: value})


def test_token_not_in_repr():
    assert "ha_secret" not in repr(Settings.from_env(BASE))
