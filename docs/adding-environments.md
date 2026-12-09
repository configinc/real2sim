# Add another demonstration-derived environment

1. Choose a stable task ID and first release version. Add a lightweight manifest under `environments/<id>/`.
2. Resolve every construction demonstration to a real S3 record URI, retain source manifest hashes or immutable object version IDs, and record its role: robot response fitting, camera calibration, object geometry, initialization, replay qualification or policy evaluation. Record any unresolved lineage explicitly; it blocks a stable release claim.
3. Declare the actual robot unit/controller dependency. Fit command-to-observed response from trajectories, separate fitting and validation by source episode, retain all-data and cross-fit parameters, and report held-out tracking error. Distinguish fitted response from assumed contact/inertial parameters.
4. Implement an installed runtime adapter. Put per-instance state in the adapter or an isolated worker, not process-global mutable configuration shared by environments. The padlock adapter can be replaced without changing the registry.
5. Export a self-contained bundle with portable paths and source-buildable native dependencies. Include third-party license notices. Pin environment/runtime versions and hash every input asset.
6. Pin initial conditions, action/observation timing, success definitions and evaluation IDs. Label any overlap between construction, dynamics fitting, policy training and policy testing. Policy holdout does not imply dynamics holdout.
7. Test no original-workstation access, repeated-reset determinism, instance isolation, malformed-action rejection, corrupted assets, relocation/install, CPU physics and RGB observations. Compare against the pre-packaging simulator, then qualify full replay and negative controls before a stable release.
8. Pack and checksum the bundle. Upload to an immutable private release prefix through the verified data path, then record its S3 URI, bytes and SHA-256 in the release catalog. Keep source demonstrations private and out of Git. Register/install may use a local archive; there are no implicit network downloads.

Registry supports multiple IDs and multiple versions side-by-side. An environment's fitting artifacts may depend on a different robot/controller and do not inherit Vega dependencies from the padlock manifest.
