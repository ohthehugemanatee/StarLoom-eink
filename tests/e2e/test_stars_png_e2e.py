import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from starloom_eink.app import app
from starloom_eink.palette import PALETTE
from starloom_eink.render import BORDER, card_box

pytestmark = pytest.mark.e2e


def get(monkeypatch, url, token):
    monkeypatch.setenv("HOMEASSISTANT_URL", url)
    monkeypatch.setenv("HOMEASSISTANT_TOKEN", token)
    monkeypatch.setenv("CHILDREN", "Alice,Bob")
    monkeypatch.delenv("CHILD_COLORS", raising=False)
    with TestClient(app) as client:
        return client.get("/stars.png")


def test_stars_png_from_seeded_home_assistant(monkeypatch, homeassistant_url, token):
    res = get(monkeypatch, homeassistant_url, token)
    assert res.status_code == 200
    with Image.open(io.BytesIO(res.content)) as img:
        img = img.convert("RGB")
        assert img.size == (800, 480)
        assert {c for _, c in img.getcolors(1 << 24)} <= set(PALETTE.values())
        bands = [img.getpixel((card_box(i, 2)[0] + BORDER + 2, BORDER + 2)) for i in range(2)]
    assert bands == [PALETTE["blue"], PALETTE["red"]]


def test_unreachable_home_assistant_is_503(monkeypatch, renderer_url):
    res = get(monkeypatch, "http://127.0.0.1:1", "whatever")
    assert res.status_code == 503
