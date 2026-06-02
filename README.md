# Securpost — Home Assistant integration

Bring your Securpost smart mailbox into Home Assistant: real-time
mail-arrival events you can wire into any automation (TTS, lights,
mobile push via HA Companion, etc.).

## Features

- Each mailbox is added as a Home Assistant device exposing two entities:
  - `event.<name>_mailbox_event` — re-fires every event the API reports, mirroring
    its fields:
    - `event_type` — the mailbox state: `MAILBOX_CLOSED`, `MAILBOX_OPEN` or `UNKNOWN`
    - `trigger` attribute — `DETECTION` or `DEVICE_INIT`
    - `device_content` attribute — `LETTER`, `PARCEL`, `EMPTY`, `UNKNOWN` or `null`
  - `sensor.<name>_packages_awaiting` — deliveries waiting pickup
- OAuth 2.1 + PKCE account linking (no shared secret); HA re-prompts you to sign in
  again if the token is ever rejected
- One Securpost account per Home Assistant instance
- Cloud polling at the cadence advertised by the backend

## Install via HACS

Requires Home Assistant **2026.5.2** or newer.

1. Open **HACS → Integrations → ⋮ → Custom repositories**
2. Add `https://github.com/NovleeSAS/securpost-integration-ha` as type "Integration"
3. Install **Securpost**, restart Home Assistant
4. **Settings → Devices & Services → Add Integration → Securpost**
5. Sign into your Securpost account, grant access — devices show up automatically

## Example automation

```yaml
trigger:
  - platform: state
    entity_id: event.front_door_mailbox_event
condition:
  - "{{ trigger.to_state.attributes.event_type == 'MAILBOX_CLOSED' }}"
  - "{{ trigger.to_state.attributes.device_content == 'LETTER' }}"
action:
  - service: notify.mobile_app
    data:
      title: "Mail arrived"
      message: "A letter was just dropped in your mailbox"
```

The fired event mirrors the API one-to-one: `event_type` is the mailbox state, and
each event also carries `id`, `created_at`, `trigger` and `device_content` as
attributes, so automations match on the device's own fields and values.

## Support

Found a bug or have a question? Open an issue at
<https://github.com/NovleeSAS/securpost-integration-ha/issues>.

## License

MIT — see [LICENSE](./LICENSE).
