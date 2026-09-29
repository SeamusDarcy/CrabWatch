#!/usr/bin/env bash
# Remove only the Tracker's hooks from ~/.claude/settings.json and its app-menu launcher.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
venv/bin/python -m agent_tracker.install --uninstall
echo "Agent Tracker uninstalled."
