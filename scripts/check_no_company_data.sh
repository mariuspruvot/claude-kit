#!/usr/bin/env bash
# Fail if company-specific data is in this repo. claude-kit holds generic skills and agents only;
# company facts belong in a private config under ~/.config/claude-kit/.
#
# The forbidden words live outside the repo, one extended regex per line (# comments allowed):
#   ${CLAUDE_KIT_PATTERNS:-~/.config/claude-kit/company-patterns.txt}
# Chat ids (Slack-style channel C... / user U...) are checked here, they name no company.
#
# Usage:
#   scripts/check_no_company_data.sh            scan every tracked and untracked (not ignored) file
#   scripts/check_no_company_data.sh --staged   scan the staged content (the pre-commit hook)
#   scripts/check_no_company_data.sh FILE...    scan these files
set -euo pipefail

patterns_file=${CLAUDE_KIT_PATTERNS:-$HOME/.config/claude-kit/company-patterns.txt}
if [[ ! -f $patterns_file ]]; then
  echo "check_no_company_data: no pattern file at $patterns_file." >&2
  echo "Create it with one regex per line (company names, ticket keys, tracker hosts)." >&2
  exit 2
fi

# Words, matched case-insensitively: the pattern file's non-empty, non-comment lines, joined with |.
WORDS=$(grep -vE '^[[:space:]]*(#|$)' "$patterns_file" | paste -sd '|' -)
if [[ -z $WORDS ]]; then
  echo "check_no_company_data: $patterns_file holds no pattern." >&2
  exit 2
fi
# Matched case-sensitively and only when the token holds a digit: case-insensitive matching would
# flag every 9-11 letter word starting with c or u.
SLACK_ID='\b[CU][0-9A-Z]{8,10}\b'

root=$(git rev-parse --show-toplevel)
cd "$root"

mode=all
if [[ $# -gt 0 && $1 == --staged ]]; then
  mode=staged
  shift
fi

files=()
if [[ $mode == staged ]]; then
  while IFS= read -r -d '' f; do files+=("$f"); done < <(git diff --cached --name-only -z --diff-filter=ACMR)
elif [[ $# -gt 0 ]]; then
  files=("$@")
else
  while IFS= read -r -d '' f; do files+=("$f"); done < <(git ls-files -z --cached --others --exclude-standard)
fi

content_of() {
  if [[ $mode == staged ]]; then git show ":$1"; else command cat -- "$1"; fi
}

status=0
for f in ${files[@]+"${files[@]}"}; do
  [[ $mode == staged || -f $f ]] || continue
  # The file name itself must be clean too.
  if printf '%s\n' "$f" | grep -qiE "$WORDS"; then
    echo "$f: file name matches a company pattern"
    status=1
  fi
  hits=$(content_of "$f" | LC_ALL=C grep -niE "$WORDS" || true)
  slack=$(content_of "$f" | LC_ALL=C grep -noE "$SLACK_ID" | grep -E ':[CU][A-Z]*[0-9]' || true)
  if [[ -n $hits || -n $slack ]]; then
    status=1
    [[ -n $hits ]] && printf '%s\n' "$hits" | sed "s|^|$f:|"
    [[ -n $slack ]] && printf '%s\n' "$slack" | sed "s|^|$f: Slack id at line |"
  fi
done

if [[ $status -ne 0 ]]; then
  echo "check_no_company_data: company-specific content found. Move it to your private config." >&2
else
  echo "check_no_company_data: clean (${#files[@]} files, mode $mode)"
fi
exit $status
