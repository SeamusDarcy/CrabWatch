#!/usr/bin/env bash
# Set up the venv, then add the Tracker's hooks to ~/.claude/settings.json and an app-menu launcher.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[ -x venv/bin/python ] || python3 -m venv venv
venv/bin/pip install -q -e .
"$PWD/venv/bin/python" -m agent_tracker.install
echo "Agent Tracker installed. Start it from the app menu."
