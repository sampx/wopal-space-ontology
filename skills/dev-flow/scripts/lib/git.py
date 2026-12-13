"""Git operations wrapper for dev-flow.

Provides subprocess-based Git operations with clear error handling.
All functions work with an explicit repo_path to support multi-repo scenarios.
"""

import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from lib.logging import log_error, log_warn

# Retry budget for race self-healing on push (issue #215).
PUSH_RETRY_LIMIT = 3
PUSH_RETRY_DELAY = 0.5


@dataclass
class GitMutationFailure:
    """Structured failure of a Git mutation command, with full diagnostics.

    Returned instead of a bare False so callers can surface the root cause:
    the failing command, its cwd, exit code, and raw stdout/stderr.

    Falsy by design: existing `if not commit_paths(...)` checks keep working,
    while `str(failure)` renders a labeled diagnostic for logs.
    """

    command: list[str]
    cwd: str
    exit_code: int
    stdout: str
    stderr: str

    def __bool__(self) -> bool:
        return False

    @classmethod
    def from_completed(
        cls, command: list[str], cwd: str, result: subprocess.CompletedProcess,
    ) -> "GitMutationFailure":
        return cls(
            command=list(command),
            cwd=cwd,
            exit_code=result.returncode,
            stdout=result.stdout or "",
            stderr=result.stderr or "",
        )

    def __str__(self) -> str:
        lines = [
            f"command: {' '.join(self.command)}",
            f"cwd: {self.cwd}",
            f"exit code: {self.exit_code}",
        ]
        if self.stdout.strip():
            lines.append(f"stdout: {self.stdout.strip()}")
        if self.stderr.strip():
            lines.append(f"stderr: {self.stderr.strip()}")
        return "\n".join(lines)


def is_repo_dirty(repo_path: str, ignore_paths: list[str] | None = None) -> bool:
    """Check if git repo has uncommitted changes.

    Args:
        repo_path: Path to git repository root
        ignore_paths: Optional list of absolute paths to exclude from dirty check.
            When the only dirty files are in this list, returns False.

    Returns:
        True if repo has uncommitted changes (staged or unstaged)
        False if repo is clean, path is not a valid repo, or only ignored files are dirty
    """
    dirty_lines = get_dirty_lines(repo_path)
    if not dirty_lines:
        return False
    if not ignore_paths:
        return True

    # Resolve both repo and ignore paths to canonical form (handles macOS /var→/private/var)
    repo = Path(repo_path).resolve()
    ignored_resolved: set[str] = set()
    for ip in ignore_paths:
        ignored_resolved.add(str(Path(ip).resolve()))

    # Filter out dirty lines whose resolved path matches an ignored path
    for line in dirty_lines:
        file_path = line[3:].strip()
        full_path = str((repo / file_path).resolve())
        if full_path not in ignored_resolved:
            return True
    return False


def get_dirty_lines(repo_path: str) -> list[str]:
    """Run git status --porcelain and return dirty file lines.

    Args:
        repo_path: Path to git repository root

    Returns:
        List of non-empty porcelain output lines. Empty list if clean or invalid.
    """
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.split("\n") if line.strip()]


def paths_have_changes(
    repo_path: str, paths: list[str]
) -> bool | GitMutationFailure:
    """Return whether named paths changed, or a structured status failure.

    Query failure must stay distinct from a clean result. Formal Delivery
    callers use this before deciding whether Plan metadata is durable; treating
    a failed `git status` as clean can otherwise report false success.
    """
    if not paths:
        return False
    command = ["git", "status", "--porcelain", "--", *paths]
    result = subprocess.run(
        command,
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return GitMutationFailure.from_completed(command, repo_path, result)
    return bool(result.stdout.strip())


def get_current_branch(repo_path: str) -> str:
    """Get current branch name.

    Args:
        repo_path: Path to git repository root

    Returns:
        Branch name, or empty string if not on a branch (detached HEAD)
        or path is not a valid repo
    """
    result = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def get_remote_url(repo_path: str) -> str:
    """Get remote URL for origin.

    Args:
        repo_path: Path to git repository root

    Returns:
        Remote URL string, or empty string if no origin configured
    """
    result = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def get_branch_head(repo_path: str, branch: str) -> str:
    """Get HEAD commit SHA of a branch.

    Args:
        repo_path: Path to git repository root
        branch: Branch name (e.g. "main", "space/wopal-workspace")

    Returns:
        Full commit SHA, or empty string if branch does not exist
    """
    result = subprocess.run(
        ["git", "rev-parse", branch],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def get_merge_base(repo_path: str, left: str, right: str) -> str:
    """Return the merge-base SHA for two refs, or empty string on failure."""
    result = subprocess.run(
        ["git", "merge-base", left, right],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def commit_exists(repo_path: str, commit: str) -> bool:
    """Return whether `commit` resolves to a commit object."""
    if not commit:
        return False
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{commit}^{{commit}}"],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def get_commit_subject(repo_path: str, commit: str) -> str:
    """Return a commit's subject verbatim, or empty string on failure."""
    result = subprocess.run(
        ["git", "show", "-s", "--format=%s", commit],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    return result.stdout.rstrip("\n") if result.returncode == 0 else ""


def commit_all(repo_path: str, message: str) -> bool | GitMutationFailure:
    """Commit all changes with given message.

    Args:
        repo_path: Path to git repository root
        message: Commit message

    Returns:
        True if commit succeeded (or nothing to commit);
        GitMutationFailure (falsy) with command/cwd/exit/stdout/stderr
        if `git add -A` or `git commit` failed
    """
    # Stage all changes
    add_cmd = ["git", "add", "-A"]
    add_result = subprocess.run(
        add_cmd,
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    if add_result.returncode != 0:
        return GitMutationFailure.from_completed(add_cmd, repo_path, add_result)

    # Commit
    commit_cmd = ["git", "commit", "-m", message]
    result = subprocess.run(
        commit_cmd,
        cwd=repo_path,
        capture_output=True,
        text=True,
    )

    # Git returns 1 if nothing to commit, which is acceptable
    # Return True for success (0) or nothing to commit
    if result.returncode == 0 or "nothing to commit" in result.stdout:
        return True
    return GitMutationFailure.from_completed(commit_cmd, repo_path, result)


def push(repo_path: str) -> bool:
    """Push current branch to remote.

    Args:
        repo_path: Path to git repository root

    Returns:
        True if push succeeded (or already up to date)
        False if push failed
    """
    branch = get_current_branch(repo_path)
    if not branch:
        return False  # Can't push detached HEAD

    result = subprocess.run(
        ["git", "push", "origin", branch],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )

    return result.returncode == 0


def get_common_git_dir(path: str) -> str:
    """Get the common git directory (shared across worktrees).

    For a main working tree this is .git/; for a worktree it resolves
    to the main repo's .git/ directory.  Comparing this value across
    two paths is a reliable way to test whether they belong to the
    same underlying repository.

    Args:
        path: Any path inside a git repo

    Returns:
        Absolute path to the common git directory, or empty string
    """
    result = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"],
        cwd=path,
        capture_output=True,
        text=True,
    )
    raw = result.stdout.strip()
    if not raw:
        return ""
    # git rev-parse --git-common-dir returns a path relative to the repo working
    # directory.  Resolve it against cwd (the `path` argument) so it becomes
    # absolute regardless of the process CWD.
    common_dir = (Path(path) / raw).resolve()
    return str(common_dir)


def is_commit_in_remote(repo_path: str, remote: str = "origin", branch: str = "main") -> bool:
    """Check if HEAD commit is already pushed to remote branch.

    Args:
        repo_path: Path to git repository root
        remote: Remote name (default: origin)
        branch: Branch name (default: main)

    Returns:
        True if HEAD is ancestor of remote/branch (already pushed)
        False if HEAD is not pushed yet or cannot determine
    """
    # Fetch remote first — a failed fetch means the local tracking ref may
    # be stale, so "already pushed" cannot be confirmed (B-04).
    fetch_cmd = ["git", "fetch", remote, branch]
    fetch = subprocess.run(
        fetch_cmd,
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    if fetch.returncode != 0:
        log_warn(
            f"git fetch failed; cannot confirm HEAD is in {remote}/{branch}:\n"
            f"{GitMutationFailure.from_completed(fetch_cmd, repo_path, fetch)}"
        )
        return False

    # Check if HEAD is ancestor of remote/branch
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", "HEAD", f"{remote}/{branch}"],
        cwd=repo_path,
        capture_output=True,
    )

    # returncode 0 = HEAD is ancestor (already pushed)
    return result.returncode == 0
def get_relative_path(file_path: str, base_path: str) -> str:
    """Get relative path from base_path to file_path.

    Args:
        file_path: Absolute file path
        base_path: Base directory path

    Returns:
        Relative path string
    """
    file = Path(file_path).resolve()
    base = Path(base_path).resolve()

    try:
        return str(file.relative_to(base))
    except ValueError:
        # file_path is not relative to base_path
        return str(file)
def delete_branch(repo_path: str, branch: str, force: bool = False) -> bool:
    """Delete a local branch.

    Args:
        repo_path: Path to git repository root
        branch: Branch name to delete
        force: Use -D instead of -d

    Returns:
        True if deletion succeeded
    """
    flag = "-D" if force else "-d"
    result = subprocess.run(
        ["git", "branch", flag, branch],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0
def has_uncommitted_changes(repo_path: str) -> bool:
    """Check if repo has uncommitted changes. Alias for is_repo_dirty.

    Args:
        repo_path: Path to git repository root

    Returns:
        True if repo has uncommitted changes
    """
    return is_repo_dirty(repo_path)


def get_staged_paths(repo_path: str) -> list[str]:
    """Return the paths whose index entry differs from HEAD.

    Only staged entries can ride a commit that runs without a pathspec, so a
    delivery gate that needs to protect unrelated work must inspect the index
    rather than the whole working tree. Unstaged edits and untracked files are
    invisible here: `git merge --squash` refuses on its own when they collide
    with the incoming tree.

    Args:
        repo_path: Path to git repository root

    Returns:
        Repo-relative paths staged in the index; empty when the index matches HEAD.

    Raises:
        RuntimeError: git cannot report the index, so callers fail closed
            instead of treating an unreadable index as clean.
    """
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Cannot read staged paths in {repo_path}: {result.stderr.strip()}"
        )
    return [line for line in result.stdout.split("\n") if line.strip()]


def commit_paths(repo_root: str, paths: list[str], message: str) -> bool | GitMutationFailure:
    """Stage and commit specific paths in a given repo.

    Commits only the listed paths: `git commit` runs with a pathspec, so
    entries staged by someone else never ride this commit and keep their
    index state (a bare `git commit` would sweep the whole index).

    Args:
        repo_root: Path to git repository root
        paths: List of repo-relative paths to stage and commit
        message: Commit message

    Returns:
        True if commit succeeded or nothing to commit;
        GitMutationFailure (falsy) with command/cwd/exit/stdout/stderr
        if `git add` or `git commit` failed
    """
    if not paths:
        return True

    # Stage specific paths. A rename source no longer exists in the
    # worktree, so `git add` rejects it as an unmatched pathspec even though
    # its deletion is staged; retry with the paths that still exist — any
    # other add failure (lock, permissions, unknown path) stays fatal.
    add_cmd = ["git", "add", "--", *paths]
    add_result = subprocess.run(
        add_cmd,
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if add_result.returncode != 0:
        existing = [p for p in paths if (Path(repo_root) / p).exists()]
        if not existing or existing == paths:
            return GitMutationFailure.from_completed(add_cmd, repo_root, add_result)
        retry_cmd = ["git", "add", "--", *existing]
        retry_result = subprocess.run(
            retry_cmd,
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        if retry_result.returncode != 0:
            return GitMutationFailure.from_completed(
                retry_cmd, repo_root, retry_result,
            )

    # Commit only the named paths (pathspec commit); unrelated staged
    # entries are neither committed nor cleared.
    commit_cmd = ["git", "commit", "-m", message, "--", *paths]
    commit_result = subprocess.run(
        commit_cmd,
        cwd=repo_root,
        capture_output=True,
        text=True,
    )

    if commit_result.returncode == 0:
        return True

    # "nothing to commit" is acceptable
    if "nothing to commit" in commit_result.stdout:
        return True

    return GitMutationFailure.from_completed(commit_cmd, repo_root, commit_result)


def _run_git(repo_root: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )


def _is_ancestor(repo_root: str, older: str, newer: str) -> bool:
    """True if commit `older` is an ancestor of (or equal to) `newer`."""
    result = _run_git(repo_root, "merge-base", "--is-ancestor", older, newer)
    return result.returncode == 0


def is_ancestor(repo_root: str, older: str, newer: str) -> bool:
    """Public ancestry predicate for command-layer Git state checks."""
    return _is_ancestor(repo_root, older, newer)


def integrate_branch(
    repo_root: str,
    *,
    integration_branch: str,
    work_branch: str,
    delivery_base: str,
    strategy: str,
    commit_subject: str,
) -> str | GitMutationFailure:
    """Create one formal Delivery commit from a validated work branch.

    The caller owns Plan/business validation. This helper owns all Git
    mutations and returns the resulting formal commit SHA or structured Git
    diagnostics on failure.
    """
    if not get_branch_head(repo_root, integration_branch):
        return GitMutationFailure(
            command=["git", "rev-parse", integration_branch], cwd=repo_root,
            exit_code=1, stdout="", stderr=f"Unknown integration branch: {integration_branch}",
        )
    if not get_branch_head(repo_root, work_branch):
        return GitMutationFailure(
            command=["git", "rev-parse", work_branch], cwd=repo_root,
            exit_code=1, stdout="", stderr=f"Unknown work branch: {work_branch}",
        )
    if not _is_ancestor(repo_root, delivery_base, work_branch):
        return GitMutationFailure(
            command=["git", "merge-base", "--is-ancestor", delivery_base, work_branch],
            cwd=repo_root, exit_code=1, stdout="",
            stderr="Delivery Base Commit is not an ancestor of Work Branch",
        )
    if not _is_ancestor(repo_root, delivery_base, integration_branch):
        return GitMutationFailure(
            command=["git", "merge-base", "--is-ancestor", delivery_base, integration_branch],
            cwd=repo_root, exit_code=1, stdout="",
            stderr="Delivery Base Commit is not an ancestor of Integration Branch",
        )

    current = get_current_branch(repo_root)
    if current != integration_branch:
        checkout_cmd = ["git", "checkout", integration_branch]
        checkout = _run_git(repo_root, "checkout", integration_branch)
        if checkout.returncode != 0:
            return GitMutationFailure.from_completed(checkout_cmd, repo_root, checkout)

    if strategy == "squash":
        merge_cmd = ["git", "merge", "--squash", work_branch]
        merge = _run_git(repo_root, "merge", "--squash", work_branch)
        if merge.returncode != 0:
            return GitMutationFailure.from_completed(merge_cmd, repo_root, merge)
        commit_cmd = ["git", "commit", "-m", commit_subject]
        commit = _run_git(repo_root, "commit", "-m", commit_subject)
        if commit.returncode != 0:
            return GitMutationFailure.from_completed(commit_cmd, repo_root, commit)
    elif strategy == "preserve-history":
        merge_cmd = ["git", "merge", "--no-ff", work_branch, "-m", commit_subject]
        merge = _run_git(
            repo_root, "merge", "--no-ff", work_branch, "-m", commit_subject
        )
        if merge.returncode != 0:
            return GitMutationFailure.from_completed(merge_cmd, repo_root, merge)
    else:
        return GitMutationFailure(
            command=["git", "merge"], cwd=repo_root, exit_code=1,
            stdout="", stderr=f"Unsupported Integration Strategy: {strategy}",
        )

    head = get_branch_head(repo_root, integration_branch)
    if not head:
        return GitMutationFailure(
            command=["git", "rev-parse", integration_branch], cwd=repo_root,
            exit_code=1, stdout="", stderr="Could not resolve formal Integration Commit",
        )
    return head


def fast_forward_from_remote(
    repo_root: str, branch: str, remote: str = "origin"
) -> str | GitMutationFailure:
    """Fetch `remote/branch`, checkout branch, and fast-forward to it."""
    fetch_cmd = ["git", "fetch", remote, branch]
    fetch = _run_git(repo_root, "fetch", remote, branch)
    if fetch.returncode != 0:
        return GitMutationFailure.from_completed(fetch_cmd, repo_root, fetch)

    current = get_current_branch(repo_root)
    if current != branch:
        checkout_cmd = ["git", "checkout", branch]
        checkout = _run_git(repo_root, "checkout", branch)
        if checkout.returncode != 0:
            return GitMutationFailure.from_completed(checkout_cmd, repo_root, checkout)

    remote_ref = f"{remote}/{branch}"
    merge_cmd = ["git", "merge", "--ff-only", remote_ref]
    merge = _run_git(repo_root, "merge", "--ff-only", remote_ref)
    if merge.returncode != 0:
        return GitMutationFailure.from_completed(merge_cmd, repo_root, merge)

    head = get_branch_head(repo_root, branch)
    if not head:
        return GitMutationFailure(
            command=["git", "rev-parse", branch], cwd=repo_root,
            exit_code=1, stdout="", stderr=f"Could not resolve branch head: {branch}",
        )
    return head


def push_repo(repo_root: str, branch: str | None = None) -> bool | GitMutationFailure:
    """Push a specific branch in a given repo, healing parallel-run races.

    If branch is None, pushes the current branch.

    When the push is rejected because another process advanced the remote
    (the parallel flow.sh race, issue #215), this function self-heals:

    - origin tip is an ancestor of HEAD  -> plain retry after fetch
    - HEAD is an ancestor of origin tip  -> fetch + `git merge --ff-only`
      to catch up locally, then retry
    - true divergence with a dirty tree -> no recovery attempt (never
      autostash/rebase/force); returns False with manual instructions

    Args:
        repo_root: Path to git repository root
        branch: Branch name to push (None = current branch)

    Returns:
        True if push succeeded; GitMutationFailure (falsy) carrying the
        decisive attempt's command/cwd/exit/stdout/stderr otherwise.
        Intermediate recovery failures (fetch, fast-forward) are logged with
        full diagnostics as well, so no attempt's evidence is lost.
    """
    if branch is None:
        branch = get_current_branch(repo_root)
        if not branch:
            return GitMutationFailure(
                command=["git", "push", "origin"],
                cwd=repo_root,
                exit_code=1,
                stdout="",
                stderr="Cannot push: no current branch (detached HEAD)",
            )

    last_failure: GitMutationFailure | None = None
    for attempt in range(1, PUSH_RETRY_LIMIT + 1):
        push_cmd = ["git", "push", "origin", branch]
        result = _run_git(repo_root, "push", "origin", branch)
        if result.returncode == 0:
            return True

        last_failure = GitMutationFailure.from_completed(
            push_cmd, repo_root, result,
        )

        rejected = "non-fast-forward" in (result.stderr or "") or \
            "! [rejected]" in (result.stderr or "")
        if not rejected:
            # Unrelated failure (network, auth, permissions): not healable here.
            log_error(f"Push failed:\n{last_failure}")
            return last_failure

        if attempt == PUSH_RETRY_LIMIT:
            break

        fetch_cmd = ["git", "fetch", "origin", branch]
        fetch = _run_git(repo_root, "fetch", "origin", branch)
        if fetch.returncode != 0:
            log_error(
                "Push rejected and the recovery fetch also failed:\n"
                f"{GitMutationFailure.from_completed(fetch_cmd, repo_root, fetch)}\n"
                f"Rejected push attempt:\n{last_failure}"
            )
            return last_failure

        remote_ref = f"origin/{branch}"
        if _is_ancestor(repo_root, remote_ref, "HEAD"):
            # Our HEAD already contains everything on the remote: a plain
            # retry after the fetch refresh will fast-forward the remote.
            time.sleep(PUSH_RETRY_DELAY)
            continue
        if _is_ancestor(repo_root, "HEAD", remote_ref):
            # We are strictly behind: fast-forward our branch to the remote,
            # then retry the push. Safe on a clean tree only.
            dirty = _run_git(repo_root, "status", "--porcelain")
            if dirty.stdout.strip():
                log_warn(
                    f"Push rejected: local branch is behind origin/{branch} "
                    f"and the worktree is dirty. Manual step: cd {repo_root} "
                    f"&& git pull --ff-only && git push"
                )
                return last_failure
            merge_cmd = ["git", "merge", "--ff-only", remote_ref]
            merge = _run_git(repo_root, "merge", "--ff-only", remote_ref)
            if merge.returncode != 0:
                log_error(
                    "Fast-forward recovery failed:\n"
                    f"{GitMutationFailure.from_completed(merge_cmd, repo_root, merge)}\n"
                    f"Rejected push attempt:\n{last_failure}"
                )
                return last_failure
            time.sleep(PUSH_RETRY_DELAY)
            continue

        # True divergence. Only attempt healing on a clean tree, and never
        # rebase/autostash (space regulations forbid unowned stashes).
        dirty = _run_git(repo_root, "status", "--porcelain")
        if dirty.stdout.strip():
            log_warn(
                f"Push rejected: local and origin/{branch} have diverged and "
                f"the worktree is dirty. Manual step: cd {repo_root} && "
                f"git pull --ff-only, resolve, commit, then git push"
            )
            return last_failure
        log_warn(
            f"Push rejected: local and origin/{branch} have diverged. "
            f"Manual step: cd {repo_root} && git pull --ff-only, resolve, "
            f"commit, then git push"
        )
        return last_failure

    log_error(
        f"Push failed after {PUSH_RETRY_LIMIT} attempts "
        f"(commit is safe locally):\n{last_failure}\n"
        f"Retry: cd {repo_root} && git push"
    )
    assert last_failure is not None
    return last_failure


def is_commit_pushed(repo_root: str, branch: str, commit: str = "HEAD") -> bool:
    """Check that `commit` is contained in origin/<branch>.

    A successful `git push` updates the remote-tracking ref in the same
    command, so the local check is normally decisive. When the tracking
    ref is missing (e.g. a fresh clone pushing a new branch, or a
    single-branch clone whose fetch refspec doesn't map other branches),
    query the remote directly via `git ls-remote` so the verification
    does not depend on a tracking ref that may never be created (W-01).

    Args:
        repo_root: Path to git repository root
        branch: Branch name expected to carry the commit on origin
        commit: Commit-ish to verify (default: HEAD)

    Returns:
        True when commit is an ancestor of (or equal to) the remote ref
    """
    remote_ref = f"origin/{branch}"
    if _is_ancestor(repo_root, commit, remote_ref):
        return True
    # Tracking ref missing — query the remote directly. ls-remote works
    # without a local tracking ref and without depending on fetch refspec
    # configuration (single-branch clones).
    ls_cmd = ["git", "ls-remote", "origin", branch]
    ls = subprocess.run(
        ls_cmd,
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if ls.returncode != 0 or not ls.stdout.strip():
        return False
    remote_sha = ls.stdout.split()[0]
    # Check if commit is an ancestor of (or equal to) the remote SHA.
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, remote_sha],
        cwd=repo_root,
        capture_output=True,
    )
    return result.returncode == 0


def check_branch_merged(workspace_root: Path, plan_path: str) -> int:
    """Check that the feature branch has been merged to the integration branch.

    Reads Plan Worktree metadata to get the feature branch name,
    determines the integration branch, and runs
    git branch --merged to verify.

    Args:
        workspace_root: Workspace root path
        plan_path: Path to the Plan file

    Returns:
        0 if merged (or no worktree metadata), 1 if not merged or on error
    """
    from plan import get_plan_worktree, get_plan_project_path, get_plan_field

    wt_meta = get_plan_worktree(plan_path)
    if not wt_meta or not wt_meta.get("branch"):
        return 0

    feature_branch = wt_meta["branch"]

    # Determine repo root for git operations
    project_path = get_plan_project_path(plan_path)
    if project_path:
        repo_root = str(Path(workspace_root) / project_path)
    else:
        repo_root = str(workspace_root)

    # Determine integration branch
    integration_branch = "main"

    # Prefer Verification Commit SHA — works even if branch ref is deleted
    verification_commit = get_plan_field(plan_path, "Verification Commit")
    if verification_commit:
        try:
            result = subprocess.run(
                ["git", "merge-base", "--is-ancestor", verification_commit, integration_branch],
                cwd=repo_root,
                capture_output=True,
            )
            if result.returncode == 0:
                return 0
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
        # SHA not in ancestry — do not fail yet. Squash merge 的 feature tip
        # 永远不会成为 integration 祖先,继续内容级检测。

    # Content-based detection: integration tree == feature tree.
    # Squash merge 判据:main 上只有 feature 内容的副本提交,但 tree 与
    # feature tip 字节级一致。对 --no-ff / fast-forward 同样成立(祖先
    # 检测已提前返回),因此该判据对三种合并方式都安全。
    try:
        int_tree = subprocess.run(
            ["git", "rev-parse", f"{integration_branch}^{{tree}}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        feat_tree = subprocess.run(
            ["git", "rev-parse", f"{feature_branch}^{{tree}}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        if (
            int_tree.returncode == 0
            and feat_tree.returncode == 0
            and int_tree.stdout.strip()
            and int_tree.stdout.strip() == feat_tree.stdout.strip()
        ):
            return 0
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    # Changeset criterion: full-tree equality fails when the integration
    # branch advanced after the feature branched (parallel commits on main
    # make the trees differ even after a clean squash). Instead compare the
    # paths the feature actually changed against the integration branch.
    #
    # Two sub-criteria, tried per changed path:
    #   1. Byte-identical: `git diff --quiet integration feature -- path`.
    #      True when the path is unchanged in both branches.
    #   2. Blob-presence fallback: when the byte check fails (main evolved
    #      after the feature was squash-merged and later fixed the file), the
    #      feature blob may still have entered integration history. Resolve
    #      the feature blob with `git rev-parse <feature>:<path>` and ask
    #      `git log <integration> --find-object=<blob> --oneline -- <path>`.
    #      Non-empty output means the blob entered integration history, so the
    #      feature content is merged regardless of later main edits.
    #
    # Deletion boundary: if `git rev-parse <feature>:<path>` fails, the path is
    # absent in feature (deleted). Then `git cat-file -e <integration>:<path>`
    # decides: if integration also lacks the path, the deletion was absorbed by
    # the merge; if integration still has it, the deletion was not merged.
    #
    # Inherent false-positive boundary: if main independently evolves to a
    # byte-identical blob (same content = same object), git content addressing
    # cannot distinguish "introduced by merge" from "written independently".
    # This coincidence is accepted in practice (verify is gated by user
    # validation and the probability is negligible).
    try:
        base_res = subprocess.run(
            ["git", "merge-base", integration_branch, feature_branch],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        if base_res.returncode == 0 and base_res.stdout.strip():
            base_sha = base_res.stdout.strip()
            changed_res = subprocess.run(
                [
                    "git", "diff", "--name-only",
                    base_sha, feature_branch,
                ],
                cwd=repo_root,
                capture_output=True,
                text=True,
            )
            if changed_res.returncode == 0 and changed_res.stdout.strip():
                paths = [
                    p for p in changed_res.stdout.split("\n") if p.strip()
                ]
                all_present = True
                for p in paths:
                    check = subprocess.run(
                        [
                            "git", "diff", "--quiet",
                            integration_branch, feature_branch, "--", p,
                        ],
                        cwd=repo_root,
                        capture_output=True,
                        text=True,
                    )
                    if check.returncode == 0:
                        # Byte-identical: path merged.
                        continue
                    # Byte check failed: fall back to blob-presence.
                    blob_res = subprocess.run(
                        ["git", "rev-parse", f"{feature_branch}:{p}"],
                        cwd=repo_root,
                        capture_output=True,
                        text=True,
                    )
                    if blob_res.returncode == 0 and blob_res.stdout.strip():
                        # Path exists in feature: check blob entered history.
                        blob_sha = blob_res.stdout.strip()
                        log_res = subprocess.run(
                            [
                                "git", "log", integration_branch,
                                "--find-object=" + blob_sha,
                                "--oneline", "--", p,
                            ],
                            cwd=repo_root,
                            capture_output=True,
                            text=True,
                        )
                        if log_res.returncode == 0 and log_res.stdout.strip():
                            # Feature blob entered integration history.
                            continue
                        all_present = False
                        break
                    # Path absent in feature (deleted): check deletion absorbed.
                    cat_res = subprocess.run(
                        ["git", "cat-file", "-e", f"{integration_branch}:{p}"],
                        cwd=repo_root,
                        capture_output=True,
                        text=True,
                    )
                    if cat_res.returncode != 0:
                        # Integration also lacks the path: deletion absorbed.
                        continue
                    # Integration still has the path: deletion not merged.
                    all_present = False
                    break
                if all_present:
                    return 0
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    # L4: three-way merge-tree criterion. The most general content check.
    # `git merge-tree --write-tree <integration> <feature>` computes the
    # three-way merge of base + integration + feature. When every feature
    # change is already absorbed into the integration branch — regardless of
    # how it got there (squash, manual port, or parallel edits fused into a
    # new blob) — the merge result equals the integration tree itself:
    # there is nothing left to merge.
    #
    # This covers the case L3 blob-presence cannot: main evolved the same
    # file after the feature branched (parallel commit), the squash merge
    # fused both sides into a blob that never existed in either branch, so
    # the feature blob never entered integration history. Verified against
    # the real ellamaka squash merge (sidebar.tsx + bun.lock).
    #
    # Conflict boundary: when integration and feature edits conflict,
    # --write-tree exits non-zero and the criterion does not pass — the
    # merged check falls through to branch-ref detection below (conservative).
    try:
        mt_res = subprocess.run(
            ["git", "merge-tree", "--write-tree", integration_branch, feature_branch],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        int_res = subprocess.run(
            ["git", "rev-parse", f"{integration_branch}^{{tree}}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        if (
            mt_res.returncode == 0
            and int_res.returncode == 0
            and mt_res.stdout.strip()
            and mt_res.stdout.strip() == int_res.stdout.strip()
        ):
            return 0
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    # Run git branch --merged <integration> and check for feature branch
    try:
        result = subprocess.run(
            ["git", "branch", "--merged", integration_branch],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        log_error(
            f"Failed to check merge status for branch '{feature_branch}'"
        )
        return 1

    if result.returncode != 0:
        log_error(
            f"Failed to check merge status for branch '{feature_branch}'"
        )
        return 1

    # Parse merged branches: strip "* " / "+ " prefix, trim whitespace
    merged_branches = [
        b.strip().lstrip("*+ ") for b in result.stdout.strip().split("\n")
        if b.strip()
    ]

    if feature_branch in merged_branches:
        return 0

    # Branch not found in local merged list.
    # Fallback 1: check remote merged branches (branch may exist remotely)
    try:
        result2 = subprocess.run(
            ["git", "branch", "-r", "--merged", integration_branch],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        remote_branches = [
            b.strip() for b in result2.stdout.strip().split("\n") if b.strip()
        ]
        for rb in remote_branches:
            if rb.endswith(f"/{feature_branch}"):
                return 0
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    # Fallback 2: branch deleted everywhere, check if merge exists in history
    # Works for both FF merge (branch name in commit messages) and
    # non-FF merge ("Merge branch 'xxx'" commit)
    try:
        result3 = subprocess.run(
            ["git", "log", "--oneline", integration_branch,
             "--grep", feature_branch],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        if result3.stdout.strip():
            return 0
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    log_error(
        f"Feature branch '{feature_branch}' not yet merged to "
        f"{integration_branch}. Please merge first."
    )
    return 1
