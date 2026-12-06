# Contributing

Issues and pull requests are welcome. Before opening an issue, check whether it
already exists in the [issue tracker](https://github.com/mythico007/HA-Smart-Forward/issues).
When reporting a problem, include the Home Assistant version, Smart Forward
version, relevant entity states, and a redacted diagnostic download. Review
diagnostic data before sharing it: entity IDs and runtime state can identify
details of your setup.

## Development

1. Fork the repository and create a focused branch.
2. Keep changes scoped to the issue and follow the existing Home Assistant
   integration patterns.
3. Check Python syntax and validate any changed JSON files before submitting.
4. Describe the behavior change and the checks you ran in the pull request.

Do not include credentials, private IP information, or unredacted diagnostics in
issues or pull requests.

## Releases and versioning

Smart Forward follows Semantic Versioning (`MAJOR.MINOR.PATCH`). The version in
`custom_components/smartforward/manifest.json` is the release source of truth;
document user-visible changes in `CHANGELOG.md` in the same change.

For a release, update the manifest version and changelog, then wait for both the
HACS validation and hassfest GitHub Actions to pass. Create and publish a GitHub
Release whose tag matches the version with a `v` prefix (for example, manifest
`1.2.3` and release tag `v1.2.3`). The Marketplace uses published GitHub
Releases; a tag without a published release is not sufficient.

To request inclusion in the public Marketplace catalog, follow the current
[catalog submission guide](https://contributors.home-assistant.io/marketplace/guides/catalog/).
Catalog inclusion requires passing validation workflows and a published release.
