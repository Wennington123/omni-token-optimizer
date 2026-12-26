#!/usr/bin/env bash
# omni-token-optimizer v3 — installer
#
#   curl -fsSL https://raw.githubusercontent.com/Wennington123/omni-token-optimizer/main/install.sh | bash
#   curl -fsSL .../install.sh | bash -s -- --ref v3.0.0
#
# Options:
#   --ref REF      git tag / branch / commit to install (default: main; env OTO_REF)
#   --dir DIR      agent skills root (default: auto-detect)
#   --uninstall    remove the installed skill, plugin and config entries
#   --rollback     restore the most recent backup made by this installer
#   --version      print the installer version
#   -h, --help     show this help
#
# Env:
#   OTO_SOURCE_DIR local checkout to install from (skips download; for tests/dev)
#   OTO_REF        same as --ref
#
# Skills root auto-detection: ~/.commandcode/skills, ~/.claude/skills,
# ~/.config/opencode/skills; if none exists, falls back to ~/.claude/skills.
set -euo pipefail

VERSION="3.0.0"
REPO_URL="https://github.com/Wennington123/omni-token-optimizer"
SKILL_NAME="omni-token-optimizer"
HOOK_FILES="observation_trimmer.py context_monitor.py"
TARGET_DIR=""
REF="${OTO_REF:-main}"
UNINSTALL=0
ROLLBACK=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir) TARGET_DIR="${2:?--dir needs a value}"; shift 2 ;;
    --ref) REF="${2:?--ref needs a value}"; shift 2 ;;
    --uninstall) UNINSTALL=1; shift ;;
    --rollback) ROLLBACK=1; shift ;;
    --version) echo "omni-token-optimizer installer $VERSION"; exit 0 ;;
    -h|--help) grep '^#' "$0" | grep -v '^#!' | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "omni-token-optimizer: unknown argument: $1" >&2; exit 1 ;;
  esac
done

detect_skills_root() {
  local d
  for d in "$HOME/.commandcode/skills" "$HOME/.claude/skills" "$HOME/.config/opencode/skills"; do
    [[ -d "$d" ]] && { echo "$d"; return; }
  done
  echo "$HOME/.claude/skills"
}

SKILLS_ROOT="${TARGET_DIR:-$(detect_skills_root)}"
SKILL_DIR="$SKILLS_ROOT/$SKILL_NAME"
CC_HOOKS="$HOME/.commandcode/hooks"
OPENCODE_DIR="$HOME/.config/opencode"
OPENCODE_SKILL_DIR="$OPENCODE_DIR/skills/$SKILL_NAME"
PLUGIN_DIR="$OPENCODE_DIR/plugins/$SKILL_NAME"
CONFIG_FILE="$OPENCODE_DIR/opencode.json"
BACKUP_ROOT="$HOME/.local/share/opencode/omni/backup"
TS="$(date +%Y%m%d-%H%M%S)"

patch_opencode_config() {
  # $1 = add | remove
  local action="$1"
  [[ -d "$OPENCODE_DIR" && -f "$CONFIG_FILE" ]] || return 0
  command -v python3 >/dev/null 2>&1 || { echo "==> python3 not found; wire the plugin manually (see README)."; return 0; }
  if ! python3 - "$CONFIG_FILE" "$action" "$PLUGIN_DIR" "$OPENCODE_SKILL_DIR/SKILL.md" <<'PY'
import json, shutil, sys, datetime
path, action, plugin, skill = sys.argv[1:5]
try:
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
except Exception as exc:
    print(f"==> {path} is not plain JSON ({exc}); leaving it untouched.")
    sys.exit(1)
if not isinstance(cfg, dict):
    sys.exit(1)
changed = False
plugins = cfg.get("plugins")
if not isinstance(plugins, list):
    plugins = []
entry = plugin.rstrip("/")
if action == "add":
    if entry not in [str(p).rstrip("/") for p in plugins]:
        plugins.append(plugin)
        changed = True
else:
    kept = [p for p in plugins if str(p).rstrip("/") != entry]
    if len(kept) != len(plugins):
        plugins = kept
        changed = True
if plugins:
    cfg["plugins"] = plugins
elif action == "remove" and "plugins" in cfg:
    cfg.pop("plugins", None)
if action == "remove":
    instructions = cfg.get("instructions")
    if isinstance(instructions, list):
        kept_i = [i for i in instructions if str(i) != skill]
        if len(kept_i) != len(instructions):
            cfg["instructions"] = kept_i
            changed = True
        if not kept_i:
            cfg.pop("instructions", None)
elif "plugins" in cfg:
    cfg.setdefault("plugins", plugins)
if changed:
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, f"{path}.bak-omni-{stamp}")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"==> Updated {path} (backup: {path}.bak-omni-{stamp})")
PY
  then
    echo "==> Could not edit $CONFIG_FILE automatically; add the plugin path manually (see README)."
  fi
}

backup_existing() {
  local saved=0
  mkdir -p "$BACKUP_ROOT/$TS"
  if [[ -e "$SKILL_DIR" ]]; then
    cp -a "$SKILL_DIR" "$BACKUP_ROOT/$TS/skill" && saved=1
  fi
  if [[ -e "$PLUGIN_DIR" ]]; then
    cp -a "$PLUGIN_DIR" "$BACKUP_ROOT/$TS/plugin" && saved=1
  fi
  if [[ -e "$OPENCODE_SKILL_DIR" && "$OPENCODE_SKILL_DIR" != "$SKILL_DIR" ]]; then
    cp -a "$OPENCODE_SKILL_DIR" "$BACKUP_ROOT/$TS/opencode-skill" && saved=1
  fi
  if [[ "$saved" -eq 1 ]]; then
    echo "$BACKUP_ROOT/$TS" > "$BACKUP_ROOT/latest"
    echo "==> Previous installation backed up to $BACKUP_ROOT/$TS"
  else
    rmdir "$BACKUP_ROOT/$TS" 2>/dev/null || true
  fi
}

if [[ "$ROLLBACK" -eq 1 ]]; then
  if [[ ! -f "$BACKUP_ROOT/latest" ]]; then
    echo "omni-token-optimizer: no backup found at $BACKUP_ROOT/latest" >&2
    exit 1
  fi
  B="$(cat "$BACKUP_ROOT/latest")"
  [[ -d "$B/skill" ]] && { rm -rf "$SKILL_DIR"; mkdir -p "$(dirname "$SKILL_DIR")"; cp -a "$B/skill" "$SKILL_DIR"; echo "Restored skill: $SKILL_DIR"; }
  [[ -d "$B/plugin" ]] && { rm -rf "$PLUGIN_DIR"; mkdir -p "$(dirname "$PLUGIN_DIR")"; cp -a "$B/plugin" "$PLUGIN_DIR"; echo "Restored plugin: $PLUGIN_DIR"; }
  [[ -d "$B/opencode-skill" ]] && { rm -rf "$OPENCODE_SKILL_DIR"; mkdir -p "$(dirname "$OPENCODE_SKILL_DIR")"; cp -a "$B/opencode-skill" "$OPENCODE_SKILL_DIR"; echo "Restored OpenCode skill: $OPENCODE_SKILL_DIR"; }
  echo "==> Rollback done. Restart or reload the agent session."
  exit 0
fi

if [[ "$UNINSTALL" -eq 1 ]]; then
  rm -rf "$SKILL_DIR"
  if [[ -d "$CC_HOOKS" ]]; then
    for f in $HOOK_FILES; do rm -f "$CC_HOOKS/$f"; done
  fi
  if [[ -d "$OPENCODE_DIR" ]]; then
    rm -rf "$PLUGIN_DIR" "$OPENCODE_SKILL_DIR"
    patch_opencode_config remove
  fi
  echo "Removed: $SKILL_DIR (and OpenCode plugin/skill + config entries, when present)"
  exit 0
fi

TMP=""
cleanup() { [[ -n "$TMP" && -d "$TMP" ]] && rm -rf "$TMP"; }
trap cleanup EXIT

if [[ -n "${OTO_SOURCE_DIR:-}" && -d "$OTO_SOURCE_DIR" ]]; then
  SRC="$OTO_SOURCE_DIR"
  echo "==> Installing from local checkout: $SRC"
else
  TMP="$(mktemp -d)"
  echo "==> Downloading $REPO_URL @ $REF"
  if command -v git >/dev/null 2>&1 && git clone --quiet --depth 1 --branch "$REF" "$REPO_URL.git" "$TMP/repo" 2>/dev/null; then
    :
  else
    if curl -fsSL "$REPO_URL/archive/refs/tags/$REF.tar.gz" -o "$TMP/ref.tar.gz" 2>/dev/null; then
      tar -xzf "$TMP/ref.tar.gz" -C "$TMP"
    elif curl -fsSL "$REPO_URL/archive/refs/heads/$REF.tar.gz" -o "$TMP/ref.tar.gz" 2>/dev/null; then
      tar -xzf "$TMP/ref.tar.gz" -C "$TMP"
    else
      echo "error: could not download ref '$REF'" >&2
      exit 1
    fi
    mv "$TMP/omni-token-optimizer-$REF" "$TMP/repo" 2>/dev/null || true
  fi
  SRC="$TMP/repo"
fi

[[ -f "$SRC/SKILL.md" ]] || { echo "error: SKILL.md not found in the download/checkout" >&2; exit 1; }

backup_existing

echo "==> Installing skill into $SKILL_DIR"
mkdir -p "$SKILL_DIR"
cp "$SRC/SKILL.md" "$SRC/AGENTS.md" "$SKILL_DIR/"
cp -r "$SRC/subskills" "$SRC/hooks" "$SKILL_DIR/"
[[ -d "$SRC/references" ]] && cp -r "$SRC/references" "$SKILL_DIR/"
chmod +x "$SKILL_DIR/hooks/"*.py

if [[ -d "$CC_HOOKS" ]]; then
  cp -f "$SKILL_DIR/hooks/"*.py "$CC_HOOKS/"
  chmod +x "$CC_HOOKS/"*.py
  echo "==> Hooks copied to $CC_HOOKS"
fi

if [[ -d "$OPENCODE_DIR" ]]; then
  if [[ "$SKILL_DIR" != "$OPENCODE_SKILL_DIR" ]]; then
    mkdir -p "$OPENCODE_SKILL_DIR"
    cp -r "$SKILL_DIR/." "$OPENCODE_SKILL_DIR/"
    echo "==> OpenCode skill installed at $OPENCODE_SKILL_DIR"
  fi
  mkdir -p "$OPENCODE_DIR/plugins"
  rm -rf "$PLUGIN_DIR"
  cp -r "$SRC/plugins/opencode" "$PLUGIN_DIR"
  echo "==> OpenCode plugin installed at $PLUGIN_DIR"
  patch_opencode_config add
fi

echo "==> Installed files:"
find "$SKILL_DIR" -type f | sed "s|^$SKILL_DIR/|    |" | sort

cat <<'WIRE'

==> OpenCode v2 (auto-discovered skill + plugin)
    The installer added the plugin path to ~/.config/opencode/opencode.json.
    Modes (default: safe):
      OMNI_MODE=safe   ingestion gate + safe read cap; never rewrites history  (default)
      OMNI_MODE=auto   safe + break-even-gated batched history cuts (experimental)
      OMNI_MODE=compat reproduces v2 behavior (hard read cap, shell-only trim)
    Debug (stderr only, no logs): OMNI_DEBUG=1
    Opt-in local stash (0600, TTL): OMNI_STASH=1
    No telemetry, no network calls, no stored stats. Details in the README.

==> Claude Code / Command Code
    The skill is auto-discovered from the skills root. Optional context monitor:
    add this to settings.json and tune OMNI_TOKEN_THRESHOLD (default 120000):

  "hooks": {
    "PreToolUse": [{
      "matcher": "shell",
      "hooks": [{
        "type": "command",
        "command": "OMNI_TOKEN_THRESHOLD=120000 python3 $HOME/.commandcode/hooks/context_monitor.py",
        "timeout": 5
      }]
    }]
  }
WIRE

echo "==> Done. Restart or reload the agent session to load the skill/plugin."
