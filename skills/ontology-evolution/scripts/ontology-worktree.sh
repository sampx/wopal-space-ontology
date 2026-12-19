#!/usr/bin/env bash
# Create or remount one isolated ontology worktree. Never clean up on failure.
set -uo pipefail
export LC_ALL=C GIT_OPTIONAL_LOCKS=0

refuse() { printf 'ontology-worktree: %s\n' "$*" >&2; exit 1; }
usage() { refuse 'usage from the registered space root: ontology-worktree.sh create <slug> [--reuse [--base-commit <sha>]]'; }

[[ $# -ge 2 && $1 == create ]] || usage
slug=$2
shift 2
[[ ${#slug} -le 24 && $slug =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?$ && $slug != *--* ]] || refuse 'slug must be 1–24 lowercase ASCII letters, digits, or single hyphens; start and end with a letter or digit'
reuse=false
claimed_base=
if [[ $# -gt 0 && $1 == --reuse ]]; then reuse=true; shift; fi
if [[ $# -eq 2 && $1 == --base-commit && $reuse == true ]]; then
  [[ $2 =~ ^[0-9a-fA-F]{40}$ ]] || refuse '--base-commit needs a full 40-digit commit SHA'
  claimed_base=$2
  shift 2
fi
[[ $# -eq 0 ]] || usage

# Prevent caller Git environment from retargeting any worktree or index.
local_vars=$(git rev-parse --local-env-vars) || refuse 'cannot discover Git environment overrides'
for var in $local_vars; do
  [[ -z ${!var+x} ]] || refuse "unset Git override $var before creating an ontology worktree"
done
root=$(pwd -P) || refuse 'cannot resolve space root'
structure="$root/.wopal-space/STRUCTURE.md"
[[ ! -L "$root/.wopal-space" && -f "$structure" && ! -L "$structure" ]] || refuse 'run from the registered space root (missing STRUCTURE.md)'
space=$(awk 'NR==1 {if ($0!="---") exit 1; next} /^---$/ {if (n!=1) exit 1; print name; end=1; exit} /^space:[[:blank:]]+/ {n++; name=$2} END {if (!end) exit 1}' "$structure") || refuse 'cannot read one space name from STRUCTURE.md frontmatter'
[[ $space =~ ^[a-z0-9][a-z0-9-]*$ ]] || refuse 'invalid registered space name'
src="$root/.wopal"
parent="$root/.worktrees"
relative=".worktrees/ontology-$slug"
target="$root/$relative"
branch="ontology/$space/$slug"
ref="refs/heads/$branch"
registered="refs/heads/space/$space"
[[ ! -L "$src" && -d "$src" && -f "$src/.git" && ! -L "$src/.git" ]] || refuse 'expected .wopal to be the registered linked Git worktree'
[[ $(git -C "$src" rev-parse --show-toplevel) == "$src" ]] || refuse 'registered checkout is not the Git toplevel'
[[ $(git -C "$src" symbolic-ref -q HEAD) == "$registered" ]] || refuse "registered checkout must be on $registered"
[[ ! -L "$parent" && ( ! -e "$parent" || -d "$parent" ) ]] || refuse "not a real worktree parent: $parent"
[[ ! -e "$target" && ! -L "$target" ]] || refuse "target directory is occupied: $target"
registered_head=$(git -C "$src" rev-parse --verify "$registered^{commit}") || refuse 'cannot resolve registered HEAD'
for state in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply sequencer; do
  state_path=$(git -C "$src" rev-parse --path-format=absolute --git-path "$state") || refuse "cannot inspect $state"
  [[ ! -e "$state_path" ]] || refuse "unfinished Git operation: $state"
done
# Isolation uses the committed ref and worktree-local sparse patterns, not the
# source index or working files. Inspect without requiring unrelated work to be clean.
git -C "$src" status --porcelain=v1 --untracked-files=all >/dev/null || refuse 'cannot inspect source status'
unmerged=$(git -C "$src" ls-files --unmerged) || refuse 'cannot inspect source index'
[[ -z $unmerged ]] || refuse 'registered .wopal has unresolved index conflicts'
[[ $(git -C "$src" config --bool --get core.sparseCheckout) == true && $(git -C "$src" config --bool --get core.sparseCheckoutCone) == false ]] || refuse 'registered .wopal must have ontology non-cone sparse checkout enabled'
[[ $(git -C "$src" config --bool --get extensions.worktreeConfig) == true ]] || refuse 'sparse configuration must be worktree-local'
patterns=$(git -C "$src" rev-parse --path-format=absolute --git-path info/sparse-checkout) || refuse 'cannot resolve registered sparse patterns'
[[ -f "$patterns" && ! -L "$patterns" && -s "$patterns" ]] || refuse 'missing or empty registered sparse patterns'
count=$(awk 'NF && $0 !~ /^#/ {if (substr($0,length($0)-1)=="//") bad=1; n++} END {if (!n || bad) exit 1; print n}' "$patterns") || refuse 'empty sparse range or invalid doubled directory slash'
pattern_hash=$(git -C "$src" hash-object --no-filters -- "$patterns") || refuse 'cannot fingerprint registered sparse patterns'

index_in_range() {
  local tree=$1 record path count=0
  while IFS= read -r -d '' record; do
    [[ $record == 'S '* ]] && continue
    path=${record:2}
    if [[ ! -e "$tree/$path" && ! -L "$tree/$path" ]]; then
      printf 'ontology-worktree: in-range index path missing on disk: %s\n' "$path" >&2
      return 1
    fi
    printf '%s\0' "$path"
    count=$((count+1))
  done
  [[ $count -gt 0 ]]
}

verify_sparse() {
  local tree=$1 expected actual tracked indexed
  # An empty index can appear clean after worktree add --no-checkout.
  tracked=$(git -C "$tree" ls-tree -r --name-only -z HEAD | git -C "$tree" hash-object --stdin) || return 1
  indexed=$(git -C "$tree" ls-files -z | git -C "$tree" hash-object --stdin) || return 1
  [[ $tracked == "$indexed" ]] || return 1
  git -C "$tree" diff --cached --quiet HEAD -- || return 1
  expected=$(git -C "$tree" ls-files -z | git -C "$tree" sparse-checkout check-rules -z | git -C "$tree" hash-object --stdin) || return 1
  actual=$(git -C "$tree" ls-files -tz | index_in_range "$tree" | git -C "$tree" hash-object --stdin) || return 1
  [[ $expected == "$actual" ]] || return 1
  # The ontology root ignore file must be physically present when in range.
  if [[ $(printf '.gitignore\n' | git -C "$tree" sparse-checkout check-rules) == .gitignore ]] && git -C "$tree" cat-file -e HEAD:.gitignore; then
    [[ -f "$tree/.gitignore" ]] || return 1
  fi
}

check_occupancy() {
  local item occupied=false
  # Preserve NUL delimiters using an explicit end sentinel after successful Git.
  local complete=false
  while IFS= read -r -d '' item; do
    case "$item" in
      "branch $ref"|"worktree $target") occupied=true ;;
      '!end!') complete=true ;;
    esac
  done < <(git -C "$src" worktree list --porcelain -z && printf '!end!\0')
  [[ $complete == true ]] || refuse 'cannot read Git worktree registrations'
  [[ $occupied == false ]] || refuse "branch or checkout path already held by a worktree: $branch, $target"
}
check_occupancy

# The native ref log records both ends of each transition. Require an intact
# creation-to-tip chain and a genuine first creation record, not a recent entry
# that became oldest after Git expired the original history.
creation_base() {
  local log
  log=$(git -C "$src" rev-parse --path-format=absolute --git-path "logs/$ref") || return 1
  [[ -f "$log" && ! -L "$log" ]] || return 1
  awk -F '\t' -v zero=0000000000000000000000000000000000000000 -v tip="$tip" '
    { split($1, fields, " "); old=fields[1]; new=fields[2] }
    NR == 1 { if (old != zero || $2 !~ /^branch: Created from .+/) bad=1; first=new; prev=zero }
    { if (old != prev || length(new)!=40 || new !~ /^[a-f0-9]+$/) bad=1; prev=new }
    END { if (!NR || bad || prev != tip) exit 1; print first }
  ' "$log"
}

if $reuse; then
  tip=$(git -C "$src" rev-parse --verify "$ref^{commit}") || refuse "reuse requires existing branch $branch"
  auxiliary=$(git -C "$src" merge-base "$registered_head" "$tip") || refuse 'cannot find shared history with registered branch'
  if [[ -n $claimed_base ]]; then
    base=$(git -C "$src" rev-parse --verify "$claimed_base^{commit}") || refuse 'Flow Node base is not a real commit'
    [[ $base == "$(printf '%s' "$claimed_base" | tr 'A-F' 'a-f')" ]] || refuse 'Flow Node base must identify a commit object, not a tag'
    evidence=flow-node
    if original=$(creation_base); then
      [[ $original == "$base" ]] || refuse 'Flow Node base disagrees with the intact branch creation reflog'
    fi
  else
    base=$(creation_base) || refuse 'no verified Flow Node base and no intact native branch creation reflog'
    [[ $(git -C "$src" cat-file -t "$base") == commit ]] || refuse 'creation reflog does not identify a real commit'
    evidence=creation-reflog
  fi
  git -C "$src" merge-base --is-ancestor "$base" "$tip" && git -C "$src" merge-base --is-ancestor "$base" "$auxiliary" || refuse 'original base conflicts with isolation ancestry or current merge-base'
else
  git -C "$src" show-ref --exists "$ref"
  case $? in
    0) refuse "branch exists; verify ownership before requesting reuse: $branch" ;;
    2) ;;
    *) refuse "cannot verify target branch is unused: $branch" ;;
  esac
  base=$registered_head tip=$registered_head auxiliary=$registered_head evidence=registered-head
fi

partial() {
  printf 'ontology-worktree: failed at %s; completed: %s\n' "$1" "$completed" >&2
  if git -C "$src" show-ref --verify --quiet "$ref"; then
    printf '  remaining branch: %s\n' "$ref" >&2
  fi
  if [[ -e "$target" || -L "$target" ]]; then
    printf '  remaining directory: %s\n' "$target" >&2
  fi
  printf '  inspect Git worktree registrations and the intended path %s; no cleanup attempted\n' "$target" >&2
  exit 1
}

[[ $(git -C "$src" symbolic-ref -q HEAD) == "$registered" && $(git -C "$src" rev-parse --verify HEAD) == "$registered_head" ]] || refuse 'registered branch moved during preflight'
[[ $(git -C "$src" hash-object --no-filters -- "$patterns") == "$pattern_hash" ]] || refuse 'registered sparse patterns changed during preflight'
[[ ! -L "$parent" && ! -e "$target" && ! -L "$target" ]] || refuse 'target path changed during preflight'
completed='preflight'
if ! $reuse; then
  git -C "$src" branch --create-reflog "$branch" "$base" || partial 'branch creation (Git rejected the operation)'
fi
completed='preflight, branch identified'
git -C "$src" -c core.hooksPath=/dev/null worktree add --no-checkout "$target" "$branch" || partial 'worktree attachment (Git rejected the operation)'
completed='preflight, branch identified, worktree attached'
git -C "$target" sparse-checkout set --no-cone --no-sparse-index --stdin < "$patterns" || partial 'sparse range configuration (Git rejected the patterns)'
completed='preflight, branch identified, worktree attached, sparse range configured'
git -C "$target" read-tree -mu HEAD || partial 'materialization (Git could not populate index and disk)'
completed='preflight, branch identified, worktree attached, sparse range configured, materialized'
target_patterns=$(git -C "$target" rev-parse --path-format=absolute --git-path info/sparse-checkout) || partial 'sparse path inspection'
[[ $(git -C "$target" hash-object --no-filters -- "$target_patterns") == "$pattern_hash" ]] || partial 'sparse verification (range differs from the source snapshot)'
[[ $(git -C "$target" symbolic-ref -q HEAD) == "$ref" && $(git -C "$target" rev-parse --verify HEAD) == "$tip" ]] || partial 'ref verification (attached branch or commit differs)'
verify_sparse "$target" || partial 'materialization verification (HEAD, index, sparse range or disk disagrees)'
status=$(git -C "$target" status --porcelain=v1 --untracked-files=all) || partial 'worktree status inspection'
[[ -z $status && $(git -C "$src" symbolic-ref -q HEAD) == "$registered" && $(git -C "$src" rev-parse --verify "$registered") == "$registered_head" ]] || partial 'final state check (target dirty or registered branch moved)'
[[ $(git -C "$src" hash-object --no-filters -- "$patterns") == "$pattern_hash" ]] || partial 'final state check (registered sparse patterns changed)'
printf 'branch=%s\nbaseCommit=%s\nbaseEvidence=%s\nworktree=%s\nsparsePatterns=%s\nregisteredHead=%s\nmergeBase=%s\n' \
  "$branch" "$base" "$evidence" "$relative" "$count" "$registered_head" "$auxiliary"
