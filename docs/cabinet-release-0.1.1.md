# Padlock 0.1.1: reduced cabinet contact

Cabinet body and front texture move +6 mm in world X. Lock and hasp initial placement, controller, friction and success rules are unchanged. Runtime defaults now select environment 0.1.1; request `version="0.1.0"` or `--version 0.1.0` to compare the original environment.

The user selected reduced excessive left-hand contact despite replay regression: **51/80**, versus **54/80** for 0.1.0. This does not mean all cabinet contact is eliminated or prove global physical fidelity. See [paired replay results and contact diagnostic](../validation/cabinet-clearance-2026-12-09/README.md).

Both releases have independent manifests and archive hashes under `environments/lge-demo-padlock/versions/`. The top-level release points to 0.1.1. The immutable source bundle contains the same native controller sources as 0.1.0 and requires local compilation. Existing datasets are not regenerated or relabeled by this change.

Validation: 80 candidate replays, 80 baseline replays, 13 package tests, native compilation and state-only smoke. Docker build and an 80-episode contact-force audit were not run.
