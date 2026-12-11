#!/usr/bin/env bash
# Integration regressions against disposable, real Git repositories.
set -euo pipefail
source_script="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/worktree.sh"
space="$(cd "$(dirname "$source_script")/../../../.." && pwd -P)"
suite=$(mktemp -d "$space/.wopal-space/.tmp/git-worktrees-test.XXXXXX")
trap 'rm -rf -- "$suite"' EXIT
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_NAMESPACE GIT_CONFIG GIT_TEMPLATE_DIR
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
export GIT_AUTHOR_NAME=Fixture GIT_AUTHOR_EMAIL=fixture@example.invalid
export GIT_COMMITTER_NAME=Fixture GIT_COMMITTER_EMAIL=fixture@example.invalid
failures=0
setup_case() {
    base="$suite/$1"
    export HOME="$base/home" XDG_CONFIG_HOME="$base/config" TMPDIR="$base/tmp"
    mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$TMPDIR"
    mkdir -p "$base/.wopal/skills/git-worktrees/scripts" "$base/projects"
    printf 'gitdir: fixture\n' > "$base/.wopal/.git"
    cp "$source_script" "$base/.wopal/skills/git-worktrees/scripts/"
    script="$base/.wopal/skills/git-worktrees/scripts/worktree.sh"
    p="$base/projects/demo"
    init "$p"
}
check() {
    local label="$1"; shift
    local result
    set +e
    (set -e; setup_case "$label"; "$@")
    result=$?
    set -e
    if [ "$result" -eq 0 ]; then printf 'PASS %s\n' "$label"
    else printf 'FAIL %s\n' "$label"; failures=$((failures + 1)); fi
}
run() { bash "$script" "$@"; }
reject() {
    if run "$@" >"$base/output" 2>&1; then return 1; fi
    test -s "$base/output"
}
init() {
    mkdir -p "$1"
    git -C "$1" init -q -b "${2:-main}"
    git -C "$1" commit -qm base --allow-empty
}
has_branch() { git -C "$1" show-ref --verify --quiet "refs/heads/$2"; }
case_unmerged() {
    run create demo feature/unique >/dev/null
    local w="$base/.worktrees/demo-feature-unique"
    git -C "$w" commit -qm unique --allow-empty
    run remove demo feature/unique >/dev/null
    test ! -e "$w" && has_branch "$p" feature/unique
}
case_collision() {
    run create demo feature/a >/dev/null
    reject remove demo feature-a &&
        test -d "$base/.worktrees/demo-feature-a" &&
        has_branch "$p" feature/a
}
case_dirty() {
    run create demo dirty >/dev/null
    local w="$base/.worktrees/demo-dirty"
    git -C "$w" config status.showUntrackedFiles no
    printf 'keep\n' > "$w/untracked"
    reject remove demo dirty &&
        test -f "$w/untracked" && has_branch "$p" dirty
}
case_submodule() {
    local source="$base/subsource" repo="$base/projects/with-sub"
    init "$source"; init "$repo"
    git -C "$repo" -c protocol.file.allow=always submodule add -q "$source" sub
    git -C "$repo" commit -qam submodule
    run create with-sub local-work >/dev/null
    local w="$base/.worktrees/with-sub-local-work"
    git -C "$w" -c protocol.file.allow=always submodule update --init -q
    git -C "$w/sub" switch -qc private
    git -C "$w/sub" commit -qm unique --allow-empty
    git -C "$w/sub" switch -q --detach HEAD^
    reject remove with-sub local-work &&
        has_branch "$w/sub" private && has_branch "$repo" local-work
}
case_base() {
    local repo="$base/projects/slash"
    init "$repo" release/main
    git -C "$repo" symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/release/main
    run create slash work >/dev/null &&
        test "$(git -C "$base/.worktrees/slash-work" rev-parse HEAD)" = "$(git -C "$repo" rev-parse refs/heads/release/main)"
}
case_existing() {
    local repo="$base/projects/existing"
    init "$repo" develop
    git -C "$repo" branch reuse
    run create existing reuse --existing >/dev/null &&
        test "$(git -C "$base/.worktrees/existing-reuse" symbolic-ref HEAD)" = refs/heads/reuse
}
case_tag() {
    git -C "$p" tag tag-only
    reject create demo tag-only --existing &&
        test ! -e "$base/.worktrees/demo-tag-only"
}
case_list() {
    init "$base/projects/demo-other"
    run create demo list-target >/dev/null
    run create demo-other work >/dev/null
    local result
    result=$(run list demo) || return 1
    [[ "$result" != *demo-other-work* && "$result" == *demo-list-target* ]]
}
case_outside() {
    init "$base/outside"
    ln -s "$base/outside" "$base/projects/escape"
    reject create ../outside work && reject create escape work &&
        ! has_branch "$base/outside" work
}
case_squash_delete() {
    run create demo squash >/dev/null
    local w="$base/.worktrees/demo-squash"
    printf 'delivery\n' > "$w/delivery"
    git -C "$w" add delivery
    git -C "$w" commit -qm delivery
    git -C "$p" merge --squash squash >/dev/null
    git -C "$p" commit -qm squash
    run remove demo squash --delete-branch >/dev/null
    test ! -e "$w" && ! has_branch "$p" squash && test -f "$p/delivery"
}
case_moved() {
    run create demo moved >/dev/null
    local old="$base/.worktrees/demo-moved" moved="$base/.worktrees/renamed tree"
    git -C "$p" worktree move "$old" "$moved"
    run remove demo moved >/dev/null
    test ! -e "$moved" && has_branch "$p" moved
}
case_locked() {
    run create demo locked >/dev/null
    local w="$base/.worktrees/demo-locked"
    git -C "$p" worktree lock "$w"
    reject remove demo locked --delete-branch &&
        test -d "$w" && has_branch "$p" locked
}
case_explicit_base() {
    git -C "$p" branch alternate
    local tip
    tip=$(git -C "$p" rev-parse refs/heads/alternate)
    run create demo based --base alternate >/dev/null
    test "$(git -C "$base/.worktrees/demo-based" rev-parse HEAD)" = "$tip"
}
case_dirty_primary() {
    printf 'keep\n' > "$p/primary-local"
    run create demo isolated >/dev/null
    test "$(cat "$p/primary-local")" = keep &&
        test ! -e "$base/.worktrees/demo-isolated/primary-local"
}
case_no_implicit_branch_deletion() {
    git -C "$p" branch no-worktree
    reject remove demo no-worktree --delete-branch &&
        has_branch "$p" no-worktree
}
case_create_diagnostics() {
    git -C "$p" branch occupied
    git -C "$p" worktree add -q "$base/outside-tree" occupied
    reject create demo occupied --existing &&
        grep -qi 'already' "$base/output" &&
        test -d "$base/outside-tree"
}
case_clean_submodule_refusal() {
    local source="$base/subsource" repo="$base/projects/with-sub"
    init "$source"; init "$repo"
    git -C "$repo" -c protocol.file.allow=always submodule add -q "$source" sub
    git -C "$repo" commit -qam submodule
    run create with-sub clean >/dev/null
    local w="$base/.worktrees/with-sub-clean"
    git -C "$w" -c protocol.file.allow=always submodule update --init -q
    reject remove with-sub clean --delete-branch &&
        test -e "$w/sub/.git" && has_branch "$repo" clean
}
case_branch_tag_ambiguity() {
    git -C "$p" branch reuse
    git -C "$p" tag reuse
    run create demo reuse --existing >/dev/null &&
        test "$(git -C "$base/.worktrees/demo-reuse" symbolic-ref HEAD)" = refs/heads/reuse
}
case_base_tag_ambiguity() {
    git -C "$p" tag alternate
    reject create demo from-tag --base alternate &&
        ! has_branch "$p" from-tag
}
case_collision_create() {
    run create demo feature/a >/dev/null
    reject create demo feature-a &&
        test -d "$base/.worktrees/demo-feature-a" &&
        ! has_branch "$p" feature-a
}
check unmerged_branch_preserved case_unmerged
check branch_path_collision case_collision
check hidden_untracked_preserved case_dirty
check submodule_private_commit_preserved case_submodule
check slash_default_branch case_base
check existing_without_main case_existing
check tag_is_not_branch case_tag
check exact_project_listing case_list
check reject_outside_project case_outside
check authorized_squash_branch_deletion case_squash_delete
check moved_worktree_identity case_moved
check locked_worktree_preserved case_locked
check explicit_local_base case_explicit_base
check dirty_primary_preserved case_dirty_primary
check absent_worktree_preserves_branch case_no_implicit_branch_deletion
check native_git_diagnostics case_create_diagnostics
check clean_initialized_submodule_preserved case_clean_submodule_refusal
check exact_branch_with_same_named_tag case_branch_tag_ambiguity
check tag_is_not_base_branch case_base_tag_ambiguity
check create_collision_refused case_collision_create
printf '%s failures\n' "$failures"
test "$failures" -eq 0
