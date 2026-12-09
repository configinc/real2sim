Current release: [0.1.1 cabinet-contact revision](cabinet-release-0.1.1.md). The following records the original 0.1.0 migration.

# Validation — 0.1.0 internal preview

Checked on devbox Linux / Python 3.12 / MuJoCo 3.12.0, 2026-12-09.

- Contract tests: 13 passed, including registry integrity, path traversal, action validity and strict success scoring.
- Demonstration provenance: all 81 recorded S3 source manifests passed read-only object checks.
- Dynamics regeneration: refitted all 80 trajectories (98,426 samples); maximum absolute coefficient difference from the historical model was 4.5e-11, including cross-fit models.
- Migration parity: the same 0.4-second hold-action replay in the frozen research implementation and packaged runtime produced identical qpos trajectory hashes.
- Isolation and repeatability: two independent resets/replays agreed exactly while an audit hook rejected access to the original research data, controller and simulation directories.
- Archive relocation: installed the SHA-256-verified source bundle into a separate registry and rebuilt the native controller there. The isolation check passed again.
- Distribution: built a wheel, installed it into an isolated package target without editable source imports, and ran a state-only smoke against the relocated bundle.
- RGB: EGL rendered the front camera (960×600) and two wrist cameras (1280×720 each); the three-view composite was visually inspected.

The short replay trajectory SHA-256 was `b7b74863a4b35571848b56f55843874eb20530cf266f4606cc0892b620dc2a0f`.

The source archive SHA-256 is `46c9f7b2233264442f85d0f18843184a5fd06e3f7c77ada729eadda54e047edf`.

Evidence is saved under local `build/` (ignored by Git): `research-parity.json`, `refit-verification.json`, `installed-portability.json`, `rgb-verification.json`, `rgb-preview.png`, and `wheel-smoke.json`. Source existence evidence is tracked at `environments/lge-demo-padlock/source-verification.json`.

## Scope

These checks establish packaging, short-run parity and fitting reproducibility. They are not a new 80-episode physics qualification or a trained-policy evaluation. The Dockerfile is a supplied recipe; its image has not been built or executed in this validation. Container registry publication has not been made. Camera/geometry calibration episode subsets still need an audit. See the manifest and README for physical-model assumptions and dynamics/evaluation split overlap.
