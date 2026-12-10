# LGE Demo Padlock

Internal, versioned robot benchmarks built from real demonstrations. The first environment is **`lge-demo-padlock@0.1.1`**: the retained23 MuJoCo twin of Vega `vega-1p-7` unlocking the LGE demo padlock.

[한국어](README.ko.md) · [Dataset and evaluation workflow](docs/padlock-workflow.ko.md) · [Environment contract](../../docs/environment-contract.md)

Each environment owns its robot/controller dependency, trajectory-identified dynamics, demonstration S3 provenance, assets, calibrated initial states, success rule and evaluation protocol. A new robot is a new environment dependency; it does not inherit the padlock's controller by accident. The package provides a versioned registry and a `reset/step/close` interface with Gymnasium-style return values. It is not yet a registered Gymnasium `Env` or a robosuite plugin.

## Install and run

Linux, Python 3.12, a C++20 compiler, and OpenGL/EGL (RGB only). State-only smoke does not require a GPU. Native controller sources, Eigen and Ruckig are in the environment source bundle; compilation makes no network requests. A source bundle omits machine-specific `.so` files and requires one build per Python ABI.

```bash
pip install -e '.[dev]'
# Local exported bundle; a colleague can instead use the verified archive below.
python environments/lge-demo-padlock/tools/build_native.py build/lge-demo-padlock-0.1.1
simbench register build/lge-demo-padlock-0.1.1
simbench list
simbench inspect lge-demo-padlock
simbench smoke lge-demo-padlock --output results/smoke.json
MUJOCO_GL=egl simbench smoke lge-demo-padlock --images
```

Portable distribution (archive and SHA-256 are produced by `tools/pack_bundle.py`):

```bash
simbench install lge-demo-padlock-0.1.1.tar.gz --sha256 <trusted-release-sha256>
# install prints BUNDLE; compile for this machine before making the environment:
python BUNDLE/bootstrap/build_native.py BUNDLE
```

Set `SIMBENCH_HOME` to relocate the registry/cache. Installation verifies the archive, every locked asset and the dynamics artifact. Runtime does not need demonstration S3 access, Praxis checkout, model-server containers, or the original research directory. Original data access is required only for auditing/refitting, and is subject to your AWS IAM access. Store release bundles privately.

```python
import config_sim_bench as bench
from config_sim_bench.cli import hold_action

# Multiprocessing spawn: put application entry points behind this guard.
if __name__ == "__main__":
    with bench.make("lge-demo-padlock", version="0.1.1", images=False) as env:
        obs, info = env.reset(seed=0, options={"episode_id": "02801f02"})
        obs, reward, terminated, truncated, info = env.step(hold_action(obs))
```

Actions are 16 absolute base-frame values: left XYZ, XYZW quaternion, gripper opening, then the right hand in the same order. Opening is 0 closed / 1 open. `step` advances to the next 10 Hz policy boundary, with fixed simulated computation/delivery latency. Invalid shapes, non-finite values, non-unit quaternions and out-of-range openings are rejected. RGB observations preserve calibrated full-resolution cameras, JPEG encoding and the original observation lag. State samples and images retain their timestamps. The terminal observation is the last policy observation; terminal physics metrics are in `info["result"]`.

## Evaluate a policy

Padlock action publication: a 10 Hz policy boundary submits an absolute pose for boundary+200 ms. Simulated compute latency is 95 ms; delivery threshold is 85 ms. This is a fixed single-pose protocol. Chunked action publication/RTC is a separate protocol, not interchangeable by name. A time limit truncates; success or dropped-key termination ends the task. Terminal observations are the last policy-visible observations; final diagnostic physics metrics live in info.

Raw cylinder unlock is insufficient: padlock success also checks seating with both hands closed, finite state, hasp linkage, controller pose acceptance and pre-seat penetration. Diagnostics/oracles are labeled and excluded from benchmark scores.

Supply an importable `module:function` taking the observation dictionary and returning a 16D action. The same pinned 20 initial conditions are used by default. The synchronous API submits one pose step at a time; model-specific chunk publication/RTC adapters must be explicitly versioned and should not be compared silently with this protocol.

```bash
MUJOCO_GL=egl simbench evaluate lge-demo-padlock --version 0.1.1 --policy my_policy:act --images --output results/model-a.json
```

Results include environment/version, manifest and dynamics hashes, policy entry point, seed, per-episode results, insertion and unlock outcomes. Smoke is clearly labeled and is **not a policy success-rate evaluation**. Success requires valid insertion with both hands closed, actual cylinder unlocking, staying on the hasp, finite physics, no controller pose rejection and less than 0.5 mm pre-insertion penetration.

## Provenance and limits

`environments/lge-demo-padlock/manifest.json` records the 80 real source trajectories plus the real inference record used for the common home pose. It includes exact source S3 URIs, full record IDs, source manifest hashes, original dataset splits, dynamics folds and construction/evaluation roles. Some materialized records are raw and others are task exports; both original and exported paths are recorded where relevant. `source-verification.json` contains read-only S3 object existence/ETag checks for all 81 sources.

The identified component is **robot command-to-motion response**, not complete rigid-body system identification: native Controller 2-5 at 1 kHz, device reference at 500 Hz, fitted per-joint FIR, and MuJoCo drive/contact dynamics. The benchmark uses `h_all`. The five cross-fit models are preserved for replay validation. The 20 policy test starts are excluded from the generated policy training data, but **are included in dynamics fitting**; this is not an unseen-dynamics generalization split.

This is an internal preview. It preserves the adopted 23 mm functional lock model, 5° axial retention, 1 mm withdrawal hysteresis and temporary pickup weld. Unchanged-command replay is 51/80 for 0.1.1 versus 54/80 for 0.1.0. The cabinet is 6 mm farther back; initial lock/hasp poses remain fixed. Reduced cabinet contact was explicitly prioritized over replay non-regression. Neither this release nor the 71/71 alignment oracle proves a physically exact twin. Complete camera/geometry fitting episode subsets still need a lineage audit; the manifest states this gap. The cabinet revision was evaluated on all 80 unchanged-command replays; see the paired results below.

## Install the published internal preview

Linux, Python 3.12 and a C++20 compiler are required. Authenticate AWS with your own company profile; the archive is private. The commands below use the default cache location (unset `SIMBENCH_HOME`). Archive identity is also recorded in `environments/lge-demo-padlock/release.json`.

```bash
git clone https://github.com/configinc/real2sim.git
cd real2sim
python -m venv .venv
source .venv/bin/activate
pip install '.[dev]'
mkdir -p dist
aws s3 cp s3://configinc-praxis/action-model/doyeol/real2sim/environments/lge-demo-padlock/0.1.1/lge-demo-padlock-0.1.1.tar.gz dist/
simbench install dist/lge-demo-padlock-0.1.1.tar.gz --sha256 38c2ac964874d063d14390a46fff5db4854eb80660b2a768bdb3de9d877df35e
python ~/.cache/config-sim-bench/bundles/lge-demo-padlock/0.1.1/bootstrap/build_native.py ~/.cache/config-sim-bench/bundles/lge-demo-padlock/0.1.1
simbench smoke lge-demo-padlock --version 0.1.1
```

## Development and release

```bash
pytest -q
python environments/lge-demo-padlock/tools/export_padlock.py --research-root /path/to/research-twin --output build/lge-demo-padlock-0.1.0
python environments/lge-demo-padlock/tools/revise_cabinet.py build/lge-demo-padlock-0.1.0 build/lge-demo-padlock-0.1.1 --version 0.1.1 --offset-mm 6
python environments/lge-demo-padlock/tools/build_native.py build/lge-demo-padlock-0.1.1
python tools/pack_bundle.py build/lge-demo-padlock-0.1.1 dist/lge-demo-padlock-0.1.1.tar.gz
# Dockerfile is supplied for a self-contained CPU/OSMesa runtime; build it with the exported bundle present.
docker build -f environments/lge-demo-padlock/Dockerfile -t config-sim-bench:lge-demo-padlock-0.1.1 .
```

Do not edit a published environment's assets, dynamics, scoring or timing under the same version. Create a new version and re-run regression evaluation. `environments/lge-demo-padlock/tools/export_padlock.py` is a migration utility, not a runtime dependency. Large meshes/controller sources live in release bundles, while lightweight manifests, runtime, tests and docs live in Git. No cloud credentials go into the image or archive.

Design references: [LIBERO's task registry and initial states](https://github.com/Lifelong-Robot-Learning/LIBERO/blob/master/libero/libero/benchmark/__init__.py), [DexMimicGen's environment repository](https://github.com/NVlabs/dexmimicgen). No dependency on either benchmark is introduced.

### Refit the trajectory response

Use full materialized recordings (not the compact reset snapshots shipped in a bundle):

```bash
python environments/lge-demo-padlock/tools/fit_response.py --manifest environments/lge-demo-padlock/manifest.json --records /path/to/records --output build/candidate-response.json
```

This verifies source manifest hashes and produces a candidate FIR model with the recorded five-fold split. It does not overwrite an installed environment. A changed response requires a new environment version and validation. See [release validation](docs/validation.md) for completed checks and their limits.

Cabinet-clearance revision study: [80-episode paired regression results](validation/cabinet-clearance-2026-12-09/README.md). All three candidates regressed. The user subsequently selected the 6 mm candidate as 0.1.1 to reduce excessive cabinet contact. Explicit version 0.1.0 remains available.
