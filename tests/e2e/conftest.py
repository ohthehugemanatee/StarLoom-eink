import os
import time

import httpx
import pytest

CLIENT_ID = "http://e2e.test/"
NOW = int(time.time())


def _env(name):
    value = os.environ.get(name)
    if not value:
        pytest.skip(f"{name} not set")
    return value.rstrip("/")


def _wait(url):
    deadline = time.monotonic() + 60
    while True:
        try:
            if httpx.get(url).status_code == 200:
                return
        except httpx.TransportError:
            pass
        if time.monotonic() > deadline:
            raise TimeoutError(url)
        time.sleep(0.5)


@pytest.fixture(scope="session")
def homeassistant_url():
    url = _env("E2E_HOMEASSISTANT_URL")
    _wait(f"{url}/api/onboarding")
    return url


@pytest.fixture(scope="session")
def renderer_url():
    url = _env("E2E_RENDERER_URL")
    _wait(f"{url}/healthz")
    return url


@pytest.fixture(scope="session")
def token(homeassistant_url):
    """Onboard a fresh Home Assistant, set the star entities, return a token."""
    user = {"name": "E2E", "username": "e2e", "password": "password123", "language": "en"}
    with httpx.Client(base_url=homeassistant_url, timeout=30) as ha:
        res = ha.post("/api/onboarding/users", json={**user, "client_id": CLIENT_ID}).raise_for_status()
        grant = {"grant_type": "authorization_code", "code": res.json()["auth_code"], "client_id": CLIENT_ID}
        access = ha.post("/auth/token", data=grant).raise_for_status().json()["access_token"]

        def seed(name, stars, entries):
            for entity, state, attributes in (
                ("choreops_stars", stars, {}),
                ("star_ledger", str(NOW), {"entries": entries}),
            ):
                ha.post(
                    f"/api/states/sensor.{name}_{entity}",
                    json={"state": state, "attributes": attributes},
                    headers={"Authorization": f"Bearer {access}"},
                ).raise_for_status()

        seed("alice", "6.0", [
            [NOW - 60, 8.0, 8.0, "chores", "Make bed"],
            [NOW - 30, -2.0, 6.0, "rewards", "Ice cream"],
        ])
        seed("bob", "0.0", [])
        seed("carol", "unavailable", [])
    return access
