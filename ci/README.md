# Adapter CI

Each `ci/adapters/<name>.sh` script installs a pinned adapter and runs its contract and adapter tests on Linux. The workflow discovers these scripts into a matrix; add a script to test a new adapter without editing the workflow. Scripts run with Bash, `RUNNER_TEMP`, Python 3.12, and the standard GitHub Ubuntu runner tools available. Use a fixed version and verify downloaded binaries before running them.

The matrix produces checks named `adapter (<name>)`, replacing the former individual job names. Branch protection and any external check consumers must be updated to use the new names when this change is adopted.
