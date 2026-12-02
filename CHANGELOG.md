# Changelog

Notable changes to SmartForward are documented here. Versions follow
[Semantic Versioning](https://semver.org/).

## [1.0.0] - Initial release

- Add UI-based setup for a presence tracker and call-forwarding switch.
- Add debounced presence control, Auto / Force On / Force Off modes, and a startup grace period.
- Add optional VPN IP reachability checks over ICMP.
- Verify switch state, retry failed synchronization, and periodically reconcile state.
- Add control, status, and diagnostic entities.
