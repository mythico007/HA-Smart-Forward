# Smart Forward

[![Open Smart Forward in Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mythico007&repository=HA-Smart-Forward&category=integration)

Smart Forward is a Home Assistant custom integration that controls an existing call-forwarding switch using confirmed smartphone presence. It adds a safety-oriented decision and synchronization layer; it does not configure call-forwarding rules or communicate directly with a FRITZ!Box.

## Features

- Select one `device_tracker` or `person` entity and one existing `switch` through the Home Assistant UI.
- Optionally enable iPhone Wi-Fi presence. Smart Forward creates a private webhook for `home` and `away` shortcut events.
- Optionally enable Android Wi-Fi presence. Smart Forward creates a separate private webhook for Tasker, MacroDroid, or other Android automation apps.
- Debounce arrivals and departures independently. Unknown, unavailable, or changing tracker states do not trigger a switch operation.
- Choose **Auto**, **Force On**, or **Force Off** at any time.
- Optionally use the ICMP reachability of a fixed VPN IP as the Auto-mode signal instead of presence.
- Verify switch changes, retry failures a configurable number of times, and periodically reconcile the desired and actual states.
- Inspect presence, decisions, synchronization state, and diagnostic sensors.

### iPhone Wi-Fi shortcuts

Enable **Use iPhone Wi-Fi shortcut** during setup or in **Configure**. Smart Forward then creates:

- A private `/api/webhook/<id>` endpoint.
- An iPhone Wi-Fi presence device tracker.
- A webhook URL sensor containing the relative endpoint.

Create two iOS Shortcuts automations that run the **Get Contents of URL** action:

- **Join the home Wi-Fi:** `POST` JSON `{"status":"home"}`
- **Leave the home Wi-Fi:** `POST` JSON `{"status":"away"}`

Configure the request URL as `https://<your-home-assistant>/api/webhook/<id>`. Add the `Content-Type: application/json` header and disable confirmation prompts for reliable automation. Use a remote-capable Home Assistant URL when the iPhone will trigger `away` outside the home network.

The webhook accepts `home`, `present`, `away`, and `absent`. Unknown or malformed requests do not change presence. The iPhone tracker can be added to a Home Assistant person entity when desired.

### Android Wi-Fi automation

Enable **Use Android Wi-Fi automation** during setup or in **Configure**. Smart Forward creates a separate private webhook and Android Wi-Fi tracker.

Configure two Android automation actions for joining and leaving the home Wi-Fi:

- **Join:** HTTP `POST` to `https://<your-home-assistant>/api/webhook/<android-id>`
- **Leave:** HTTP `POST` to the same URL
- Body: `{"status":"home"}` when joining and `{"status":"away"}` when leaving
- Content type: `application/json`

The webhook accepts `home`, `present`, `away`, `absent`, and `unknown`. Use Tasker, MacroDroid, or a comparable app. When both iPhone and Android webhooks are enabled, the most recently received event controls Smart Forward.

## Installation

### Home Assistant 2026.11 and newer

Open **Settings → Marketplace**, search for **Smart Forward**, and install it. Until Smart Forward is accepted into the default catalog, use the button above or add `https://github.com/mythico007/HA-Smart-Forward` as a custom **Integration** repository.

### Home Assistant 2026.10 and older (HACS)

1. In Home Assistant, open **HACS → Integrations**, open the menu, and choose **Custom repositories**.
2. Add [`mythico007/HA-Smart-Forward`](https://github.com/mythico007/HA-Smart-Forward) and select **Integration** as the category.
3. Find **Smart Forward** in HACS and install it.
4. Restart Home Assistant.

### Manual

Copy `custom_components/smartforward` into `<config>/custom_components/`, creating the `custom_components` directory if needed, and restart Home Assistant.

After installation, go to **Settings → Devices & services → Add integration**, search for **Smart Forward**, and select:

- A smartphone `device_tracker` or `person` entity. The presence logic recognizes `home` and `not_home`; other states are treated as uncertain. To combine several trackers, add them to a Home Assistant Person and select that person.
- The existing call-forwarding `switch` entity to control.

Each call-forwarding switch can only be configured once. Options, including the selected presence source, can later be changed from the integration's **Configure** action; changing options reloads the integration.

## Operation

### Modes and controls

- **Auto**: With no VPN IP configured, confirmed absence turns call forwarding on and confirmed presence turns it off. If a VPN IP is configured, its confirmed reachability takes precedence over the tracker.
- **Force On / Force Off**: Immediately request the selected switch state, overriding Auto and the automatic-control switch.
- **Automatic**: Disable this switch to pause presence-based control in Auto mode. Re-enabling it resumes Auto decisions.
- **Sync**: Press the button to recalculate and apply the current decision immediately.

In Auto mode, an uncertain presence or VPN status means **Keep**: Smart Forward does not change the target switch. On startup, Auto decisions are held for the startup grace period. Force modes still take precedence.

### Options and defaults

| Option | Default | Allowed range |
| --- | ---: | ---: |
| Arrival confirmation delay | 5 seconds | 0–3,600 seconds, in 5-second steps |
| Absence confirmation delay | 120 seconds | 0–7,200 seconds, in 5-second steps |
| Startup grace period | 60 seconds | 0–3,600 seconds, in 5-second steps |
| Reconciliation interval | 900 seconds | 60–86,400 seconds, in 60-second steps |
| Maximum synchronization attempts | 3 | 1–3 |
| VPN IP ping interval | 30 seconds | 10–300 seconds, in 5-second steps |
| Missed pings before marking VPN IP unreachable | 3 | 1–10 |
| Initial mode | Auto | Auto, Force On, Force Off |

Synchronization reads back the switch state after each command. Retries are separated by 5 and 15 seconds (as applicable), and each command is verified after one second.

### Optional VPN IP check

Enter a fixed IPv4 or IPv6 address in the options to use its ICMP reachability as the Auto-mode signal: a successful ping turns call forwarding on; the configured number of consecutive missed replies turns it off. Until the first confirmed result, and whenever the result is uncertain, the switch is left unchanged. Force On and Force Off remain in control regardless of ping results.

Home Assistant must be able to route to the address, and ICMP traffic must be permitted. The integration exposes the result as a device tracker. If the host cannot create the socket required for ping, the integration reports a ping error; check the Home Assistant host's permissions and network configuration.

## Entities

Smart Forward creates a device with these entities (entity IDs may vary if Home Assistant has an entity-ID conflict):

| Entity | Purpose |
| --- | --- |
| Mode select | Auto, Force On, or Force Off |
| Automatic switch | Enable or pause automatic control |
| Sync button | Request an immediate decision and reconciliation |
| Presence binary sensor | Confirmed presence, absence, or unknown |
| Synchronized binary sensor | Whether the target matches the desired state |
| Presence state sensor | `present`, `away`, or `uncertain` |
| Decision sensor | `on`, `off`, or `keep` |
| Last reason sensor | Machine-readable explanation for the latest decision |
| Last success sensor | Time of the last successful synchronization |
| Last error sensor | Most recent synchronization error |
| Retry count sensor | Attempt count for the latest synchronization |
| VPN IP tracker and ping-error sensor | Added only when a VPN IP is configured |

The VPN IP tracker is available only after a ping result is known. Diagnostic downloads redact the configured VPN IP; entity IDs and other diagnostic state may still reveal details of your Home Assistant setup.

## Lovelace dashboard

A Lovelace card using built-in Home Assistant cards is available at [`examples/lovelace-dashboard.yaml`](examples/lovelace-dashboard.yaml). In a dashboard, choose **Edit dashboard → Add card → Manual**, then paste the file contents. No custom Lovelace cards are required.

The example's IDs match the German translation when the Smart Forward device is assigned to the **Wohnung** area (for example, `sensor.wohnung_smartforward_prasenzstatus`). Home Assistant also includes the device area and server-language translation in generated entity IDs, so check **Settings → Devices & services → Entities** and adjust the example if your IDs differ. The target call-forwarding switch is optional; uncomment its row and replace the example ID with the switch selected during Smart Forward setup. If you configured a VPN IP, the file includes an optional VPN status card to add to the stack's `cards` list.

## Troubleshooting

- **The switch does not change:** Check the selected tracker and target entities, their availability, and the Smart Forward decision and last-error sensors. In Auto mode, `keep` means the input is not yet confirmed or automatic control is paused.
- **VPN IP stays unknown:** Confirm that the Home Assistant host can route to the IP and send ICMP packets. Verify that ICMP is not blocked by the destination or network.
- **A command is not reflected:** Confirm that the selected target is a working switch. Smart Forward verifies the reported state and displays synchronization errors; it does not create or repair the underlying call-forwarding entity.
- **Changes do not appear after an update:** Restart Home Assistant after installing or upgrading the integration.

## Privacy

Smart Forward operates on Home Assistant entities and does not require FRITZ!Box credentials, a cloud account, or an external service. If configured, the VPN IP is pinged from the Home Assistant host. Diagnostic downloads redact that configured IP, but can include entity IDs and runtime state; review a diagnostic file before sharing it.

## Support and contributions

- Report bugs or request features in the [issue tracker](https://github.com/mythico007/HA-Smart-Forward/issues).
- See [CONTRIBUTING.md](CONTRIBUTING.md) for development and release guidance.
- Smart Forward is distributed under the [Apache License 2.0](LICENSE).

## Marketplace catalog

The public Marketplace catalog is maintained in [`hacs/default`](https://github.com/hacs/default). Until its maintainers accept Smart Forward into that catalog, add the repository using the button above. Once accepted, it will appear in Marketplace search for everyone.

## Versioning

The integration version is maintained in `custom_components/smartforward/manifest.json`. Releases use [Semantic Versioning](https://semver.org/): the manifest version must match the published GitHub Release tag without its `v` prefix (for example, manifest version `1.2.3` and release tag `v1.2.3`). Validation workflows must pass before publishing each release. See [CHANGELOG.md](CHANGELOG.md) for release history.
