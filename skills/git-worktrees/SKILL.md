---
name: git-worktrees
description: Manage Git worktrees for ordinary projects under projects/ — create, reuse, list, remove, and prune worktrees, isolate parallel development, or troubleshoot project Git worktree operations.
---

# Git Worktree Management

Manage isolated worktrees for ordinary Git projects under `projects/`, in the workspace's `.worktrees/` directory. Ontology worktrees belong to `ontology-evolution`; the owning development workflow controls integration, delivery, and authorization to delete branches.

## Commands

From the workspace root, invoke the script at its installed path, for example:

```bash
bash .wopal/skills/git-worktrees/scripts/worktree.sh create <project> <branch> [--existing | --base <branch>]
bash .wopal/skills/git-worktrees/scripts/worktree.sh list [--all|<project>]
bash .wopal/skills/git-worktrees/scripts/worktree.sh remove <project> <branch> [--delete-branch]
bash .wopal/skills/git-worktrees/scripts/worktree.sh prune <project>
```

### Create

- `<project>` must be a Git repository immediately under `projects/`; paths escaping that directory and symbolic links are rejected.
- By default, create a new branch at the tip of the local branch named by the local `origin/HEAD` (or `main` when no local record exists), preserving the full branch name. No remote query is made. If that local base is absent, specify an existing local branch with `--base <branch>`; do not automatically fetch or switch branches.
- `--existing` attaches an exact local branch without requiring a default branch. It is mutually exclusive with `--base`. Tags and remote refs cannot substitute for local branches.
- Inspect project status before creation, but allow unrelated uncommitted changes. Do not stash or modify the original working tree.
- The directory is `.worktrees/<project>-<branch>`, replacing slashes in the branch name with hyphens. Reject path collisions rather than overwriting a worktree.
- On success, output the actual worktree path. Follow project instructions for dependencies and submodules; the script does not install or initialize them.

### List

`list` or `list --all` lists ordinary projects' worktrees; `list <project>` selects one project. List directory names from each repository's actual Git registrations inside the managed directory, never by guessing ownership from name prefixes. Missing directories can still have stale registrations.

### Remove

- Locate the exact project's branch and worktree using Git registrations; verify the actual directory, branch, and repository identity. Only immediate children of the workspace's `.worktrees/` directory may be removed.
- Stop on tracked edits, non-ignored untracked files (even if Git configuration hides them), identity mismatches, failed checks, or Git refusal. Preserve the branch and never retry with forced removal. A clean parent status does not prove that an initialized submodule has no local-only work.
- By default, remove only the worktree, retaining the local branch and its commits. Never delete a branch when no matching managed worktree exists.
- Use `--delete-branch` only when the owning workflow has verified completed integration or the user explicitly authorizes discarding that branch's contents, and deletion of that branch is authorized. The detected project default branch is protected. Delete the branch only after successful worktree removal; report preservation if the branch changes or Git refuses deletion. Squash integration does not make original commits ancestors of the delivery commit, so this option is not an unconditional cleanup flag.
- Normal Git removal may discard ignored files such as caches and build outputs. First ensure that they contain no user files that need preservation. If an initialized submodule causes Git to refuse removal, preserve it; save or publish submodule work according to the project instructions before addressing cleanup. Do not bypass refusal with `--force`.
- Confirm that no other agent is using the target worktree or branch. Follow the `dev-flow` public delivery SOP and the Git engineering rules for integration and deletion authorization.

### Prune registrations

`prune <project>` invokes Git's native worktree prune. It removes stale registrations that meet Git's pruning conditions, not local branches or existing worktree directories.

## Examples

```bash
bash .wopal/skills/git-worktrees/scripts/worktree.sh create my-project feature/new-feature
bash .wopal/skills/git-worktrees/scripts/worktree.sh create my-project fix/bug --base develop
bash .wopal/skills/git-worktrees/scripts/worktree.sh create my-project existing-branch --existing
bash .wopal/skills/git-worktrees/scripts/worktree.sh list my-project

# Remove only a clean worktree; retain the branch.
bash .wopal/skills/git-worktrees/scripts/worktree.sh remove my-project feature/new-feature
# Remove a different worktree and its branch only after verified integration and authorized deletion.
bash .wopal/skills/git-worktrees/scripts/worktree.sh remove my-project fix/bug --delete-branch
```

## Verification

From the workspace root, run `bash .wopal/skills/git-worktrees/scripts/test-worktree.sh`. The tests run in isolated Git repositories in the workspace temporary directory, without relying on network access or user Git configuration.
