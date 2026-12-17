#!/usr/bin/env bash
# First-time setup on a machine: checks the tools the kit needs, installs both plugins at user
# scope and creates the personal config from its example. Idempotent: never overwrites a config.
#
# Usage: scripts/setup.sh            from a clone of this repo
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
config_dir=$HOME/.config/claude-kit
config=$config_dir/orchestrate.md

missing=()
for tool in claude git gh uv; do
  command -v "$tool" >/dev/null || missing+=("$tool")
done
if [[ ${#missing[@]} -gt 0 ]]; then
  echo "setup: missing on the PATH: ${missing[*]}. Install them, then rerun." >&2
  exit 1
fi

if claude plugin marketplace list | grep -q '❯ claude-kit$'; then
  echo "setup: marketplace claude-kit already registered."
else
  claude plugin marketplace add "$root"
fi
installed=$(claude plugin list)
for plugin in kit-orchestrate kit-dev; do
  if grep -q "❯ $plugin@claude-kit$" <<<"$installed"; then
    echo "setup: $plugin already installed."
  else
    claude plugin install "$plugin@claude-kit" --scope user
  fi
done

mkdir -p "$config_dir"
if [[ -e $config ]]; then
  echo "setup: $config exists, left as is."
else
  cp "$root/plugins/kit-orchestrate/config.example.md" "$config"
  echo "setup: created $config from the example."
fi

cat <<MSG

Next, by hand (see "Your personal config" in the README):
  1. Edit $config: projects_root, tracker, language.
  2. Put your git conventions in ~/.claude/CLAUDE.md (base branch, branch and commit format,
     worktree location, PR footer).
  3. Keep both in your own dotfiles repo and symlink them, so every machine gets the same setup.
MSG
