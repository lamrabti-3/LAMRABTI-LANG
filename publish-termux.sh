#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="lamrabti-3/LAMRABTI-LANG"
BRANCH="main"

cd "$ROOT"

for cmd in git gh; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing command: $cmd" >&2
    echo "Install with: pkg install git gh -y" >&2
    exit 1
  fi
done

if ! gh auth status >/dev/null 2>&1; then
  echo "GitHub CLI is not authenticated. Run: gh auth login" >&2
  exit 1
fi

if [[ ! -f VERSION ]] || [[ "$(tr -d '\r\n' < VERSION)" == "" ]]; then
  echo "VERSION file is missing or empty." >&2
  exit 1
fi

VERSION_VALUE="$(tr -d '\r\n' < VERSION)"
GH_LOGIN="$(gh api user --jq .login)"
GH_ID="$(gh api user --jq .id)"
if ! git config user.name >/dev/null; then
  git config user.name "$GH_LOGIN"
fi
if ! git config user.email >/dev/null; then
  git config user.email "${GH_ID}+${GH_LOGIN}@users.noreply.github.com"
fi
if [[ ! -d .git ]]; then
  git init -b "$BRANCH"
fi

CURRENT_BRANCH="$(git branch --show-current)"
if [[ "$CURRENT_BRANCH" != "$BRANCH" ]]; then
  echo "Current branch is '$CURRENT_BRANCH', expected '$BRANCH'." >&2
  echo "Switch manually with: git switch -c main" >&2
  exit 1
fi

git add -A
if ! git diff --cached --quiet; then
  git commit -m "Prepare LAMRABTI-LANG v$VERSION_VALUE"
fi

if git remote get-url origin >/dev/null 2>&1; then
  ORIGIN="$(git remote get-url origin)"
  case "$ORIGIN" in
    *github.com:lamrabti-3/LAMRABTI-LANG.git|*github.com/lamrabti-3/LAMRABTI-LANG.git) ;;
    *)
      echo "The origin remote points to another repository: $ORIGIN" >&2
      echo "Not changing it automatically." >&2
      exit 1
      ;;
  esac
else
  if gh repo view "$REPO" >/dev/null 2>&1; then
    git remote add origin "https://github.com/$REPO.git"
  else
    gh repo create "$REPO" --public --source="$ROOT" --remote=origin --description "LAMRABTI-LANG — Arabic-first engineering and scientific programming language LAM-E."
  fi
fi

if git ls-remote --heads origin "$BRANCH" | grep -q .; then
  echo "Remote main branch already contains commits. Refusing to overwrite it." >&2
  echo "Review the remote first, then merge or push manually." >&2
  exit 2
fi

git push -u origin "$BRANCH"
echo "Published LAMRABTI-LANG v$VERSION_VALUE to https://github.com/$REPO"
