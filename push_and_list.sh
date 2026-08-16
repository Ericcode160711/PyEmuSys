#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<EOF
Usage: $0 -r owner/repo -m "commit message" [-v public|private] [-b branch]
  -r owner/repo    GitHub repo (required), e.g. Ericcode160711/PyEmuSys
  -m message       Commit message (required)
  -v visibility    public or private (default: public) — used only if repo needs to be created
  -b branch        branch to push (default: main)
EOF
  exit 1
}

REPO=""
MESSAGE=""
VIS="public"
BRANCH="main"

while getopts "r:m:v:b:h" opt; do
  case "${opt}" in
    r) REPO="${OPTARG}" ;;
    m) MESSAGE="${OPTARG}" ;;
    v) VIS="${OPTARG}" ;;
    b) BRANCH="${OPTARG}" ;;
    h|*) usage ;;
  esac
done

if [[ -z "${REPO}" ]]; then
  echo "ERROR: -r owner/repo is required"
  usage
fi

if [[ -z "${MESSAGE}" ]]; then
  echo "ERROR: -m \"commit message\" is required (the message must be provided by the user)"
  usage
fi

# Check dependencies
if ! command -v gh >/dev/null 2>&1; then
  echo "ERROR: gh (GitHub CLI) is required. Install and run 'gh auth login' first." >&2
  exit 2
fi
if ! command -v git >/dev/null 2>&1; then
  echo "ERROR: git is required." >&2
  exit 2
fi

# Ensure gh auth
if ! gh auth status >/dev/null 2>&1; then
  echo "gh not authenticated. Run: gh auth login" >&2
  exit 2
fi

PROJECT_ROOT="$(pwd)"
echo "Working in: ${PROJECT_ROOT}"

# Ensure .git repo
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "No git repo detected. Initializing new git repo..."
  git init
fi

# Ensure branch name
git symbolic-ref --quiet HEAD 2>/dev/null || git checkout -b "${BRANCH}" || git switch -c "${BRANCH}"

# Ensure .gitignore contains .sys_boot_file/ to avoid committing keys
if [[ ! -f .gitignore ]] || ! grep -q "^\.sys_boot_file/" .gitignore; then
  echo ".sys_boot_file/ not found in .gitignore — adding it to prevent committing keys."
  touch .gitignore
  if ! grep -q "^\.sys_boot_file/" .gitignore; then
    echo ".sys_boot_file/" >> .gitignore
  fi
  git add .gitignore || true
  git commit -m "Add .sys_boot_file/ to .gitignore (prevent committing runtime keys)" || true
fi

# Files to add (updated: include bg.py)
FILES_TO_ADD=(edit_config.py main.py command_line_prompt.py bg.py)

# Check if any secret/key files are already tracked
if git ls-files --error-unmatch .sys_boot_file/ >/dev/null 2>&1; then
  echo "WARNING: .sys_boot_file/ is already tracked in git. This may include secrets. Aborting push." >&2
  exit 3
fi

# Stage files that exist
staged_any=false
for f in "${FILES_TO_ADD[@]}"; do
  if [[ -f "${f}" ]]; then
    git add "${f}"
    staged_any=true
    echo "Staged ${f}"
  else
    echo "Skipping ${f} (not present)"
  fi
done

# If nothing staged, check for other changes
if [[ "${staged_any}" != "true" ]]; then
  echo "No target files to add. Checking for any changes to commit..."
  if git diff --quiet && git diff --cached --quiet; then
    echo "No changes to commit."
  else
    echo "There are other changes in repo; stage/commit manually or re-run with desired files."
  fi
else
  # Commit if there is something to commit
  if git diff --cached --quiet; then
    echo "Nothing staged to commit."
  else
    git commit -m "${MESSAGE}"
    echo "Committed: ${MESSAGE}"
  fi
fi

# Check if remote exists
REMOTE_URL=""
if git remote get-url origin >/dev/null 2>&1; then
  REMOTE_URL="$(git remote get-url origin)"
  echo "Existing origin remote: ${REMOTE_URL}"
else
  echo "No origin remote configured."
fi

# Ensure GitHub repo exists; if not, create it
if ! gh repo view "${REPO}" >/dev/null 2>&1; then
  echo "Remote repo ${REPO} not found on GitHub — creating (${VIS})..."
  if [[ "${VIS}" == "private" ]]; then
    gh repo create "${REPO}" --private --source=. --remote=origin --push || { echo "gh repo create failed" >&2; exit 4; }
  else
    gh repo create "${REPO}" --public --source=. --remote=origin --push || { echo "gh repo create failed" >&2; exit 4; }
  fi
  echo "Repository created and pushed."
else
  echo "Remote repo ${REPO} exists."
  # If origin not set, set it
  if [[ -z "${REMOTE_URL}" ]]; then
    REMOTE_URL="https://github.com/${REPO}.git"
    git remote add origin "${REMOTE_URL}"
    echo "Added origin: ${REMOTE_URL}"
  fi
  # Push
  echo "Pushing branch ${BRANCH} to origin..."
  git push -u origin "${BRANCH}"
fi

# List remote repository root contents using GitHub API (gh)
echo "Remote repository contents (root):"
gh api repos/"${REPO}"/contents --jq '.[] | {name: .name, type: .type}' || echo "(failed to list via API)"

echo "Done."
