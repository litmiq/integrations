#!/bin/bash
# Runs the shared runner and the Buildkite hook on a sample, and checks the exit codes and files.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
cmp "$here/run.py" "$here/jenkins/resources/litmiq_run.py"
mkdir "$work/app"; printf 'import subprocess\nsubprocess.run(f"ls {x}", shell=True)\n' > "$work/app/server.py"; cd "$work"
LITMIQ_PATH=app LITMIQ_THRESHOLD=50 python3 "$here/run.py" >/dev/null
for f in litmiq-report.json litmiq-report.md litmiq-results.sarif; do test -s "litmiq-results/$f"; done
code=0; LITMIQ_PATH=app LITMIQ_THRESHOLD=100 python3 "$here/run.py" >/dev/null || code=$?; test "$code" -eq 1
hook="$here/litmiq-buildkite-plugin/hooks/command"
BUILDKITE_PLUGIN_CONFIGURATION='{"path":"app","threshold":50}' bash "$hook" >/dev/null
code=0; BUILDKITE_PLUGIN_CONFIGURATION='{"path":"app","threshold":100}' bash "$hook" >/dev/null || code=$?; test "$code" -eq 1
echo "ci: ok"
