# Changelog

Notable changes to Smart Forward are documented here. Versions follow
[Semantic Versioning](https://semver.org/).

## [1.0.7] - 2026-12-09

- Add separate private Android Wi-Fi webhook presence events.
- Add an Android Wi-Fi device tracker and webhook URL sensor.
- Support iPhone and Android together; the latest webhook event controls presence.

## [1.0.6] - 2026-12-09

- Add private iPhone Wi-Fi webhook presence events for `home`, `away`, and `unknown`.
- Add an iPhone Wi-Fi device tracker entity and webhook URL sensor.
- Set faster default arrival and absence confirmation delays.

## [1.0.5] - 2026-12-06

- Update the HACS repository display name to `Smart Forward`.

## [1.0.4] - 2026-12-06

- Rename the GitHub and HACS repository to `HA-Smart-Forward`.
- Update the Home Assistant display name to `Smart Forward`.
- Keep the published integration domain `smartforward` unchanged.

## [1.0.3] - 2026-12-02

- Allow selecting a Home Assistant `person` entity as the presence source,
  including for existing entries through **Configure**.

## [1.0.2] - 2026-12-02

- Add a manual Lovelace dashboard card example.
- Align the dashboard entity IDs with the German translation and the `Wohnung` area.

## [1.0.1] - 2026-12-02

- Add Marketplace category metadata and CI validation for HACS and Home Assistant.
- Align the manifest version with the release tag and update Marketplace installation guidance.
- Remove the obsolete `strings.json`; custom integrations use `translations/`.
- Use recognized brand-image naming and allow Home Assistant to manage the `icmplib` version.

## [1.0.0] - Initial release

- Add UI-based setup for a presence tracker and call-forwarding switch.
- Add debounced presence control, Auto / Force On / Force Off modes, and a startup grace period.
- Add optional VPN IP reachability checks over ICMP.
- Verify switch state, retry failed synchronization, and periodically reconcile state.
- Add control, status, and diagnostic entities.
