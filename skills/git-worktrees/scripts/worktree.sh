#!/usr/bin/env bash
# Workspace-level Git worktrees for ordinary projects.
set -euo pipefail

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

find_workspace_root() {
    local dir
    dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
    while [ "$dir" != "/" ]; do
        if [ -f "$dir/.wopal/.git" ] &&
            grep -q '^gitdir:' "$dir/.wopal/.git"; then
            printf '%s\n' "$dir"
            return 0
        fi
        dir=$(dirname "$dir")
    done
    return 1
}

resolve_project_dir() {
    local project="$1" root="$2" candidate top
    case "$project" in
        ''|.|..|-*|*/*|*$'\n'*) return 1 ;;
    esac
    candidate="$root/projects/$project"
    [ -d "$candidate" ] && [ ! -L "$candidate" ] &&
        [ ! -L "$root/projects" ] || return 1
    [ -d "$candidate/.git" ] || [ -f "$candidate/.git" ] || return 1
    top=$(git -C "$candidate" rev-parse --show-toplevel) || return 1
    [ "$(cd "$top" && pwd -P)" = "$candidate" ] || return 1
    printf '%s\n' "$candidate"
}

project_dir_or_die() {
    resolve_project_dir "$1" "$2" ||
        die "invalid project: $1 (expected a Git repository directly under projects/)"
}

validate_branch() {
    local branch="$1"
    case "$branch" in ''|-*|HEAD) die "invalid branch: $branch" ;; esac
    git check-ref-format "refs/heads/$branch" >/dev/null ||
        die "invalid branch: $branch"
}

local_branch_exists() {
    git -C "$1" show-ref --verify --quiet "refs/heads/$2"
}

detect_main_branch() {
    local result
    if result=$(git -C "$1" symbolic-ref refs/remotes/origin/HEAD 2>/dev/null); then
        case "$result" in
            refs/remotes/origin/*)
                printf '%s\n' "${result#refs/remotes/origin/}"
                return 0 ;;
        esac
    fi
    printf '%s\n' main
}

# Read actual Git registrations; the directory name is never an identity.
# NUL-delimited porcelain handles spaces and avoids Git's path quoting.
# Empty wanted branch lists all registrations within the managed directory.
registered_paths() {
    local project_dir="$1" base="$2" wanted="${3:-}"
    git -C "$project_dir" worktree list --porcelain -z |
        (
            local field path="" branch="" relative=""
            while IFS= read -r -d '' field; do
                case "$field" in
                    'worktree '*) path="${field#worktree }" ;;
                    'branch '*) branch="${field#branch }" ;;
                    '')
                        if [ -n "$path" ] && [[ "$path" == "$base/"* ]]; then
                            relative="${path#"$base"/}"
                            case "$relative" in
                                ''|*/*|*$'\n'*) ;;
                                *)
                                    if [ -z "$wanted" ] || [ "$branch" = "refs/heads/$wanted" ]; then
                                        printf '%s\n' "$path"
                                    fi ;;
                            esac
                        fi
                        path="" branch="" ;;
                esac
            done
        )
}

managed_base() {
    local base="$1/.worktrees"
    [ ! -L "$base" ] || die "worktree directory must not be a symlink: $base"
    [ ! -e "$base" ] || [ -d "$base" ] || die "not a directory: $base"
    printf '%s\n' "$base"
}

# Observe status before mutation without changing or stashing unrelated work.
observe_status() {
    git -C "$1" --no-optional-locks status --porcelain --untracked-files=all --ignore-submodules=none >/dev/null
}

print_install_hint() {
    local dir="$1"
    if [ -f "$dir/package.json" ]; then
        local pm
        pm=$(grep -o '"packageManager"[[:space:]]*:[[:space:]]*"[^"]*"' "$dir/package.json" 2>/dev/null | sed 's/.*"\([^"]*\)".*/\1/' | cut -d'@' -f1 || true)
        case "$pm" in
            npm|pnpm|bun|yarn) ;;
            *)
                if [ -f "$dir/pnpm-lock.yaml" ] || [ -f "$dir/pnpm-workspace.yaml" ]; then
                    pm=pnpm
                elif [ -f "$dir/bun.lock" ] || [ -f "$dir/bun.lockb" ]; then
                    pm=bun
                elif [ -f "$dir/yarn.lock" ]; then
                    pm=yarn
                else
                    pm=npm
                fi ;;
        esac
        printf 'install: cd %q && %s install\n' "$dir" "$pm"
    elif [ -f "$dir/pyproject.toml" ] || [ -f "$dir/requirements.txt" ]; then
        printf 'install: cd %q && pip install -e .\n' "$dir"
    elif [ -f "$dir/Cargo.toml" ]; then
        printf 'install: cd %q && cargo build\n' "$dir"
    elif [ -f "$dir/go.mod" ]; then
        printf 'install: cd %q && go mod download\n' "$dir"
    fi
}

cmd_create() {
    [ "$#" -ge 2 ] || die "usage: create <project> <branch> [--existing | --base <branch>]"
    local project="$1" branch="$2" use_existing=false base_branch=""
    shift 2
    validate_branch "$branch"
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --existing) use_existing=true; shift ;;
            --base)
                [ "$#" -ge 2 ] || die "--base requires a local branch"
                base_branch="$2"; validate_branch "$base_branch"; shift 2 ;;
            *) die "unknown option: $1" ;;
        esac
    done
    if [ "$use_existing" = true ] && [ -n "$base_branch" ]; then
        die "--existing and --base are mutually exclusive"
    fi
    local root repo base path slug actual
    root=$(find_workspace_root) || die "workspace root not found"
    repo=$(project_dir_or_die "$project" "$root") || exit 1
    base=$(managed_base "$root") || exit 1
    slug="${branch//\//-}"
    path="$base/$project-$slug"
    [ ! -e "$path" ] && [ ! -L "$path" ] ||
        die "worktree path already exists: $path"
    if [ "$use_existing" = true ]; then
        local_branch_exists "$repo" "$branch" ||
            die "local branch '$branch' not found"
    else
        if local_branch_exists "$repo" "$branch"; then
            die "branch '$branch' already exists, use --existing"
        fi
        if [ -z "$base_branch" ]; then
            base_branch=$(detect_main_branch "$repo")
        fi
        validate_branch "$base_branch"
        local_branch_exists "$repo" "$base_branch" ||
            die "local base branch '$base_branch' not found; specify --base <branch>"
    fi
    observe_status "$repo" || die "cannot inspect project status"
    mkdir -p "$base"
    if [ "$use_existing" = true ]; then
        git -C "$repo" worktree add --no-guess-remote "$path" "$branch" >&2
    else
        git -C "$repo" worktree add -b "$branch" "$path" "refs/heads/$base_branch" >&2
    fi
    actual=$(git -C "$path" symbolic-ref HEAD) ||
        die "created worktree has no attached branch: $path"
    [ "$actual" = "refs/heads/$branch" ] ||
        die "created worktree has unexpected branch: $actual"
    printf '%s\n' "$path"
    if [ -f "$path/.gitmodules" ]; then
        echo "submodule: initialize from project instructions before building"
    fi
    print_install_hint "$path"
}

list_project() {
    local repo="$1" base="$2" paths path
    paths=$(registered_paths "$repo" "$base") || die "cannot list worktrees for $repo"
    [ -n "$paths" ] || return 0
    while IFS= read -r path; do
        printf '%s\n' "${path##*/}"
    done <<< "$paths"
}

cmd_list() {
    [ "$#" -le 1 ] || die "usage: list [--all|<project>]"
    local root base repo candidate project
    root=$(find_workspace_root) || die "workspace root not found"
    base=$(managed_base "$root") || exit 1
    if [ "$#" -eq 1 ] && [ "$1" != "--all" ]; then
        repo=$(project_dir_or_die "$1" "$root") || exit 1
        list_project "$repo" "$base"
    else
        for candidate in "$root/projects/"*; do
            project="${candidate##*/}"
            if repo=$(resolve_project_dir "$project" "$root"); then
                list_project "$repo" "$base"
            fi
        done
    fi
}

cmd_remove() {
    [ "$#" -ge 2 ] && [ "$#" -le 3 ] ||
        die "usage: remove <project> <branch> [--delete-branch]"
    local project="$1" branch="$2" delete_branch=false
    if [ "$#" -eq 3 ]; then
        [ "$3" = "--delete-branch" ] || die "unknown option: $3"
        delete_branch=true
    fi
    validate_branch "$branch"
    local root repo base path actual common expected_common status tip current_tip top
    root=$(find_workspace_root) || die "workspace root not found"
    repo=$(project_dir_or_die "$project" "$root") || exit 1
    base=$(managed_base "$root") || exit 1
    path=$(registered_paths "$repo" "$base" "$branch") ||
        die "cannot inspect registered worktrees"
    [ -n "$path" ] || die "no managed worktree registered for branch '$branch'; branch preserved"
    [[ "$path" != *$'\n'* ]] || die "ambiguous worktree registration"
    [ "$path" != "$repo" ] && [ -d "$path" ] && [ ! -L "$path" ] ||
        die "worktree path missing or unsafe: $path (branch preserved)"
    [ "$(cd "$path" && pwd -P)" = "$path" ] ||
        die "worktree path is not canonical: $path"
    top=$(git -C "$path" rev-parse --show-toplevel) ||
        die "cannot identify worktree root"
    [ "$top" = "$path" ] || die "worktree root mismatch: $top"
    actual=$(git -C "$path" symbolic-ref HEAD) || die "cannot identify worktree branch"
    [ "$actual" = "refs/heads/$branch" ] || die "worktree branch mismatch: $actual"
    common=$(git -C "$path" rev-parse --path-format=absolute --git-common-dir) ||
        die "cannot identify worktree repository"
    expected_common=$(git -C "$repo" rev-parse --path-format=absolute --git-common-dir) ||
        die "cannot identify project repository"
    common=$(cd "$common" && pwd -P) || die "cannot resolve worktree repository"
    expected_common=$(cd "$expected_common" && pwd -P) || die "cannot resolve project repository"
    [ "$common" = "$expected_common" ] ||
        die "worktree repository mismatch"
    tip=$(git -C "$repo" rev-parse --verify "refs/heads/$branch") ||
        die "local branch missing: $branch"
    if [ "$delete_branch" = true ]; then
        [ "$branch" != "$(detect_main_branch "$repo")" ] ||
            die "refusing to delete the project default branch"
    fi
    observe_status "$repo" || die "cannot inspect project status"
    status=$(git -C "$path" --no-optional-locks status --porcelain --untracked-files=all --ignore-submodules=none) ||
        die "cannot inspect worktree status; worktree and branch preserved"
    [ -z "$status" ] || die "worktree contains local changes or untracked files; worktree and branch preserved"
    # Git's normal removal protects locked worktrees and initialized
    # submodules. A clean parent status cannot prove a submodule's private
    # refs, stash, or reflog are recoverable; never override Git's refusal.
    git -C "$repo" worktree remove "$path" ||
        die "Git refused removal; worktree and branch preserved. Resolve the reported issue without discarding local work."
    printf 'removed worktree: %s\n' "$path"
    if [ "$delete_branch" = true ]; then
        current_tip=$(git -C "$repo" rev-parse --verify "refs/heads/$branch") ||
            die "worktree removed, but branch no longer exists: $branch"
        [ "$tip" = "$current_tip" ] ||
            die "worktree removed, but branch changed; branch preserved"
        # Explicit authorization is necessary for squash-merged branches,
        # whose original commits are not ancestors of the delivery commit.
        git -C "$repo" branch -D -- "$branch" ||
            die "worktree removed, but Git refused branch deletion: $branch"
    else
        printf 'preserved branch: %s\n' "$branch"
    fi
}

cmd_prune() {
    [ "$#" -eq 1 ] || die "usage: prune <project>"
    local root repo
    root=$(find_workspace_root) || die "workspace root not found"
    repo=$(project_dir_or_die "$1" "$root") || exit 1
    git -C "$repo" worktree prune --verbose
}

cmd_help() {
    cat <<'EOF'
usage: worktree.sh <command> [args]

  create <project> <branch> [--existing | --base <branch>]
  list [--all|<project>]
  remove <project> <branch> [--delete-branch]
  prune <project>
  help

create: new branches start from a local base (origin/HEAD's cached branch
        name, or main); --existing attaches an exact local branch.
remove: uses Git registration and non-forced worktree removal; preserves
        the branch unless --delete-branch is explicitly authorized.
prune: removes stale Git registrations, not branches or worktree files.
EOF
}

main() {
    local cmd="${1:-help}"
    shift || true
    case "$cmd" in
        create) cmd_create "$@" ;;
        list|ls) cmd_list "$@" ;;
        remove|rm) cmd_remove "$@" ;;
        prune) cmd_prune "$@" ;;
        help|--help|-h) cmd_help ;;
        *) die "unknown command: $cmd (use help)" ;;
    esac
}

main "$@"
