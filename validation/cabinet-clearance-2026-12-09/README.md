# Cabinet-clearance regression study

The cabinet was translated backward (+world X), with its front texture, while preserving the initial lock and hasp poses. Controller, commands, episode placements, friction, seating gate (23 mm), axial coupling and scoring were unchanged. These candidates are research revisions, not released environment versions.

Acceptance was fixed before evaluation: all 80 original command replays, zero execution errors or diagnostic-only runs, and at least the baseline's 54 valid unlocks. The baseline was rerun and reproduced the historical score file byte-for-byte (54/80, identical per-episode scores). This is regression on the same calibration demonstrations, not held-out validation.

See `back2.json`, `back4.json`, and `back6.json` for complete paired outcomes and gains/losses. Every candidate uses the full denominator; failures are not removed. `*-manifest.json` pins replay inputs. `research-source-sha256.json` pins the frozen research evaluator; `source-verification.json` confirms the relevant files match historical provenance.

## Decision

| Cabinet setback | Valid unlocks | Decision |
|---|---:|---|
| Original | 54/80 (67.50%) | Keep environment 0.1.0 |
| 2 mm | 53/80 (66.25%) | Reject |
| 4 mm | 51/80 (63.75%) | Reject |
| 6 mm | 51/80 (63.75%) | Reject |

All 320 replays finished with zero execution errors. No candidate met the fixed non-regression condition. No new environment bundle was published, and the 0.1.0 release pointer/manifest/archive remain unchanged. Package contract tests: 13 passed.

## Why a longer cabinet loop does not by itself settle this

A longer mounting loop could connect a recessed cabinet to the original lock-support point. However, the tested candidates already preserve the support arc and initial lock position. For 02801f02, 2820c854 and 02dbc125, sampled lock positions before grasp (0, 8, 10 s) were exactly unchanged. Differences appeared during grasp: in the 6 mm candidate at 14 s, lock displacement relative to baseline was approximately 4.6 mm, 0.9 mm and 8.6 mm respectively. See `placement-diagnostics.json`.

The evidence is consistent with changed cabinet contact changing the subsequent grasp, rather than a simple initial-placement translation. Extending the rear mounting geometry while keeping the supporting tip fixed is a reasonable structural correction, but has not been simulated here and is not evidence of recovered replay success. Nor does this study establish that baseline contact is physically correct.

## Reproduction

`tools/revise_cabinet.py SOURCE OUTPUT --version 0.1.1-rc.1 --offset-mm 6` derives a hash-verified candidate from the immutable 0.1.0 source bundle; only its scene and manifest change. Use another new output/version for another offset. The packaged 6 mm geometry was compared against the research replay scene; body/geom positions, sizes, joints, qpos0 and friction matched. Its native build and state-only smoke passed. This does **not** qualify it for release.

On the original research host, use the pinned `replay_variant_batch.py` with the manifest's scene/list/key-cam/hang-file/servo, `--arm-stiff 4 --engage-depth-mm 23 --axial-slide`, and the pinned KINCAL_FILE/CAMCAL_DIR. Run `replay_insertion_summary.py RUNS --out SCORE.json`, then `tools/compare_replay_scores.py BASELINE_SCORE CANDIDATE_SCORE OUTPUT.json`. Raw state logs remain under `/home/doyeol/rsr/gap/cabinet_revision/`; large logs are not committed.
