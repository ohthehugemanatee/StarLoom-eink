# Home Assistant API notes

The renderer sends one request per entity, checked against Home Assistant 2026.12.4:

```
GET {HOMEASSISTANT_URL}/api/states/{entity_id}
Authorization: Bearer {token}
```

`<name>` is the lowercase form of a name in `CHILDREN`.

| Entity | Source | Used |
|---|---|---|
| `sensor.<name>_choreops_stars` | ChoreOps | `state`, the balance as a decimal string (`"8.0"`) |
| `sensor.<name>_star_ledger` | A template sensor in the operator's Home Assistant config, filled by `choreops.get_ledger` | attribute `entries` |

Each row of `entries` is `[epoch seconds, amount, balance after, source, item name]`.

| Row | Counts as |
|---|---|
| Positive amount | Award, unless the source is `rewards` (a refund) or the name starts with `Increment ` or `Correction: ` |
| Negative amount | Spend, if the source is `rewards` or the name starts with `Goal: ` |

## Token

A long-lived access token carries the rights of its user. A user in the `system-read-only` group can read states and gets 401 on service calls. The Home Assistant UI does not offer that group; the websocket command `config/auth/update` sets it.
