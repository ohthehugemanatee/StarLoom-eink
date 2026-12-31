import os
from datetime import datetime

import pytest

from starloom_eink.homeassistant import fetch_children

URL = os.environ.get("HOMEASSISTANT_URL")
TOKEN = os.environ.get("HOMEASSISTANT_TOKEN")
CHILDREN = os.environ.get("CHILDREN")


@pytest.mark.skipif(not (URL and TOKEN and CHILDREN), reason="HOMEASSISTANT_URL, HOMEASSISTANT_TOKEN, CHILDREN not set")
def test_live_instance_shape():
    children = fetch_children(URL, TOKEN, CHILDREN.split(","))
    assert children
    for child in children:
        assert child.name
        assert isinstance(child.balance, int)
        for stamp in (child.last_award, child.last_spend):
            assert stamp is None or (isinstance(stamp, datetime) and stamp.tzinfo is not None)
