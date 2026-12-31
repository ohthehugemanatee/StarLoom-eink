import io

import httpx
import pytest
from PIL import Image

pytestmark = pytest.mark.e2e


def test_renderer_healthz(renderer_url):
    assert httpx.get(f"{renderer_url}/healthz").text == "ok"


def test_renderer_test_png(renderer_url):
    res = httpx.get(f"{renderer_url}/test.png")
    assert res.headers["content-type"] == "image/png"
    with Image.open(io.BytesIO(res.content)) as img:
        assert img.size == (800, 480)
