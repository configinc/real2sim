# Real2Sim

Versioned robot simulation benchmarks built from real demonstrations. Each environment publishes its own robot controller, fitted response, scene, initial conditions and evaluation protocol.

[한국어](README.ko.md) · [Environment contract](docs/environment-contract.md) · [Add an environment](docs/adding-environments.md)

## Environments

| Environment | Latest release | Guides |
| --- | --- | --- |
| [LGE Demo Padlock](environments/lge-demo-padlock/) | 0.1.1 (internal preview) | [Install and run](environments/lge-demo-padlock/README.md#install-the-published-internal-preview) · [Dataset and evaluation workflow](environments/lge-demo-padlock/docs/padlock-workflow.ko.md) |

## Repository layout

```text
src/config_sim_bench/              Registry, Python API and simbench CLI
src/config_sim_bench/environments/ Environment-specific runtime adapters
environments/<env-id>/             Setup, workflow, build tools and validation
  versions/<version>/              Release manifest and bundle checksum
docs/                              Shared contracts and contribution guides
tools/                             Shared packaging and validation utilities
```

## Use an environment

Install the environment bundle and its native dependencies using the environment's guide. The registry verifies the bundle before loading the runtime named in its manifest. Use `simbench list` to see installed environments. The default is that environment's latest installed stable version, or latest installed prerelease when only prereleases are installed. Pass `--version` or `version=` explicitly for comparable runs. Each environment defines its own action format, initial states and scoring rules.

Environment versions are independent of each other and of the Python package version. Tag a GitHub release with `<env-id>-v<version>` and publish its bundle under a versioned storage path. Assets and original demonstrations stay in their documented storage locations.
