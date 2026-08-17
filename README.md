# Securpost for Home Assistant

Connect your Securpost smart mailbox to Home Assistant. You get the current
mailbox contents, the number of deliveries waiting, and an event you can use to
trigger automations when mail arrives.

## Entities

Every mailbox shows up as a Home Assistant device with three entities:

- `sensor.<name>_mailbox_content` — what was last detected: Letter, Parcel,
  Empty or Unknown (translated to your HA language). It keeps its value across
  restarts, so you can put it on a dashboard card.
- `sensor.<name>_packages_awaiting` — how many deliveries are waiting to be
  picked up.
- `event.<name>_mailbox_event` — fires on each new mailbox event. Use this in
  automations. The attributes are described [below](#event-attributes).

Account linking uses OAuth 2.1 with PKCE, so there is no secret to copy around.
If the token is ever rejected, HA asks you to sign in again. One Securpost
account per Home Assistant instance. Data is polled from the cloud at the
interval the backend reports.

## Install

You need Home Assistant 2026.5.4 or later and [HACS](https://hacs.xyz).

Fastest way:

1. [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=NovleeSAS&repository=securpost-integration-ha&category=integration)
   then click **Download**.
2. Restart Home Assistant.
3. [![Add Integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=securpost),
   or go to **Settings → Devices & Services → Add Integration** and search for
   Securpost.
4. Sign in to Securpost and grant access. Your mailboxes are added on their
   own — you can connect before pairing any mailbox; its entities appear
   automatically once it is paired.

If the badges don't work, add the repo by hand: in HACS open
**Integrations → ⋮ → Custom repositories**, paste
`https://github.com/NovleeSAS/securpost-integration-ha`, pick the
**Integration** category, then download Securpost and restart. Set it up from
**Settings → Devices & Services** as above.

## Event attributes

`event.<name>_mailbox_event` mirrors the API. Its state (`event_type`) is the
mailbox state lowercased, and each event carries these attributes:

- `event_type`: `mailbox_closed`, `mailbox_open` or `unknown`
- `device_state`: `MAILBOX_CLOSED`, `MAILBOX_OPEN` or `UNKNOWN`
- `trigger`: `DETECTION` or `DEVICE_INIT`
- `device_content`: `LETTER`, `PARCEL`, `EMPTY`, `UNKNOWN` or `null`
- `id` and `created_at`: the event's id and timestamp

For dashboards use `sensor.<name>_mailbox_content` instead. The event only
updates when something happens, while the sensor always holds the current value
and persists across restarts.

## Example automation

```yaml
trigger:
  - platform: state
    entity_id: event.front_door_mailbox_event
condition:
  - "{{ trigger.to_state.attributes.event_type == 'mailbox_closed' }}"
  - "{{ trigger.to_state.attributes.device_content == 'LETTER' }}"
action:
  - service: notify.mobile_app
    data:
      title: "Mail arrived"
      message: "A letter was just dropped in your mailbox"
```

## Support

Open an issue at
<https://github.com/NovleeSAS/securpost-integration-ha/issues>.

## License

MIT, see [LICENSE](./LICENSE).
