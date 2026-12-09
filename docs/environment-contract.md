# Environment contract v1

A bundle has `manifest.json`, `files.sha256.json`, robot/controller assets, scene assets and calibrated initial conditions. Paths in the manifest are relative; source data uses explicit S3 URIs. No workstation absolute paths may be required at runtime. File and archive hashes protect reproducibility; they are not a substitute for a trusted release channel.

Required manifest fields:

| Field | Contract |
|---|---|
| id / version | Stable task identifier and immutable semantic version |
| runtime | Installed `module:class` implementing reset/step/close |
| robot | Robot family, physical unit, gripper, controller revision/profile/rates |
| dynamics | Method, relative artifact path + SHA-256, inputs/targets, explicit fitting episode IDs and validation scheme |
| demonstrations | Unique IDs, full record IDs, private S3 URIs, purpose/role, source hashes and splits |
| task | Instruction, object/mechanism assumptions and success rule |
| protocol | Action units/order/frame, timing, initial conditions, evaluation split and fit/eval overlap |
| limitations | Known gaps, assumptions and unsupported generalization claims |

The Python runtime accepts `(bundle_path, manifest, **options)` and supplies `reset(seed=..., options=...) -> (observation, info)`, `step(action) -> (observation, reward, terminated, truncated, info)` and idempotent `close()`. Instances must be independent, deterministic for identical input and initial state within a pinned runtime, and must not access construction recordings at inference time. Support observation timestamps and reject malformed actions before advancing physics.

Environment identity includes assets, dynamics, calibration, source dependencies, control timing, initial conditions and scoring. Changes to any require a new release version. Do not silently use identity or generic dynamics when a fitted artifact is absent.

Padlock action publication: a 10 Hz policy boundary submits an absolute pose for boundary+200 ms. Simulated compute latency is 95 ms; delivery threshold is 85 ms. This is a fixed single-pose protocol. Chunked action publication/RTC is a separate protocol, not interchangeable by name. A time limit truncates; success or dropped-key termination ends the task. Terminal observations are the last policy-visible observations; final diagnostic physics metrics live in info.

Raw cylinder unlock is insufficient: padlock success also checks seating with both hands closed, finite state, hasp linkage, controller pose acceptance and pre-seat penetration. Diagnostics/oracles are labeled and excluded from benchmark scores.
