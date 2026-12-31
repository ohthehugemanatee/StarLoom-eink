# StarLoom-eink

Renders an 800x480 six-color PNG for a Seeed reTerminal E1002 (Spectra 6) from Home Assistant, where [ChoreOps](https://github.com/ccpk1/choreops) keeps the children's stars. The panel fetches the image with ESPHome `online_image`. The service speaks plain HTTP and expects a reverse proxy to terminate TLS.

## Run

```sh
docker build -t starloom-eink .
docker run -p 8080:8080 -e HOMEASSISTANT_URL=http://ha.example:8123 -e HOMEASSISTANT_TOKEN=... -e CHILDREN=Anna,Ben starloom-eink
```

CI publishes `ghcr.io/ohthehugemanatee/starloom-eink` (`linux/amd64`) on every push to `main`, tagged `latest` and `sha-<7 char commit>`.

| Variable | Default | Meaning |
|---|---|---|
| `HOMEASSISTANT_URL` | required | Home Assistant base URL |
| `HOMEASSISTANT_TOKEN` | required | Long-lived access token of a non-admin user. Never logged |
| `CHILDREN` | required | One to four comma-separated names, in card order. Each needs `sensor.<name>_choreops_stars` and `sensor.<name>_star_ledger` |
| `TZ` | `Europe/Berlin` | Time zone for dates on the panel |
| `DATE_FORMAT` | `%d.%m.` | `strftime` format for dates |
| `CHILD_COLORS` | none | JSON object of child name to color (`black`, `white`, `red`, `yellow`, `green`, `blue`). Other children take blue, red, green, yellow in order, skipping colors already assigned |

The service does not start without the three required variables.

| Endpoint | Returns |
|---|---|
| `GET /healthz` | `ok` |
| `GET /stars.png` | The panel image, rendered on each request. 503 if Home Assistant is unreachable, returns an error or has no value for a child |
| `GET /test.png` | Six labelled color bars for checking the panel |

The E1002 showed all six `/test.png` colors as distinct on 2026-10-11, fetched with ESPHome `online_image` using `format: PNG` and `type: RGB`.

## Develop

```sh
pip install -e '.[test]'
pytest
python -m starloom_eink.testpattern out.png
python -m starloom_eink.render --demo tests/fixtures/demo.json out.png
```

The demo fixture is a JSON list of `{"name", "balance", "last_award", "last_spend", "last_award_note"}`; timestamps are ISO-8601 with a zone, or `null`. `last_award_note` is optional.

## End-to-end tests

`e2e/compose.yaml` runs a pinned Home Assistant image beside the renderer. The test session creates the first user through the onboarding API and sets the star entities as plain states, without ChoreOps. Onboarding works once, so recreate the stack between runs.

```sh
docker compose -f e2e/compose.yaml up -d --build
E2E_HOMEASSISTANT_URL=http://localhost:18123 E2E_RENDERER_URL=http://localhost:18081 pytest -m e2e
docker compose -f e2e/compose.yaml down -v
```

Without those variables the e2e tests are skipped.

## Live contract test

`tests/test_live_contract.py` reads a real Home Assistant and checks the response shape. It is skipped unless all three variables are set. Run it from a host that can reach the instance:

```sh
HOMEASSISTANT_URL=http://ha.example:8123 HOMEASSISTANT_TOKEN=... CHILDREN=Anna,Ben pytest tests/test_live_contract.py
```
