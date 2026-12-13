#!/usr/bin/env python3
# test_git_semantics.py - TDD tests for repo-aware Git commit/push semantics
#
# Tests for Task 2 of phase2-worktree-git-lifecycle:
# - commit_paths / push_repo in lib/git.py
# - approve: repo-aware Plan commit
# - complete: same-repo merge commit vs different-repo separate commits
# - verify: Plan status=done committed to Plan's repo
# - archive: repo-aware git mv/commit/push

import shlex
import subprocess
import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from support.bootstrap import ensure_scripts_path
ensure_scripts_path()

from lib.git import (
    commit_paths, push_repo, commit_all, get_current_branch, is_repo_dirty,
    is_commit_in_remote,
)
from lib.plan_commit import commit_and_push_plan, RESULT_COMMIT_FAILED, RESULT_PUSH_FAILED
from lib.project import resolve_plan_location
from workflow import update_plan_status
from lib.worktree import write_worktree_context, resolve_active_plan, ResolveActivePlanError


# ============================================
# Git fixture helpers
# ============================================

def _git_init(path: Path, branch: str = "main") -> None:
    """Initialize a bare-ish git repo with an initial commit."""
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-b", branch, str(path)],
                   capture_output=True, check=True)
    subprocess.run(["git", "config", "user.email", "test@test.com"],
                   cwd=str(path), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "Test"],
                   cwd=str(path), capture_output=True, check=True)
    # Create an initial commit so HEAD exists
    readme = path / "README.md"
    readme.write_text("# test repo\n")
    subprocess.run(["git", "add", "README.md"], cwd=str(path),
                   capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(path),
                   capture_output=True, check=True)


def _install_failing_pre_commit_hook(repo: Path, message: str) -> None:
    """Install a pre-commit hook that aborts the commit with `message`.

    Real failure injection: git itself produces the non-zero exit code and
    the stderr text, so no mock output is involved.
    """
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(f"#!/bin/sh\necho {shlex.quote(message)} >&2\nexit 1\n")
    hook.chmod(0o755)


def _make_plan_file(plan_path: Path, status: str = "executing") -> Path:
    """Create a minimal Plan file with given status."""
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(
        f"# Test Plan\n\n## Metadata\n\n- **Status**: {status}\n"
        f"- **Type**: chore\n- **Target Project**: test-project\n"
    )
    return plan_path


def _get_commit_count(repo_path: Path) -> int:
    """Get number of commits in repo."""
    result = subprocess.run(
        ["git", "rev-list", "--count", "HEAD"],
        cwd=str(repo_path), capture_output=True, text=True,
    )
    return int(result.stdout.strip())


def _get_last_commit_files(repo_path: Path) -> list[str]:
    """Get files changed in last commit."""
    result = subprocess.run(
        ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"],
        cwd=str(repo_path), capture_output=True, text=True,
    )
    return [f for f in result.stdout.strip().split('\n') if f]


def _get_last_commit_message(repo_path: Path) -> str:
    """Get last commit message (subject line)."""
    result = subprocess.run(
        ["git", "log", "-1", "--format=%s"],
        cwd=str(repo_path), capture_output=True, text=True,
    )
    return result.stdout.strip()


# ============================================
# Test: commit_paths / push_repo (lib/git.py)
# ============================================

class TestCommitPaths:
    """Tests for commit_paths() in lib/git.py."""

    def test_commit_specific_paths(self, tmp_path):
        """commit_paths stages and commits only the specified paths."""
        repo = tmp_path / "repo"
        _git_init(repo)

        # Create two files
        (repo / "a.txt").write_text("aaa")
        (repo / "b.txt").write_text("bbb")

        # Stage and commit only a.txt
        result = commit_paths(str(repo), ["a.txt"], "test: add a")
        assert result is True

        # b.txt should not be in the commit
        files = _get_last_commit_files(repo)
        assert "a.txt" in files
        assert "b.txt" not in files

        # b.txt should still be uncommitted
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(repo), capture_output=True, text=True,
        )
        assert "b.txt" in status.stdout

    def test_commit_paths_empty_list(self, tmp_path):
        """commit_paths with empty paths returns True (no-op)."""
        repo = tmp_path / "repo"
        _git_init(repo)
        assert commit_paths(str(repo), [], "noop") is True

    def test_commit_paths_nothing_to_commit(self, tmp_path):
        """commit_paths returns True when nothing to commit."""
        repo = tmp_path / "repo"
        _git_init(repo)
        # Already committed init, no changes
        assert commit_paths(str(repo), ["README.md"], "noop") is True

    def test_does_not_sweep_unrelated_staged_entries(self, tmp_path):
        """Only the named paths enter the commit; a foreign staged file
        keeps its index state (B-05)."""
        repo = tmp_path / "repo"
        _git_init(repo)
        (repo / "plan.md").write_text("v1\n")
        (repo / "other.txt").write_text("v1\n")
        subprocess.run(["git", "add", "plan.md", "other.txt"], cwd=str(repo),
                       capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add both"], cwd=str(repo),
                       capture_output=True, check=True)

        # plan.md modified (to be committed); other.txt staged (foreign)
        (repo / "plan.md").write_text("v2\n")
        (repo / "other.txt").write_text("v2\n")
        subprocess.run(["git", "add", "other.txt"], cwd=str(repo),
                       capture_output=True, check=True)

        result = commit_paths(str(repo), ["plan.md"], "test: commit plan only")

        assert result is True
        files = _get_last_commit_files(repo)
        assert files == ["plan.md"]
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(repo), capture_output=True, text=True,
        ).stdout
        # The foreign staged file is untouched and still staged.
        assert "M  other.txt" in status


class TestFormalDeliveryGitHelpers:
    """Git helper surface used by the formal Delivery command layer."""

    def test_inspection_helpers_report_real_commit_relationships(self, tmp_path):
        from lib.git import (
            commit_exists,
            get_commit_subject,
            get_merge_base,
            is_ancestor,
        )

        repo = tmp_path / "repo"
        _git_init(repo)
        base = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(repo),
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        subprocess.run(
            ["git", "checkout", "-b", "work"], cwd=str(repo),
            capture_output=True, check=True,
        )
        (repo / "work.txt").write_text("work\n")
        subprocess.run(["git", "add", "work.txt"], cwd=str(repo), check=True)
        subprocess.run(
            ["git", "commit", "-m", "work subject"], cwd=str(repo),
            capture_output=True, check=True,
        )
        work_tip = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(repo),
            capture_output=True, text=True, check=True,
        ).stdout.strip()

        assert get_merge_base(str(repo), "main", "work") == base
        assert commit_exists(str(repo), work_tip) is True
        assert get_commit_subject(str(repo), work_tip) == "work subject"
        assert is_ancestor(str(repo), base, work_tip) is True
        assert is_ancestor(str(repo), work_tip, "main") is False

    def test_paths_have_changes_is_path_scoped(self, tmp_path):
        from lib.git import GitMutationFailure, paths_have_changes

        repo = tmp_path / "repo"
        _git_init(repo)
        (repo / "tracked.txt").write_text("v1\n")
        (repo / "other.txt").write_text("v1\n")
        subprocess.run(
            ["git", "add", "tracked.txt", "other.txt"], cwd=str(repo), check=True
        )
        subprocess.run(
            ["git", "commit", "-m", "add files"], cwd=str(repo),
            capture_output=True, check=True,
        )
        (repo / "other.txt").write_text("v2\n")
        assert paths_have_changes(str(repo), ["tracked.txt"]) is False
        (repo / "tracked.txt").write_text("v2\n")
        assert paths_have_changes(str(repo), ["tracked.txt"]) is True

        # A failed status query is not the same as a clean path set. Corrupt
        # the real index so git itself supplies the failure diagnostics.
        index = repo / ".git" / "index"
        index.write_bytes(b"not-a-git-index\n")
        failure = paths_have_changes(str(repo), ["tracked.txt"])
        assert isinstance(failure, GitMutationFailure)
        assert failure.command[:3] == ["git", "status", "--porcelain"]
        assert failure.cwd == str(repo)
        assert failure.exit_code != 0
        assert (failure.stderr or failure.stdout).strip()


class TestCommitPathsFailureDiagnostics:
    """commit_paths failures retain command, cwd, exit code, stdout/stderr."""

    def test_add_failure_returns_diagnostics(self, tmp_path):
        """git add non-zero: the failure carries the add command's diagnostics."""
        repo = tmp_path / "repo"
        _git_init(repo)

        failure = commit_paths(str(repo), ["missing.txt"], "test: add missing file")

        # Falsy: legacy `if not commit_paths(...)` callers keep failing.
        assert not failure
        assert failure.command[0] == "git"
        assert "add" in failure.command
        assert "missing.txt" in failure.command
        assert failure.cwd == str(repo)
        assert failure.exit_code != 0
        assert "pathspec" in failure.stderr
        assert "missing.txt" in failure.stderr

    def test_commit_failure_returns_diagnostics(self, tmp_path):
        """git commit non-zero (failing hook): diagnostics survive, not bare False."""
        repo = tmp_path / "repo"
        _git_init(repo)
        (repo / "hooked.txt").write_text("change\n")
        _install_failing_pre_commit_hook(repo, "injected pre-commit failure")

        failure = commit_paths(
            str(repo), ["hooked.txt"], "test: commit with failing hook",
        )

        assert not failure
        assert failure.command[0] == "git"
        assert "commit" in failure.command
        assert failure.cwd == str(repo)
        assert failure.exit_code != 0
        assert "injected pre-commit failure" in failure.stderr
        # Hook output is routed to git stderr; raw stdout is still captured.
        assert failure.stdout == ""


class TestPushRepo:
    """Tests for push_repo() in lib/git.py."""

    def test_push_repo_no_remote_returns_diagnostics(self, tmp_path):
        """push failure returns a structured failure with command/cwd/exit/
        stderr, not a bare False (B-04)."""
        repo = tmp_path / "repo"
        _git_init(repo)
        # No remote configured — push fails with real git diagnostics
        failure = push_repo(str(repo), "main")

        assert not failure
        assert failure.command[:3] == ["git", "push", "origin"]
        assert failure.cwd == str(repo)
        assert failure.exit_code != 0
        assert (failure.stderr or failure.stdout).strip()

    def test_push_repo_no_branch_returns_diagnostics(self, tmp_path):
        """push_repo with None branch and no current branch returns a
        structured failure naming the detached HEAD cause."""
        repo = tmp_path / "repo"
        _git_init(repo)
        # Detach HEAD to simulate no branch
        subprocess.run(["git", "checkout", "--detach", "HEAD"],
                       cwd=str(repo), capture_output=True)
        failure = push_repo(str(repo))

        assert not failure
        assert "branch" in (failure.stderr + failure.stdout).lower()


class TestIsCommitInRemote:
    """is_commit_in_remote must not trust a stale tracking ref when the
    fetch that should refresh it failed (B-04)."""

    def test_fetch_failure_reported_not_confirmed(self, tmp_path, capsys):
        repo = tmp_path / "repo"
        _git_init(repo)
        origin = tmp_path / "origin.git"
        subprocess.run(["git", "init", "--bare", "-b", "main", str(origin)],
                       capture_output=True, check=True)
        subprocess.run(["git", "remote", "add", "origin", str(origin)],
                       cwd=str(repo), capture_output=True, check=True)
        subprocess.run(["git", "push", "-u", "origin", "main"],
                       cwd=str(repo), capture_output=True, check=True)
        # Remote becomes unreachable: the stale origin/main still contains
        # HEAD, but fetch can no longer confirm it.
        subprocess.run(
            ["git", "remote", "set-url", "origin", str(tmp_path / "gone.git")],
            cwd=str(repo), capture_output=True, check=True,
        )

        assert is_commit_in_remote(str(repo), "origin", "main") is False
        out, err = capsys.readouterr()
        assert "fetch" in (out + err)


class TestPlanCommitFailureDiagnostics:
    """commit_and_push_plan surfaces the underlying Git diagnostics on failure."""

    def test_commit_failure_message_carries_diagnostics(self, tmp_path, capsys):
        """A failed Plan commit logs the git command, cwd, exit code and stderr
        instead of a bare 'Commit failed'."""
        repo = tmp_path / "projects" / "myproject"
        _git_init(repo)
        plans_dir = repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="executing")
        subprocess.run(["git", "add", "."], cwd=str(repo),
                       capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add plan"], cwd=str(repo),
                       capture_output=True, check=True)

        # Dirty the Plan so commit_and_push_plan attempts a commit.
        plan_file.write_text(plan_file.read_text() + "\n- **PR**: none\n")
        _install_failing_pre_commit_hook(repo, "injected pre-commit failure")

        result = commit_and_push_plan(str(plan_file), None, tmp_path)

        assert result == RESULT_COMMIT_FAILED
        stderr = capsys.readouterr().err
        assert "injected pre-commit failure" in stderr  # raw git stderr
        assert "git commit" in stderr                    # failing command
        assert str(repo) in stderr                       # cwd
        assert "exit code" in stderr                     # exit code retained

    def test_push_failure_message_carries_diagnostics(self, tmp_path, capsys):
        """A failed Plan push logs the push command, cwd, exit code and raw
        stderr — the warn-and-continue policy stays, the diagnostics do not
        shrink (B-04)."""
        repo = tmp_path / "projects" / "myproject"
        _git_init(repo)
        plans_dir = repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="executing")
        subprocess.run(["git", "add", "."], cwd=str(repo),
                       capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add plan"], cwd=str(repo),
                       capture_output=True, check=True)

        # Origin path exists but is not a git repository: fetch and push both
        # fail with real git diagnostics.
        subprocess.run(
            ["git", "remote", "add", "origin", str(tmp_path / "not-a-repo.git")],
            cwd=str(repo), capture_output=True, check=True,
        )
        # Dirty the Plan so the commit step runs first and succeeds.
        plan_file.write_text(plan_file.read_text() + "\n- **PR**: none\n")

        result = commit_and_push_plan(str(plan_file), None, tmp_path)

        assert result == RESULT_PUSH_FAILED
        stderr = capsys.readouterr().err
        assert "command: git push" in stderr
        assert str(repo) in stderr
        assert "exit code" in stderr


# ============================================
# Test: approve _commit_and_push_plan (repo-aware)
# ============================================

class TestApproveRepoAware:
    """Tests that approve commits Plan to Plan's repo, not workspace_root."""

    def test_commit_plan_to_project_repo(self, tmp_path):
        """Plan file is committed to the project repo it belongs to."""
        # Create a project repo with plans dir
        project_repo = tmp_path / "projects" / "myproject"
        _git_init(project_repo)
        plans_dir = project_repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)

        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="planning")

        # Add and commit plan file first (so it's tracked)
        subprocess.run(["git", "add", "docs/plans/test-plan.md"],
                       cwd=str(project_repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "add plan"],
                       cwd=str(project_repo), capture_output=True)

        # Now update status (simulating approve's status transition planning -> executing)
        update_plan_status(str(plan_file), "executing")

        # Resolve plan location
        plan_location = resolve_plan_location(plan_file, tmp_path)

        # Commit using commit_paths in Plan's repo
        commit_paths(
            str(plan_location.repo_root),
            [plan_location.repo_relative_path],
            "docs(plan): approve plan test-plan",
        )

        # Verify commit is in project repo, not workspace root
        files = _get_last_commit_files(project_repo)
        assert "docs/plans/test-plan.md" in files
        msg = _get_last_commit_message(project_repo)
        assert "approve plan" in msg


# ============================================
# Test: complete same-repo merge commit
# ============================================

class TestCompleteSameRepo:
    """Tests for same-repo complete: single commit with code + Plan status."""

    def test_same_repo_single_commit(self, tmp_path):
        """Code + Plan status=verifying in one commit when same repo."""
        repo = tmp_path / "projects" / "myproject"
        _git_init(repo)

        # Create plan dir and plan file
        plans_dir = repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="executing")

        # Track the plan file
        subprocess.run(["git", "add", "docs/plans/test-plan.md"],
                       cwd=str(repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "add plan"],
                       cwd=str(repo), capture_output=True)

        initial_commits = _get_commit_count(repo)

        # Simulate: code changes
        (repo / "src").mkdir()
        (repo / "src" / "main.py").write_text("print('hello')")

        # Simulate: update Plan status to verifying
        update_plan_status(str(plan_file), "verifying")

        # Same-repo merge commit: commit_all
        commit_all(str(repo), "feat: implement feature")

        # Should be exactly one new commit
        assert _get_commit_count(repo) == initial_commits + 1

        # The commit should contain BOTH code and Plan file
        files = _get_last_commit_files(repo)
        assert "src/main.py" in files
        assert "docs/plans/test-plan.md" in files

        # Plan file should have verifying status
        assert "verifying" in plan_file.read_text()


class TestCompleteDifferentRepo:
    """Tests for different-repo complete: separate commits in each repo."""

    def test_different_repo_separate_commits(self, tmp_path):
        """Code in project repo, Plan status in Plan repo."""
        # Plan repo (e.g., .wopal)
        plan_repo = tmp_path / "plan-repo"
        _git_init(plan_repo)
        plans_dir = plan_repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="executing")
        subprocess.run(["git", "add", "."], cwd=str(plan_repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "init plan"],
                       cwd=str(plan_repo), capture_output=True)

        # Code repo
        code_repo = tmp_path / "projects" / "myproject"
        _git_init(code_repo)
        (code_repo / "src").mkdir()
        (code_repo / "src" / "main.py").write_text("print('hello')")
        subprocess.run(["git", "add", "."], cwd=str(code_repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "init code"],
                       cwd=str(code_repo), capture_output=True)

        plan_initial = _get_commit_count(plan_repo)
        code_initial = _get_commit_count(code_repo)

        # Step 1: Commit code in code repo
        (code_repo / "src" / "main.py").write_text("print('updated')")
        commit_all(str(code_repo), "feat: update code")

        # Step 2: Update Plan status + commit in plan repo
        update_plan_status(str(plan_file), "verifying")
        plan_location = resolve_plan_location(plan_file, tmp_path)
        commit_paths(
            str(plan_location.repo_root),
            [plan_location.repo_relative_path],
            "docs(plan): complete plan test-plan",
        )

        # Code repo has one new commit
        assert _get_commit_count(code_repo) == code_initial + 1
        code_files = _get_last_commit_files(code_repo)
        assert "src/main.py" in code_files

        # Plan repo has one new commit
        assert _get_commit_count(plan_repo) == plan_initial + 1
        plan_files = _get_last_commit_files(plan_repo)
        assert "docs/plans/test-plan.md" in plan_files


# ============================================
# Test: verify commits done status to Plan's repo
# ============================================

class TestVerifyRepoAware:
    """Tests that verify commits Plan status=done to Plan's repo (D-05)."""

    def test_done_status_committed_to_plan_repo(self, tmp_path):
        """Plan status=done is committed to the repo where Plan lives."""
        repo = tmp_path / "projects" / "myproject"
        _git_init(repo)
        plans_dir = repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="verifying")

        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "init plan"],
                       cwd=str(repo), capture_output=True)

        initial_commits = _get_commit_count(repo)

        # Update status to done (simulating verify --confirm)
        update_plan_status(str(plan_file), "done")

        # Resolve and commit
        plan_location = resolve_plan_location(plan_file, tmp_path)
        commit_paths(
            str(plan_location.repo_root),
            [plan_location.repo_relative_path],
            "docs(plan): verify plan test-plan",
        )

        # One new commit in Plan's repo
        assert _get_commit_count(repo) == initial_commits + 1

        # Commit contains Plan file
        files = _get_last_commit_files(repo)
        assert "docs/plans/test-plan.md" in files

        # Plan status is done
        assert "done" in plan_file.read_text()


# ============================================
# Test: archive repo-aware git mv/commit
# ============================================

class TestArchiveRepoAware:
    """Tests that archive performs git mv/commit in Plan's repo (D-06)."""

    def test_archive_git_mv_in_plan_repo(self, tmp_path):
        """git mv and commit happen in Plan's repo, not workspace."""
        repo = tmp_path / "projects" / "myproject"
        _git_init(repo)
        plans_dir = repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="done")

        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "init plan"],
                       cwd=str(repo), capture_output=True)

        initial_commits = _get_commit_count(repo)

        # Resolve Plan location
        plan_location = resolve_plan_location(plan_file, tmp_path)
        repo_root = str(plan_location.repo_root)

        # Simulate archive: git mv
        done_dir = plans_dir / "done"
        done_dir.mkdir(parents=True)
        archive_date = date.today().strftime("%Y%m%d")
        archived_name = f"{archive_date}-test-plan.md"
        archived_file = done_dir / archived_name

        plan_rel = str(plan_file.relative_to(repo))
        archived_rel = str(archived_file.relative_to(repo))

        subprocess.run(
            ["git", "mv", plan_rel, archived_rel],
            cwd=repo_root, capture_output=True, check=True,
        )

        # Commit in Plan's repo
        commit_paths(repo_root, [archived_rel], "chore: archive plan test-plan")

        # One new commit in the project repo
        assert _get_commit_count(repo) == initial_commits + 1

        # Commit should show rename
        files = _get_last_commit_files(repo)
        assert any("test-plan.md" in f for f in files)

        # Original file should be gone
        assert not plan_file.exists()
        # Archived file should exist
        assert archived_file.exists()


# ============================================
# Regression tests for rook blockers B-01/B-02/B-03
# ============================================

class TestB01WorktreePathConsistency:
    """B-01 regression: approve must write actual worktree path, not a reconstructed one."""

    def test_standard_worktree_path_uses_slug_not_raw_branch(self, tmp_path):
        """When branch contains '/', create_worktree replaces '/' with '-'.
        WorktreeContext.path must record the actual path, not a raw branch guess."""
        from lib.worktree import create_worktree

        project_dir = tmp_path / "projects" / "gesp"
        _git_init(project_dir)
        # Create an initial commit so worktree add works
        subprocess.run(["git", "commit", "--allow-empty", "-m", "init"],
                       cwd=str(project_dir), capture_output=True)

        worktree_base = tmp_path / ".worktrees"
        worktree_base.mkdir()

        # Branch with slash
        branch = "issue/42-feature"
        actual_path = create_worktree(project_dir, branch, worktree_base)

        # The actual worktree dir uses slug: "issue-42-feature" (dir = branch)
        assert actual_path.exists()
        assert actual_path.name == "issue-42-feature"

        # The wrong path (what the old code produced) would be:
        wrong_path = worktree_base / f"gesp-{branch}"
        assert wrong_path != actual_path
        assert not wrong_path.exists()


class TestB02AbsolutePathResolution:
    """B-02 regression: verify-switch must handle absolute paths in WorktreeContext.

    After the verify-switch refactor, _switch_standard uses _resolve_wt_path to
    determine the actual worktree path for removal. The guard test now validates
    _resolve_wt_path directly.
    """

    def test_absolute_path_not_concatenated(self, tmp_path):
        """If WorktreeContext.path is absolute, _resolve_wt_path returns it as-is."""
        from commands.verify_switch import _resolve_wt_path

        ws_root = tmp_path / "workspace"

        # Absolute path: must NOT be prepended with workspace_root
        abs_path = Path("/absolute/path/to/worktree")
        result = _resolve_wt_path(abs_path, ws_root)
        assert result == abs_path
        assert str(result).startswith("/absolute/")

        # Relative path: must be resolved relative to workspace_root
        rel_path = Path(".worktrees/project-issue-1")
        result = _resolve_wt_path(rel_path, ws_root)
        assert result == ws_root / ".worktrees" / "project-issue-1"


class TestB03SameRepoWorktreeDetection:
    """B-03 regression: same-repo detection via git common dir, not working dir path."""

    def test_worktree_detected_as_same_repo(self, tmp_path):
        """A worktree and its main working tree share the same git repo.
        get_common_git_dir must return the same value for both."""
        from lib.git import get_common_git_dir

        main_repo = tmp_path / "main-repo"
        _git_init(main_repo)
        subprocess.run(["git", "commit", "--allow-empty", "-m", "init"],
                       cwd=str(main_repo), capture_output=True)

        # Create a worktree
        subprocess.run(
            ["git", "branch", "feature-test", "HEAD"],
            cwd=str(main_repo), capture_output=True,
        )
        wt_path = tmp_path / "worktree-checkout"
        subprocess.run(
            ["git", "worktree", "add", str(wt_path), "feature-test"],
            cwd=str(main_repo), capture_output=True, check=True,
        )

        main_git_dir = get_common_git_dir(str(main_repo))
        wt_git_dir = get_common_git_dir(str(wt_path))

        assert main_git_dir, "Should resolve common git dir for main repo"
        assert wt_git_dir, "Should resolve common git dir for worktree"
        assert main_git_dir == wt_git_dir, "Worktree and main repo share the same git identity"

    def test_different_repos_have_different_git_dirs(self, tmp_path):
        """Two unrelated repos must have different common git dirs."""
        from lib.git import get_common_git_dir

        repo_a = tmp_path / "repo-a"
        repo_b = tmp_path / "repo-b"
        _git_init(repo_a)
        _git_init(repo_b)

        assert get_common_git_dir(str(repo_a)) != get_common_git_dir(str(repo_b))


# ============================================
# Test: approve commits Plan before creating worktree (Task 3)
# ============================================

class TestApprovePlanFirstCommit:
    """Tests that approve commits Plan (executing + Worktree metadata) to
    integration branch BEFORE creating the worktree."""

    def test_plan_committed_before_worktree_creation(self, tmp_path):
        """Integration branch has executing+Worktree commit before worktree exists."""
        # Set up project repo with a Plan
        project_repo = tmp_path / "projects" / "myproject"
        _git_init(project_repo)
        plans_dir = project_repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="planning")

        # Track the plan
        subprocess.run(["git", "add", "."], cwd=str(project_repo),
                       capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add plan"],
                       cwd=str(project_repo), capture_output=True, check=True)

        initial_commits = _get_commit_count(project_repo)

        # Step 1: Write Worktree metadata into Plan
        branch = "issue-42-slug"
        wt_rel_path = ".worktrees/myproject-issue-42-slug"
        write_worktree_context(str(plan_file), branch, wt_rel_path)

        # Step 2: Update status to executing
        update_plan_status(str(plan_file), "executing")

        # Step 3: Commit Plan-only baseline on integration branch
        plan_location = resolve_plan_location(plan_file, tmp_path)
        commit_paths(
            str(plan_location.repo_root),
            [plan_location.repo_relative_path],
            "docs(plan): approve plan #42",
        )

        # At this point, integration branch has exactly one new commit
        assert _get_commit_count(project_repo) == initial_commits + 1
        commit_files = _get_last_commit_files(project_repo)
        assert "docs/plans/test-plan.md" in commit_files

        # Plan content now has executing status and Worktree metadata
        content = plan_file.read_text()
        assert "executing" in content
        assert "branch: issue-42-slug" in content

        # Step 4: Create worktree AFTER the Plan commit
        worktree_base = tmp_path / ".worktrees"
        worktree_base.mkdir()
        from lib.worktree import create_worktree
        wt_path = create_worktree(project_repo, branch, worktree_base)
        assert wt_path.exists()

        # Worktree Plan copy should inherit the committed baseline
        wt_plan = wt_path / "docs" / "plans" / "test-plan.md"
        assert wt_plan.exists()
        wt_content = wt_plan.read_text()
        assert "executing" in wt_content
        assert "branch: issue-42-slug" in wt_content


# ============================================
# Test: complete is Plan-only with dirty tree guard (Task 3)
# ============================================

class TestCompletePlanOnlyCommit:
    """Tests that complete only commits the active Plan file.
    Dirty implementation tree blocks the command."""

    def test_dirty_tree_blocks_complete(self, tmp_path):
        """Uncommitted code changes cause complete to error out."""
        repo = tmp_path / "projects" / "myproject"
        _git_init(repo)

        # Create Plan with Worktree metadata (simulating post-approve state)
        plans_dir = repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="executing")

        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add plan"],
                       cwd=str(repo), capture_output=True, check=True)

        # Create feature branch + worktree
        branch = "issue-42-slug"
        worktree_base = tmp_path / ".worktrees"
        worktree_base.mkdir()
        from lib.worktree import create_worktree
        wt_path = create_worktree(repo, branch, worktree_base)

        # Write Worktree metadata to Plan
        wt_rel = str(wt_path.relative_to(tmp_path))
        write_worktree_context(str(plan_file), branch, wt_rel)

        # Commit the metadata update
        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add worktree meta"],
                       cwd=str(repo), capture_output=True, check=True)

        # Add dirty code in worktree
        (wt_path / "dirty_code.py").write_text("# uncommitted")

        # Resolve active plan (should point to worktree copy)
        active = resolve_active_plan(str(plan_file), "complete", tmp_path)
        assert active.branch_context == "feature"
        assert str(wt_path) in str(active.active_plan_path)

        # Dirty check on the worktree repo should detect changes
        # (worktree shares the same git repo, so check via the worktree path)
        assert is_repo_dirty(str(wt_path)) is True

    def test_clean_tree_produces_plan_only_commit(self, tmp_path):
        """Clean implementation tree: only Plan file is committed."""
        repo = tmp_path / "projects" / "myproject"
        _git_init(repo)

        plans_dir = repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="executing")

        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add plan"],
                       cwd=str(repo), capture_output=True, check=True)

        # Create feature branch + worktree
        branch = "issue-42-slug"
        worktree_base = tmp_path / ".worktrees"
        worktree_base.mkdir()
        from lib.worktree import create_worktree
        wt_path = create_worktree(repo, branch, worktree_base)

        # Write Worktree metadata and commit
        wt_rel = str(wt_path.relative_to(tmp_path))
        write_worktree_context(str(plan_file), branch, wt_rel)
        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add worktree meta"],
                       cwd=str(repo), capture_output=True, check=True)

        # Worktree is clean — no extra code changes

        # Resolve active plan in worktree
        active = resolve_active_plan(str(plan_file), "complete", tmp_path)
        assert active.branch_context == "feature"
        assert is_repo_dirty(str(wt_path)) is False

        # Update status to verifying on the active plan
        update_plan_status(str(active.active_plan_path), "verifying")

        # Plan-only commit: only the active Plan file
        commit_paths(
            str(active.commit_repo_root),
            [active.repo_relative_plan_path],
            "docs(plan): complete plan #42",
        )

        # The commit should only contain the Plan file
        files = _get_last_commit_files(active.commit_repo_root)
        has_plan = any("test-plan.md" in f for f in files)
        has_code = any(f.endswith(".py") and "test-plan" not in f for f in files)
        assert has_plan, f"Plan file should be in commit, got: {files}"
        assert not has_code, f"No code files in Plan-only commit, got: {files}"

    def test_no_worktree_plan_only_commit_on_integration(self, tmp_path):
        """Without worktree, complete commits Plan-only on integration branch."""
        repo = tmp_path / "projects" / "myproject"
        _git_init(repo)

        plans_dir = repo / "docs" / "plans"
        plans_dir.mkdir(parents=True)
        plan_file = plans_dir / "test-plan.md"
        _make_plan_file(plan_file, status="executing")

        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "add plan"],
                       cwd=str(repo), capture_output=True, check=True)

        initial_commits = _get_commit_count(repo)

        # No worktree — resolve returns integration branch
        active = resolve_active_plan(str(plan_file), "complete", tmp_path)
        assert active.branch_context == "integration"
        assert active.active_plan_path == plan_file

        # Clean tree check
        assert is_repo_dirty(str(repo)) is False

        # Update + commit Plan-only
        update_plan_status(str(active.active_plan_path), "verifying")
        commit_paths(
            str(active.commit_repo_root),
            [active.repo_relative_plan_path],
            "docs(plan): complete plan test-plan",
        )

        # One new commit, only Plan file
        assert _get_commit_count(repo) == initial_commits + 1
        files = _get_last_commit_files(repo)
        assert "docs/plans/test-plan.md" in files


# -- get_staged_paths tests ---------------------------------------------------


class TestGetStagedPaths:
    """Only index entries can ride a commit that runs without a pathspec."""

    def test_unstaged_edit_and_untracked_file_stay_invisible(self, tmp_path):
        from lib.git import get_staged_paths

        repo = tmp_path / "repo"
        _git_init(repo)
        (repo / "README.md").write_text("# edited\n")
        (repo / "untracked.md").write_text("new\n")

        assert get_staged_paths(str(repo)) == []

    def test_staged_path_is_reported(self, tmp_path):
        from lib.git import get_staged_paths

        repo = tmp_path / "repo"
        _git_init(repo)
        (repo / "staged.md").write_text("staged\n")
        subprocess.run(["git", "add", "staged.md"], cwd=str(repo), check=True)

        assert get_staged_paths(str(repo)) == ["staged.md"]

    def test_staged_deletion_is_reported(self, tmp_path):
        from lib.git import get_staged_paths

        repo = tmp_path / "repo"
        _git_init(repo)
        subprocess.run(["git", "rm", "README.md"], cwd=str(repo), check=True)

        assert get_staged_paths(str(repo)) == ["README.md"]

    def test_unreadable_repository_fails_closed(self, tmp_path):
        from lib.git import get_staged_paths

        not_a_repo = tmp_path / "plain"
        not_a_repo.mkdir()

        with pytest.raises(RuntimeError, match="Cannot read staged paths"):
            get_staged_paths(str(not_a_repo))


# -- is_repo_dirty ignore_paths tests -----------------------------------------


class TestIsRepoDirtyIgnorePath:
    """is_repo_dirty with ignore_paths: Plan file dirty should not count as dirty."""

    def test_ignore_plan_returns_clean_when_only_plan_dirty(self, tmp_path):
        """Plan dirty + ignore Plan → is_repo_dirty returns False."""
        repo = tmp_path / "repo"
        _git_init(repo)
        plan = _make_plan_file(repo / "docs" / "plans" / "test-plan.md")

        # Commit the plan first so repo is clean
        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "add plan"], cwd=str(repo), capture_output=True)

        # Now modify the plan (simulating AC checkbox marks)
        plan.write_text(plan.read_text() + "\n- [x] AC #1\n")

        # Without ignore: dirty
        assert is_repo_dirty(str(repo)) is True

        # With ignore: clean (Plan dirty is legal)
        assert is_repo_dirty(str(repo), ignore_paths=[str(plan)]) is False

    def test_ignore_plan_still_returns_dirty_when_impl_dirty(self, tmp_path):
        """Plan dirty + implementation dirty + ignore Plan → still dirty."""
        repo = tmp_path / "repo"
        _git_init(repo)
        plan = _make_plan_file(repo / "docs" / "plans" / "test-plan.md")
        impl = repo / "scripts" / "foo.py"
        impl.parent.mkdir(parents=True, exist_ok=True)
        impl.write_text("print('hello')\n")

        # Commit both
        subprocess.run(["git", "add", "."], cwd=str(repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "initial"], cwd=str(repo), capture_output=True)

        # Modify both
        plan.write_text(plan.read_text() + "\n- [x] AC #1\n")
        impl.write_text("print('changed')\n")

        # Without ignore: dirty
        assert is_repo_dirty(str(repo)) is True

        # With ignore plan: still dirty (implementation not ignored)
        assert is_repo_dirty(str(repo), ignore_paths=[str(plan)]) is True

    def test_no_ignore_paths_unchanged_behavior(self, tmp_path):
        """is_repo_dirty without ignore_paths behaves same as before."""
        repo = tmp_path / "repo"
        _git_init(repo)
        f = repo / "README.md"
        f.write_text("# changed\n")

        assert is_repo_dirty(str(repo)) is True
        # Default None also works
        assert is_repo_dirty(str(repo), ignore_paths=None) is True


# ============================================
# check_branch_merged tests
# ============================================

PLAN_STANDARD = """\
- **Status**: verifying
- **Type**: feature
- **Target Project**: gesp
- **Project Type**: standard
- **Project Path**: projects/gesp
- **Issue**: #42
- **Worktree**:
  - enabled: true
  - branch: feature/test-1-slug
  - path: .worktrees/gesp-issue-1-slug
  - repo_root: /workspace/projects/gesp
  - base_branch: main
  - merge_target: main
  - verify_mode: direct
  - cleanup_policy: archive
"""

PLAN_NO_WORKTREE = """\
- **Status**: verifying
- **Type**: feature
- **Target Project**: gesp
- **Project Type**: standard
- **Project Path**: projects/gesp
- **Issue**: #42
"""


def _write_plan_file(tmp_path, content: str, name: str = "42-feature-test.md") -> Path:
    """Write a Plan file with given content and return its path."""
    plan_dir = tmp_path / "plans"
    plan_dir.mkdir(parents=True, exist_ok=True)
    plan_file = plan_dir / name
    plan_file.write_text(content)
    return plan_file


class TestCheckBranchMerged:
    """Behavior: given Plan worktree metadata and repository state,
    check_branch_merged decides merged (0) or not merged (1).

    Scenarios are tabulated (R3): one row per distinct git state, one
    assertion per row (the result). The fake git runner is shared across
    all rows (R4); mock outputs stand in for recorded git responses and
    each row documents the repository state it represents.
    """

    _BASE = {
        "ancestor": False,
        "integration": "main",
        "integration_tree": "tree-main\n",
        "feature_tree": "tree-feature\n",
        "changed_paths": "",
        "byte_identical": False,
        "blob_present": True,
        "blob_log": "",
        "merge_tree": "tree-merged\n",
        "local_merged": "  main\n",
        "remote_merged": "",
        "grep_log": "",
        "integration_has_path": False,
        "current_branch": "main\n",
        "feature_branch": "feature/test-1-slug",
        "plan_extra": "",
    }

    def _fake_git_run(self, s):
        def fake_run(cmd, *args, **kwargs):
            if cmd[0] != "git":
                return MagicMock(returncode=0, stdout="")
            c1 = cmd[1]
            if c1 == "merge-tree":
                return MagicMock(returncode=0, stdout=s["merge_tree"])
            if c1 == "branch":
                if "--show-current" in cmd:
                    return MagicMock(returncode=0, stdout=s["current_branch"])
                if "--merged" in cmd and "-r" not in cmd:
                    return MagicMock(returncode=0, stdout=s["local_merged"])
                if "-r" in cmd:
                    return MagicMock(returncode=0, stdout=s["remote_merged"])
                return MagicMock(returncode=0, stdout="")
            if "rev-parse" in cmd and any("^{tree}" in c for c in cmd):
                if any(s["feature_branch"] in c for c in cmd):
                    return MagicMock(returncode=0, stdout=s["feature_tree"])
                return MagicMock(returncode=0, stdout=s["integration_tree"])
            if c1 == "merge-base":
                if "--is-ancestor" in cmd:
                    return MagicMock(
                        returncode=0 if s["ancestor"] else 1, stdout=""
                    )
                return MagicMock(returncode=0, stdout="base-sha\n")
            if c1 == "diff":
                if "--name-only" in cmd:
                    return MagicMock(returncode=0, stdout=s["changed_paths"])
                if "--quiet" in cmd:
                    return MagicMock(
                        returncode=0 if s["byte_identical"] else 1, stdout=""
                    )
                return MagicMock(returncode=0, stdout="")
            if c1 == "rev-parse" and any(":" in c for c in cmd):
                if s["blob_present"]:
                    return MagicMock(returncode=0, stdout="blob-sha\n")
                return MagicMock(returncode=1, stdout="")
            if c1 == "log":
                if any("--find-object" in a for a in cmd):
                    return MagicMock(returncode=0, stdout=s["blob_log"])
                return MagicMock(returncode=0, stdout=s["grep_log"])
            if c1 == "cat-file" and "-e" in cmd:
                return MagicMock(
                    returncode=0 if s["integration_has_path"] else 1, stdout=""
                )
            return MagicMock(returncode=0, stdout="")

        return fake_run

    def _run(self, tmp_path, plan_content, overrides, expect_log=False):
        from lib.git import check_branch_merged

        s = {**self._BASE, **overrides}
        plan_path = _write_plan_file(tmp_path, plan_content + s["plan_extra"])
        proj_dir = tmp_path / "projects" / "gesp"
        proj_dir.mkdir(parents=True)
        (proj_dir / ".git").mkdir()
        if expect_log:
            with patch("lib.git.log_error") as mock_log:
                with patch("lib.git.subprocess.run", side_effect=self._fake_git_run(s)):
                    result = check_branch_merged(tmp_path, str(plan_path))
                return result, mock_log
        with patch("lib.git.subprocess.run", side_effect=self._fake_git_run(s)):
            return check_branch_merged(tmp_path, str(plan_path))

    MERGED_ROWS = [
        # L1: Verification Commit is an ancestor of the integration branch
        ("verification commit ancestor", {
            "ancestor": True,
            "plan_extra": "- **Verification Commit**: abc123def\n",
        }),
        # L2: integration tree == feature tree (squash without parallel edits)
        ("tree equality", {
            "feature_tree": "tree-same\n",
            "integration_tree": "tree-same\n",
        }),
        # L3: every changed path byte-identical between integration and feature
        ("changeset byte-identical", {
            "changed_paths": "src/foo.ts\n",
            "byte_identical": True,
        }),
        # L3: changed file evolved on main later, feature blob entered history
        ("changeset blob in history", {
            "changed_paths": "src/foo.ts\n",
            "blob_log": "abc123 squash merge\n",
        }),
        # L3: feature deleted a file and integration lacks it too
        ("deletion absorbed", {
            "changed_paths": "src/removed.ts\n",
            "blob_present": False,
            "integration_has_path": False,
        }),
        # L4: three-way merge-tree of integration + feature == integration tree
        # (parallel main edits fused with feature into a new blob)
        ("merge-tree equals integration tree", {
            "merge_tree": "tree-main\n",
        }),
        # L5: feature listed in git branch --merged
        ("local branch merged", {
            "local_merged": "  main\n* feature/test-1-slug\n",
        }),
        # L6: feature present in remote merged list
        ("remote branch merged", {
            "remote_merged": "  origin/feature/test-1-slug\n",
        }),
        # L7: branch name found via git log --grep
        ("log grep hit", {
            "grep_log": "abc123 Merge feature/test-1-slug\n",
        }),
    ]

    UNMERGED_ROWS = [
        ("all criteria miss", {}),
        # Verification Commit recorded but not an ancestor
        ("verification commit not ancestor", {
            "plan_extra": "- **Verification Commit**: deadbeef\n",
        }),
        # L3: changed paths exist but feature blob never entered history
        ("changeset blob absent from history", {
            "changed_paths": "src/foo.ts\n",
        }),
        # L3: feature deleted a file but integration still has it
        ("deletion not absorbed", {
            "changed_paths": "src/removed.ts\n",
            "blob_present": False,
            "integration_has_path": True,
        }),
        # L4: merge-tree result differs — feature changes still pending
        ("merge-tree differs", {
            "merge_tree": "tree-merged\n",
        }),
    ]

    def _plan_for(self, overrides):
        return PLAN_STANDARD

    @pytest.mark.parametrize("name,overrides", MERGED_ROWS)
    def test_merged_state_returns_zero(self, tmp_path, name, overrides):
        result = self._run(tmp_path, self._plan_for(overrides), overrides)
        assert result == 0

    @pytest.mark.parametrize("name,overrides", UNMERGED_ROWS)
    def test_unmerged_state_returns_one(self, tmp_path, name, overrides):
        s = {**self._BASE, **overrides}
        result, mock_log = self._run(
            tmp_path, self._plan_for(overrides), overrides, expect_log=True
        )
        assert result == 1
        mock_log.assert_any_call(
            f"Feature branch '{s['feature_branch']}' not yet merged to "
            f"{s['integration']}. Please merge first."
        )

    @pytest.mark.parametrize(
        "plan_content,get_worktree_mock",
        [
            # No worktree metadata at all
            (PLAN_NO_WORKTREE, None),
            # Worktree metadata present but branch field empty
            (
                PLAN_NO_WORKTREE + "\n- **Worktree**:  | .worktrees/some-path\n",
                {"branch": "", "path": ""},
            ),
        ],
    )
    def test_missing_branch_skips_check_returns_zero(
        self, tmp_path, plan_content, get_worktree_mock
    ):
        """Worktree metadata absent or without branch: skip check, return 0."""
        from lib.git import check_branch_merged

        plan_path = _write_plan_file(tmp_path, plan_content)
        if get_worktree_mock is not None:
            with patch("plan.get_plan_worktree", return_value=get_worktree_mock):
                result = check_branch_merged(tmp_path, str(plan_path))
        else:
            result = check_branch_merged(tmp_path, str(plan_path))
        assert result == 0

    def test_git_command_failure_returns_one(self, tmp_path):
        """git branch --merged fails: returns 1."""
        from lib.git import check_branch_merged

        plan_path = _write_plan_file(tmp_path, PLAN_STANDARD)
        proj_dir = tmp_path / "projects" / "gesp"
        proj_dir.mkdir(parents=True)
        (proj_dir / ".git").mkdir()

        def fake_run(cmd, *args, **kwargs):
            if cmd[0] == "git" and cmd[1] == "branch" and "--merged" in cmd:
                return MagicMock(
                    returncode=128, stderr="fatal: bad revision 'unknown'"
                )
            return MagicMock(returncode=0, stdout="")

        with patch("lib.git.subprocess.run", side_effect=fake_run):
            with patch("lib.git.log_error") as mock_log:
                result = check_branch_merged(tmp_path, str(plan_path))

        assert result == 1
        mock_log.assert_any_call(
            "Failed to check merge status for branch 'feature/test-1-slug'"
        )


class TestIsCommitPushed:
    """W-01: is_commit_pushed must verify via ls-remote, not a tracking ref
    that may not exist in single-branch clones or after manual ref deletion."""

    def _repo_with_origin(self, tmp_path):
        origin = tmp_path / "origin.git"
        subprocess.run(
            ["git", "init", "--bare", "-b", "main", str(origin)],
            check=True, cwd=tmp_path,
        )
        clone = tmp_path / "clone"
        subprocess.run(
            ["git", "clone", "-q", str(origin), str(clone)],
            check=True, cwd=tmp_path,
        )
        subprocess.run(
            ["git", "config", "user.email", "t@t.com"], cwd=clone, check=True
        )
        subprocess.run(["git", "config", "user.name", "T"], cwd=clone, check=True)
        (clone / "f.txt").write_text("x")
        subprocess.run(["git", "add", "f.txt"], cwd=clone, check=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=clone, check=True)
        subprocess.run(["git", "push", "-q", "origin", "main"], cwd=clone, check=True)
        return clone

    def test_works_without_tracking_ref(self, tmp_path):
        """A pushed commit is detected even when the tracking ref is missing
        (ls-remote queries the remote directly)."""
        from lib.git import is_commit_pushed
        clone = self._repo_with_origin(tmp_path)
        subprocess.run(["git", "checkout", "-q", "-b", "work"], cwd=clone, check=True)
        (clone / "f2.txt").write_text("y")
        subprocess.run(["git", "add", "f2.txt"], cwd=clone, check=True)
        subprocess.run(["git", "commit", "-qm", "work"], cwd=clone, check=True)
        subprocess.run(["git", "push", "-q", "origin", "work"], cwd=clone, check=True)
        # Remove the tracking ref to simulate a single-branch clone that
        # doesn't map 'work'.
        subprocess.run(
            ["git", "update-ref", "-d", "refs/remotes/origin/work"],
            cwd=clone, check=False,
        )
        assert is_commit_pushed(str(clone), "work")

    def test_unpushed_commit_returns_false(self, tmp_path):
        """A commit that was never pushed must return False."""
        from lib.git import is_commit_pushed
        clone = self._repo_with_origin(tmp_path)
        subprocess.run(["git", "checkout", "-q", "-b", "work"], cwd=clone, check=True)
        (clone / "f2.txt").write_text("y")
        subprocess.run(["git", "add", "f2.txt"], cwd=clone, check=True)
        subprocess.run(["git", "commit", "-qm", "work"], cwd=clone, check=True)
        # Not pushed.
        assert not is_commit_pushed(str(clone), "work")
