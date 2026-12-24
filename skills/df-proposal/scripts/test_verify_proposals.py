#!/usr/bin/env python3
"""Regression tests for verify-proposals.py.

Each test builds a throwaway proposal tree under a temporary directory, so the
suite never touches a real repository. Assertions target the observable
contract: the exit code, the machines-readable issue codes, and the fact that a
broken tree reports the specific defect rather than a generic failure.

Run: python3 skills/df-proposal/scripts/test_verify_proposals.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "verify-proposals.py"

LIFECYCLES = ("proposed", "implemented", "rejected", "archived")
CLASSES = ("feature", "bug-fix", "simplification", "architecture", "process", "testing")

HEADER = """# {title}

{status_line}

- **Class**: {cls}
- **Created**: 2026-11-20
"""

APPROVAL = """- **Approved**: 2026-11-22 — owner
- **Delivery**: {delivery}
"""

PROPOSED_BODY = """
## Problem

The current notification path imports three modules directly, so a fourth
consumer forces edits in three unrelated places and risks a cycle.

## Design Basis

Preserve existing module ownership and notification delivery semantics.

## Proposal

Route notifications through an in-process bus.

## Acceptance criteria

1. No notification path imports another module's notifier.
"""

IMPLEMENTED_BODY = """
## Problem

The current notification path imports three modules directly, so a fourth
consumer forces edits in three unrelated places and risks a cycle.

## Design Basis

Preserve existing module ownership and notification delivery semantics.

## Decision

Notifications go through an in-process bus. Producers publish, consumers
subscribe.

## Consequences

Adding a consumer now touches one module. Event names are an implicit contract
pinned by a test.
"""

REJECTED_BODY = """
## Problem

Occasional validation failures were suspected to be transient.

## Design Basis

Keep deterministic schema validation.

## Proposal

Retry schema validation three times.

## Acceptance criteria

1. A transient failure succeeds on retry.
"""


def proposal(
    title: str,
    status_line: str,
    cls: str = "architecture",
    body: str = PROPOSED_BODY,
    extra_header: str = "",
) -> str:
    header = HEADER.format(title=title, status_line=status_line, cls=cls)
    if extra_header:
        header += extra_header + "\n"
    return header + body


class Tree:
    """One throwaway proposal root."""

    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="verify-proposals-"))

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def read(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")

    def init_space(self) -> None:
        """Mark the throwaway root as a WopalSpace root.

        Cross-project link anchoring is defined against the space root, so a
        tree that wants to exercise that rule has to declare one.
        """
        marker = self.root / ".wopal-space" / "STRUCTURE.md"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("---\nspace: test\n---\n", encoding="utf-8")

    def init_repository(self) -> None:
        """Make the throwaway root its own Git repository.

        The link checker treats a relative target that escapes the referring
        repository as a cross-repository reference rather than a defect, so the
        boundary has to exist before it can be tested.
        """
        subprocess.run(
            ["git", "-C", str(self.root), "init", "-q"],
            check=True,
            capture_output=True,
            text=True,
        )

    def cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def run(root: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(root), *extra],
        capture_output=True,
        text=True,
    )


def codes(result: subprocess.CompletedProcess) -> list[str]:
    """Issue codes from --json output."""
    payload = json.loads(result.stdout)
    return [issue["code"] for issue in payload["issues"]]


def warning_codes(result: subprocess.CompletedProcess) -> list[str]:
    """Warning codes from --json output."""
    payload = json.loads(result.stdout)
    return [warning["code"] for warning in payload["warnings"]]


class BaseCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tree = Tree()
        self.addCleanup(self.tree.cleanup)

    def assertPass(self, *extra: str) -> subprocess.CompletedProcess:
        result = run(self.tree.root, *extra)
        self.assertEqual(
            result.returncode,
            0,
            msg=f"expected PASS, got exit {result.returncode}\n{result.stdout}\n{result.stderr}",
        )
        return result

    def assertFailsWith(self, code: str, *extra: str) -> subprocess.CompletedProcess:
        result = run(self.tree.root, "--json", *extra)
        self.assertNotEqual(result.returncode, 0, msg=f"expected failure for {code}\n{result.stdout}")
        seen = codes(result)
        self.assertIn(code, seen, msg=f"expected {code} in {seen}\n{result.stdout}")
        return result

    def assertFailsOnlyWith(self, code: str) -> subprocess.CompletedProcess:
        result = run(self.tree.root, "--json")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(codes(result), [code], msg=result.stdout)
        return result


class LegalTreeTests(BaseCase):
    def test_full_lifecycle_tree_passes(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-event-bus.md",
                        proposal("Adopt an event bus", "Status: proposed"))
        self.tree.write(
            "proposed/feature/2026-11-21-scheduled-export.md",
            proposal(
                "Scheduled export",
                "Status: approved",
                cls="feature",
                extra_header=APPROVAL.format(delivery="plan").strip(),
            ),
        )
        self.tree.write("implemented/architecture/2026-10-02-single-loader.md",
                        proposal("Single loader", "Status: implemented", body=IMPLEMENTED_BODY))
        self.tree.write(
            "archived/process/2026-09-01-weekly-release.md",
            proposal("Weekly release", "Status: implemented\nArchived: 2026-11-20",
                     cls="process", body=IMPLEMENTED_BODY),
        )
        self.tree.write("rejected/bug-fix/2026-11-15-retry.md",
                        proposal("Retry validation",
                                 "Status: rejected — parse errors are deterministic",
                                 cls="bug-fix", body=REJECTED_BODY))
        result = self.assertPass("--json")
        report = json.loads(result.stdout)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["counts"]["files"], 5)

    def test_every_class_directory_is_accepted(self) -> None:
        for cls in CLASSES:
            self.tree.write(f"proposed/{cls}/2026-11-20-proposal-{cls}.md",
                            proposal(f"Proposal {cls}", "Status: proposed", cls=cls))
        self.assertPass()

    def test_empty_root_passes(self) -> None:
        self.assertPass()

    def test_preformat_file_is_rejected(self) -> None:
        # A pre-format file: no header block, no skeleton, no Status line.
        self.tree.write("proposed/2026-01-05-legacy-style.md",
                        "# Legacy style\n\nJust a paragraph written before the format existed.\n")
        self.tree.write("proposed/architecture/2026-11-20-event-bus.md",
                        proposal("Adopt an event bus", "Status: proposed"))
        self.assertFailsWith("LAYOUT_UNEXPECTED_PATH")

    def test_partial_supersession_cross_links_pass(self) -> None:
        self.tree.write("implemented/architecture/2026-10-02-single-loader.md",
                        proposal("Single loader", "Status: implemented", body=IMPLEMENTED_BODY))
        self.tree.write(
            "proposed/simplification/2026-11-22-narrow-loader.md",
            proposal(
                "Narrow the loader",
                "Status: proposed",
                cls="simplification",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nPartly supersedes "
                    "[single-loader](../../implemented/architecture/2026-10-02-single-loader.md).\n",
                ),
            ),
        )
        self.assertPass()


class LayoutTests(BaseCase):
    def test_singular_proposal_directory_is_rejected(self) -> None:
        self.tree.write("proposal/feature/2026-11-20-x.md",
                        proposal("Singular dir", "Status: proposed"))
        self.assertFailsWith("LAYOUT_SINGULAR_DIR")

    def test_centralized_index_is_rejected(self) -> None:
        self.tree.write("INDEX.md", "# Index\n")
        self.assertFailsWith("LAYOUT_INDEX_FILE")

    def test_unknown_class_directory_is_rejected(self) -> None:
        self.tree.write("proposed/refactor/2026-11-20-x.md",
                        proposal("Unknown class", "Status: proposed", cls="refactor"))
        self.assertFailsWith("LAYOUT_UNKNOWN_CLASS")

    def test_filename_must_carry_stdio_date_prefix(self) -> None:
        self.tree.write("proposed/architecture/no-date-event-bus.md",
                        proposal("No date", "Status: proposed"))
        self.assertFailsWith("LAYOUT_BAD_FILENAME")

    def test_archived_must_not_nest_implemented(self) -> None:
        self.tree.write("archived/implemented/architecture/2026-10-02-x.md",
                        proposal("Nested", "Status: implemented", body=IMPLEMENTED_BODY))
        self.assertFailsWith("LAYOUT_ARCHIVED_NESTED")

    def test_unknown_lifecycle_directory_is_rejected(self) -> None:
        self.tree.write("done/architecture/2026-11-20-x.md",
                        proposal("Unknown lifecycle", "Status: proposed"))
        self.assertFailsWith("LAYOUT_UNKNOWN_LIFECYCLE")


class StatusPathTests(BaseCase):
    def test_implemented_directory_with_proposed_status_is_rejected(self) -> None:
        self.tree.write("implemented/architecture/2026-10-02-x.md",
                        proposal("Rewound", "Status: proposed", body=IMPLEMENTED_BODY))
        self.assertFailsOnlyWith("STATUS_PATH_MISMATCH")

    def test_proposed_directory_with_implemented_status_is_rejected(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        proposal("Jumped", "Status: implemented"))
        self.assertFailsWith("STATUS_PATH_MISMATCH")

    def test_rejected_status_requires_a_reason(self) -> None:
        self.tree.write("rejected/bug-fix/2026-11-15-x.md",
                        proposal("No reason", "Status: rejected", cls="bug-fix", body=REJECTED_BODY))
        self.assertFailsWith("STATUS_REJECTED_NO_REASON")

    def test_rejected_file_outside_rejected_dir_is_rejected(self) -> None:
        self.tree.write("proposed/bug-fix/2026-11-15-x.md",
                        proposal("Misplaced", "Status: rejected — nope",
                                 cls="bug-fix", body=REJECTED_BODY))
        self.assertFailsWith("STATUS_PATH_MISMATCH")

    def test_missing_status_line_is_rejected_for_formatted_file(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        "# No status\n\n- **Class**: architecture\n\n## Problem\nx\n")
        self.assertFailsWith("STATUS_MISSING")

    def test_unknown_status_value_is_rejected(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        proposal("Odd status", "Status: implementing"))
        self.assertFailsWith("STATUS_UNKNOWN_VALUE")


class SkeletonTests(BaseCase):
    def test_design_basis_skeleton_accepts_optional_decisions_and_no_risks(self) -> None:
        bodies = {
            "proposed": ("Status: proposed", "## Proposal\n\nUse a bus.\n\n## Acceptance criteria\n\n1. Producers publish through the bus."),
            "implemented": ("Status: implemented", "## Decision\n\nProducers publish through the bus.\n\n## Consequences\n\nVerified delivery."),
            "rejected": ("Status: rejected — infeasible", "## Proposal\n\nUse a bus."),
        }
        for lifecycle, (status, tail) in bodies.items():
            with self.subTest(lifecycle=lifecycle):
                body = "\n## Problem\n\nReduce coupling.\n\n## Design Basis\n\nPreserve module ownership.\n\n" + tail + "\n"
                self.tree.write(f"{lifecycle}/architecture/2026-11-20-x.md",
                                proposal("Bus", status, body=body))
                self.assertPass()

    def test_new_skeleton_missing_required_heading_is_rejected(self) -> None:
        body = "\n## Problem\n\nReduce coupling.\n\n## Design Basis\n\nPreserve ownership.\n\n## Proposal\n\nUse a bus.\n\n## Acceptance criteria\n\n1. Publish."
        for heading in ("Design Basis", "Proposal", "Acceptance criteria"):
            with self.subTest(heading=heading):
                self.tree.write("proposed/architecture/2026-11-20-x.md",
                                proposal("Incomplete", "Status: proposed",
                                         body=body.replace(f"## {heading}", "## Other")))
                self.assertFailsWith("SKELETON_MISSING_SECTION")

    def test_former_skeleton_is_rejected(self) -> None:
        body = "\n## Problem\n\nCoupling.\n\n## Proposal\n\nUse a bus.\n\n## Alternatives considered\n\nDirect calls.\n\n## Acceptance criteria\n\n1. Publish.\n\n## Risks\n\nNone.\n"
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        proposal("Missing design basis", "Status: proposed", body=body))
        self.assertFailsWith("SKELETON_MISSING_SECTION")

    def test_proposed_missing_acceptance_criteria_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("No AC", "Status: proposed",
                     body=PROPOSED_BODY.replace("## Acceptance criteria", "## Done when")),
        )
        self.assertFailsWith("SKELETON_MISSING_SECTION")

    def test_implemented_missing_decision_is_rejected(self) -> None:
        self.tree.write("implemented/architecture/2026-10-02-x.md",
                        proposal("No decision", "Status: implemented", body=PROPOSED_BODY))
        self.assertFailsWith("SKELETON_MISSING_SECTION")

    def test_implemented_with_planning_headings_is_rejected(self) -> None:
        self.tree.write(
            "implemented/architecture/2026-10-02-x.md",
            proposal(
                "Stale headings",
                "Status: implemented",
                body=IMPLEMENTED_BODY + "\n## Acceptance criteria\n\n1. x\n",
            ),
        )
        self.assertFailsWith("SKELETON_FORBIDDEN_SECTION")

    def test_each_planning_heading_is_forbidden_in_implemented(self) -> None:
        for heading in ("## Proposal", "## Plan", "## Migration plan", "## Acceptance criteria"):
            with self.subTest(heading=heading):
                self.tree.write(
                    "implemented/architecture/2026-10-02-x.md",
                    proposal("Stale", "Status: implemented",
                             body=IMPLEMENTED_BODY + f"\n{heading}\n\n1. x\n"),
                )
                self.assertFailsWith("SKELETON_FORBIDDEN_SECTION")

    def test_archived_skips_skeleton_rules(self) -> None:
        # An archived body keeps whatever it had; only metadata is checked.
        self.tree.write(
            "archived/architecture/2026-09-01-x.md",
            proposal("Archived legacy body", "Status: implemented\nArchived: 2026-11-20",
                     body="\n## Whatever\n\nFrozen content.\n"),
        )
        self.assertPass()


class ApprovalTests(BaseCase):
    def test_approved_without_approval_record_is_rejected(self) -> None:
        self.tree.write("proposed/feature/2026-11-21-x.md",
                        proposal("No approval", "Status: approved", cls="feature"))
        self.assertFailsWith("APPROVAL_MISSING")

    def test_approved_without_approved_line_is_rejected(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("No approved line", "Status: approved", cls="feature",
                     extra_header="- **Delivery**: direct"),
        )
        self.assertFailsWith("APPROVAL_MISSING")

    def test_approved_without_delivery_is_rejected(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("No delivery", "Status: approved", cls="feature",
                     extra_header="- **Approved**: 2026-11-22 — owner"),
        )
        self.assertFailsWith("APPROVAL_MISSING")

    def test_legacy_authorized_scope_line_is_tolerated(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Legacy scope", "Status: approved", cls="feature",
                     extra_header="- **Approved**: 2026-11-22 — owner\n"
                                  "- **Authorized scope**: two tables\n"
                                  "- **Delivery**: direct"),
        )
        self.assertPass()

    def test_invalid_delivery_value_is_rejected(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Bad delivery", "Status: approved", cls="feature",
                     extra_header=APPROVAL.format(delivery="quick").strip()),
        )
        self.assertFailsWith("APPROVAL_BAD_DELIVERY")

    def test_both_delivery_values_are_accepted(self) -> None:
        for delivery in ("direct", "plan"):
            with self.subTest(delivery=delivery):
                name = f"proposed/feature/2026-11-2{1 if delivery == 'direct' else 2}-{delivery}.md"
                self.tree.write(
                    name,
                    proposal(f"Delivery {delivery}", "Status: approved", cls="feature",
                             extra_header=APPROVAL.format(delivery=delivery).strip()),
                )
        self.assertPass()

    def test_approval_fields_are_required_only_when_approved(self) -> None:
        self.tree.write("proposed/feature/2026-11-21-x.md",
                        proposal("Still proposed", "Status: proposed", cls="feature"))
        self.assertPass()


class ArchiveTests(BaseCase):
    def test_archived_without_archive_date_is_rejected(self) -> None:
        self.tree.write("archived/architecture/2026-09-01-x.md",
                        proposal("No date", "Status: implemented", body=IMPLEMENTED_BODY))
        self.assertFailsWith("ARCHIVE_MISSING_DATE")

    def test_archived_with_malformed_date_is_rejected(self) -> None:
        self.tree.write("archived/architecture/2026-09-01-x.md",
                        proposal("Bad date", "Status: implemented\nArchived: 20-11-20",
                                 body=IMPLEMENTED_BODY))
        self.assertFailsWith("ARCHIVE_MISSING_DATE")

    def test_archived_with_non_implemented_status_is_rejected(self) -> None:
        self.tree.write("archived/architecture/2026-09-01-x.md",
                        proposal("Proposed archive", "Status: proposed\nArchived: 2026-11-20"))
        self.assertFailsWith("STATUS_PATH_MISMATCH")

    def test_archived_outbound_links_are_not_checked(self) -> None:
        self.tree.write(
            "archived/architecture/2026-09-01-x.md",
            proposal(
                "Frozen with dead link",
                "Status: implemented\nArchived: 2026-11-20",
                body=IMPLEMENTED_BODY.replace(
                    "## Decision\n",
                    "## Decision\n\nSee [gone](../feature/2020-01-01-deleted.md).\n",
                ),
            ),
        )
        self.assertPass()

    def test_archived_is_exempt_from_absolute_path_rule(self) -> None:
        self.tree.write(
            "archived/architecture/2026-09-01-x.md",
            proposal(
                "Frozen with absolute path",
                "Status: implemented\nArchived: 2026-11-20",
                body=IMPLEMENTED_BODY.replace(
                    "## Decision\n", "## Decision\n\nSnapshot at `file:///tmp/old.md`.\n",
                ),
            ),
        )
        self.assertPass()


class LinkTests(BaseCase):
    def test_broken_relative_outbound_link_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "Broken link",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nSee [missing](../implemented/feature/2020-01-01-gone.md).\n",
                ),
            ),
        )
        self.assertFailsWith("LINK_BROKEN_OUTBOUND")

    def test_absolute_path_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "Absolute",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n", "## Proposal\n\nSee `file:///Users/someone/doc.md`.\n",
                ),
            ),
        )
        self.assertFailsWith("LINK_ABSOLUTE_PATH")

    def test_broken_inbound_link_is_rejected(self) -> None:
        # A caller links to a file that does not exist inside the same tree.
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "Cites a tree file",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nExtends [old](./2026-01-01-absent.md).\n",
                ),
            ),
        )
        self.assertFailsWith("LINK_BROKEN_OUTBOUND")

    def test_valid_links_across_directories_pass(self) -> None:
        self.tree.write("implemented/architecture/2026-10-02-old.md",
                        proposal("Old", "Status: implemented", body=IMPLEMENTED_BODY))
        self.tree.write(
            "proposed/simplification/2026-11-22-new.md",
            proposal(
                "New",
                "Status: proposed",
                cls="simplification",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nSee [old](../../implemented/architecture/2026-10-02-old.md) "
                    "and [local](./2026-11-22-new.md).\n",
                ),
            ),
        )
        self.assertPass()

    def test_cross_repository_reference_is_a_warning_not_a_failure(self) -> None:
        # A sibling repository this run cannot see: the checker must not call
        # the link broken, because it cannot prove that.
        self.tree.init_repository()
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "Cross-repo",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nSee [client](../../../../../sibling/docs/2026-11-27-client.md).\n",
                ),
            ),
        )
        result = self.assertPass("--json")
        self.assertEqual(warning_codes(result), ["LINK_OUTSIDE_REPOSITORY"])
        payload = json.loads(result.stdout)
        self.assertEqual(payload["issues"], [])
        self.assertEqual(payload["counts"]["warnings"], 1)

    def test_broken_link_inside_the_repository_still_fails(self) -> None:
        # The escape hatch is the repository boundary, not a blanket amnesty.
        self.tree.init_repository()
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "Missing in-repo",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nSee [gone](../feature/2020-01-01-gone.md).\n",
                ),
            ),
        )
        self.assertFailsWith("LINK_BROKEN_OUTBOUND")

    def test_outside_a_repository_every_relative_target_is_checked(self) -> None:
        # Without a Git boundary there is no "other repository" to defer to, so
        # the strict rule stays: an unreachable target is a defect.
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "No repo",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nSee [client](../../../../../sibling/docs/2026-11-27-client.md).\n",
                ),
            ),
        )
        self.assertFailsWith("LINK_BROKEN_OUTBOUND")

    def test_warning_does_not_change_the_human_verdict(self) -> None:
        self.tree.init_repository()
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "Cross-repo human",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nSee [client](../../../../../sibling/docs/2026-11-27-client.md).\n",
                ),
            ),
        )
        result = self.assertPass()
        self.assertIn("WARN: [LINK_OUTSIDE_REPOSITORY]", result.stdout)
        self.assertIn("RESULT: PASS", result.stdout)

    def _space_tree(self, link: str) -> Path:
        """Build the real space/repository nesting and return the proposals root.

        `space/projects/app/docs/proposals/proposed/architecture` sits six levels
        below the space root, which is the layout that makes cross-project links
        depth-sensitive: the repository sits under `projects/`, while a worktree
        checkout would sit under `.worktrees/`, both two levels deep.
        """
        space = self.tree.root
        (space / ".wopal-space" / "STRUCTURE.md").parent.mkdir(parents=True, exist_ok=True)
        (space / ".wopal-space" / "STRUCTURE.md").write_text("---\nspace: test\n---\n", encoding="utf-8")
        proposals = space / "projects" / "app" / "docs" / "proposals"
        target = proposals / "proposed" / "architecture" / "2026-11-20-x.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            proposal(
                "Anchored",
                "Status: proposed",
                body=PROPOSED_BODY.replace("## Proposal\n", f"## Proposal\n\nSee [t]({link}).\n"),
            ),
            encoding="utf-8",
        )
        subprocess.run(["git", "-C", str(space / "projects" / "app"), "init", "-q"],
                       check=True, capture_output=True, text=True)
        return proposals

    def assertPassAt(self, root: Path, *extra: str) -> subprocess.CompletedProcess:
        result = run(root, *extra)
        self.assertEqual(result.returncode, 0,
                         msg=f"expected PASS, got exit {result.returncode}\n{result.stdout}\n{result.stderr}")
        return result

    def test_space_root_anchored_cross_project_link_passes(self) -> None:
        proposals = self._space_tree("../../../../../../projects/other/docs/x.md")
        self.assertPassAt(proposals)

    def test_cross_project_link_that_skips_the_space_root_is_rejected(self) -> None:
        # The classic defect: climb out of the repository but stop short of the
        # space root, landing on a bare sibling-directory name.
        proposals = self._space_tree("../../../../../other/docs/x.md")
        result = run(proposals, "--json")
        self.assertNotEqual(result.returncode, 0, msg=result.stdout)
        self.assertIn("LINK_UNANCHORED_CROSS_PROJECT", codes(result), msg=result.stdout)

    def test_cross_project_link_that_overshoots_the_space_root_is_rejected(self) -> None:
        proposals = self._space_tree("../../../../../../../projects/other/docs/x.md")
        result = run(proposals, "--json")
        self.assertNotEqual(result.returncode, 0, msg=result.stdout)
        self.assertIn("LINK_UNANCHORED_CROSS_PROJECT", codes(result), msg=result.stdout)

    def test_in_repo_link_is_not_held_to_the_anchor_rule(self) -> None:
        # Ordinary intra-repository links keep their own depth and must pass.
        proposals = self._space_tree("../../../DESIGN.md")
        (proposals.parent / "DESIGN.md").write_text("# D\n", encoding="utf-8")
        self.assertPassAt(proposals)

    def test_ontology_links_use_registered_depth_in_both_worktrees(self) -> None:
        self.tree.init_space()
        space = self.tree.root
        registered = space / ".wopal"
        registered.mkdir()
        def git(root: Path, *args: str) -> None:
            subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)

        git(registered, "init", "-q")
        git(registered, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--allow-empty", "-qm", "baseline")
        candidate = space / ".worktrees" / "ontology-test"
        git(registered, "worktree", "add", "--detach", str(candidate))
        external = self.tree.write("projects/other/docs/DESIGN.md", "# Other\n")
        incoming = self.tree.write("docs/products/test/note.md", "")
        rel = "docs/proposals/proposed/architecture/2026-11-20-ontology-links.md"
        for checkout in (registered, candidate):
            body = PROPOSED_BODY.replace("## Proposal\n", "## Proposal\n\n"
                "See [other](../../../../../projects/other/docs/DESIGN.md).\n")
            self.tree.write(str((checkout / rel).relative_to(space)),
                            proposal("Ontology links", "Status: proposed", body=body))
        incoming.write_text(f"[Ontology](../../../.wopal/{rel})\n", encoding="utf-8")
        for checkout in (registered, candidate):
            result = self.assertPassAt(checkout / "docs/proposals", "--json", "--link-scope", str(incoming.parent))
            self.assertEqual(json.loads(result.stdout)["counts"]["warnings"], 0, result.stdout)
        # An inbound link must be checked against the candidate, not the still-live registered copy.
        (candidate / rel).unlink()
        self.tree.write(str((candidate / rel.replace("ontology-links", "new-links")).relative_to(space)),
                        proposal("New links", "Status: proposed"))
        result = run(candidate / "docs/proposals", "--json", "--link-scope", str(incoming.parent))
        self.assertIn("LINK_BROKEN_OUTBOUND", codes(result), result.stdout)
        self.assertTrue(external.is_file())

    def test_space_anchored_ontology_proposal_links_use_candidate_targets(self) -> None:
        self.tree.init_space()
        space = self.tree.root
        registered = space / ".wopal"
        registered.mkdir()

        def git(root: Path, *args: str) -> None:
            subprocess.run(["git", "-C", str(root), "-c", "user.name=Fixture",
                            "-c", "user.email=fixture@example.invalid", *args],
                           check=True, capture_output=True)

        directory = "docs/proposals/proposed/architecture"
        source = f"{directory}/2026-11-20-source.md"
        old = f"{directory}/2026-11-20-old.md"
        new = f"{directory}/2026-11-20-new.md"

        def write_source(checkout: Path, target: str) -> None:
            body = PROPOSED_BODY.replace("## Proposal\n", "## Proposal\n\n"
                                        f"See [target](../../../../../.wopal/{target}).\n")
            self.tree.write(str((checkout / source).relative_to(space)),
                            proposal("Source", "Status: proposed", body=body))

        git(registered, "init", "-q")
        write_source(registered, old)
        self.tree.write(f".wopal/{old}", proposal("Old target", "Status: proposed"))
        git(registered, "add", "--", source, old)
        git(registered, "commit", "-qm", "baseline proposals")
        candidate = space / ".worktrees" / "ontology-body-links"
        git(registered, "worktree", "add", "--detach", str(candidate))
        candidate_root = candidate / "docs/proposals"
        for checkout in (registered, candidate):
            with self.subTest(snapshot=checkout.name):
                result = self.assertPassAt(checkout / "docs/proposals", "--json")
                self.assertEqual(warning_codes(result), [], result.stdout)

        git(candidate, "rm", "--", old)
        git(candidate, "commit", "-qm", "delete target from candidate")
        with self.subTest(snapshot="candidate deleted target"):
            self.assertTrue((registered / old).is_file())
            result = run(candidate_root, "--json")
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertEqual(codes(result), ["LINK_BROKEN_OUTBOUND"], result.stdout)

        write_source(candidate, new)
        self.tree.write(str((candidate / new).relative_to(space)),
                        proposal("New target", "Status: proposed"))
        git(candidate, "add", "--", source, new)
        git(candidate, "commit", "-qm", "link to candidate-only target")
        with self.subTest(snapshot="candidate added target"):
            self.assertFalse((registered / new).exists())
            result = self.assertPassAt(candidate_root, "--json")
            self.assertEqual(warning_codes(result), [], result.stdout)

    def test_external_and_anchor_links_are_ignored(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "External",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nSee [spec](https://example.com/x) and [anchor](#risks).\n",
                ),
            ),
        )
        self.assertPass()


class InboundScopeTests(BaseCase):
    """A document outside the proposal tree may cite a proposal path.

    The tree scan cannot see that citation, so callers pass the owning docs
    directory with --link-scope; the referring file is then checked too.
    """

    def setUp(self) -> None:
        super().setUp()
        self.docs = Path(tempfile.mkdtemp(prefix="verify-scope-"))
        self.addCleanup(shutil.rmtree, self.docs, True)
        shutil.rmtree(self.tree.root, ignore_errors=True)
        self.tree.root = self.docs

    def test_inbound_link_to_an_existing_proposal_passes(self) -> None:
        self.tree.write(
            "proposals/implemented/architecture/2026-11-20-x.md",
            proposal("X", "Status: implemented", body=IMPLEMENTED_BODY),
        )
        self.tree.write(
            "DESIGN.md",
            "# Project\n\n> **Status**: Active\n\n## Key Decisions\n\n"
            "- [x](./proposals/implemented/architecture/2026-11-20-x.md)\n",
        )
        self.assertPass("--link-scope", str(self.docs))

    def test_inbound_link_to_a_deleted_proposal_is_rejected(self) -> None:
        self.tree.write("proposals/proposed/architecture/2026-11-20-x.md",
                        proposal("X", "Status: proposed"))
        self.tree.write(
            "DESIGN.md",
            "# Project\n\n> **Status**: Active\n\n## Key Decisions\n\n"
            "- [gone](./proposals/implemented/feature/2026-01-01-deleted.md)\n",
        )
        result = run(self.docs, "--json", "--link-scope", str(self.docs))
        self.assertNotEqual(result.returncode, 0, msg=result.stdout)
        self.assertIn("LINK_BROKEN_OUTBOUND", codes(result), msg=result.stdout)

    def test_absent_link_scope_is_ignored(self) -> None:
        # The tree alone stays green; the caller opts into the wider scan.
        self.tree.write("proposals/proposed/architecture/2026-11-20-x.md",
                        proposal("X", "Status: proposed"))
        self.tree.write(
            "DESIGN.md",
            "# Project\n\n- [gone](./proposals/implemented/feature/2026-01-01-deleted.md)\n",
        )
        self.assertPass()

    def test_scope_scan_also_requires_the_root_to_exist(self) -> None:
        self.tree.write("proposals/proposed/architecture/2026-11-20-x.md",
                        proposal("X", "Status: proposed"))
        result = run(self.docs, "--json", "--link-scope", str(self.docs / "nope"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("LINK_SCOPE_MISSING", codes(result), msg=result.stdout)

    def test_scope_scan_skips_research_and_references_subdirs(self) -> None:
        self.tree.write(
            "proposals/implemented/architecture/2026-11-20-x.md",
            proposal("X", "Status: implemented", body=IMPLEMENTED_BODY),
        )
        self.tree.write("DESIGN.md", "# Project\n\n- [x](./proposals/implemented/architecture/2026-11-20-x.md)\n")
        self.tree.write(
            "research/upstream-snapshot.md",
            "# Upstream\n\nExample path `/home/coder/.local/share/x` and `file:///path/to/plugin.ts`.\n",
        )
        self.tree.write(
            "references/notes.md",
            "# Notes\n\nSee `/Users/example/demo.md`.\n",
        )
        self.assertPass("--link-scope", str(self.docs))

    def test_scope_scan_still_checks_design_docs_when_research_is_skipped(self) -> None:
        self.tree.write("proposals/proposed/architecture/2026-11-20-x.md",
                        proposal("X", "Status: proposed"))
        self.tree.write("DESIGN.md", "# Project\n\n- [gone](./proposals/implemented/feature/2026-01-01-deleted.md)\n")
        self.tree.write("research/upstream-snapshot.md", "# Upstream\n\n`file:///path/to/plugin.ts`\n")
        result = run(self.docs, "--json", "--link-scope", str(self.docs))
        self.assertNotEqual(result.returncode, 0, msg=result.stdout)
        self.assertEqual(codes(result), ["LINK_BROKEN_OUTBOUND"], msg=result.stdout)


class HeaderContractTests(BaseCase):
    """A formatted file states one status and the fields that identify it."""

    def test_duplicate_status_line_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("Two states", "Status: proposed\n\nStatus: implemented"),
        )
        self.assertFailsWith("STATUS_DUPLICATE")

    def test_missing_class_field_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            "# No class\n\nStatus: proposed\n\n- **Created**: 2026-11-20\n" + PROPOSED_BODY,
        )
        self.assertFailsWith("CLASS_MISSING")

    def test_missing_created_field_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            "# No created\n\nStatus: proposed\n\n- **Class**: architecture\n" + PROPOSED_BODY,
        )
        self.assertFailsWith("CREATED_MISSING")

    def test_malformed_created_date_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            "# Odd date\n\nStatus: proposed\n\n- **Class**: architecture\n"
            "- **Created**: 2026-99-99\n" + PROPOSED_BODY,
        )
        self.assertFailsWith("CREATED_BAD_DATE")

    def test_created_date_is_checked_in_every_lifecycle(self) -> None:
        self.tree.write(
            "implemented/architecture/2026-10-02-x.md",
            "# Odd date\n\nStatus: implemented\n\n- **Class**: architecture\n"
            "- **Created**: not-a-date\n" + IMPLEMENTED_BODY,
        )
        self.assertFailsWith("CREATED_BAD_DATE")

    def test_complete_header_passes(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        proposal("Complete", "Status: proposed"))
        self.assertPass()


class ApprovalFormatTests(BaseCase):
    def test_undated_approval_record_is_rejected(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Undated", "Status: approved", cls="feature",
                     extra_header="- **Approved**: tomorrow\n"
                                  "- **Delivery**: plan"),
        )
        self.assertFailsWith("APPROVAL_BAD_DATE")

    def test_approval_without_an_approver_is_rejected(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Anonymous", "Status: approved", cls="feature",
                     extra_header="- **Approved**: 2026-11-22 —\n"
                                  "- **Delivery**: plan"),
        )
        self.assertFailsWith("APPROVAL_BAD_DATE")

    def test_impossible_approval_date_is_rejected(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Impossible", "Status: approved", cls="feature",
                     extra_header="- **Approved**: 2026-02-31 — owner\n"
                                  "- **Delivery**: plan"),
        )
        self.assertFailsWith("APPROVAL_BAD_DATE")

    def test_dated_and_signed_approval_passes(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Signed", "Status: approved", cls="feature",
                     extra_header=APPROVAL.format(delivery="direct").strip()),
        )
        self.assertPass()


class ReviewRecordTests(BaseCase):
    """Review sections are stage markers: the name states the stage that owns it."""

    REVIEW = "\n## Review\n\n- **Verdict**: PASS\n\nNo defects found.\n"
    VERIFICATION = (
        "\n## Review and Verification\n\n- **Verdict**: PASS\n\n"
        "Delivery version checked: working tree.\n"
    )

    def test_unapproved_proposal_with_review_passes(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-event-bus.md",
            proposal("Adopt an event bus", "Status: proposed", body=PROPOSED_BODY + self.REVIEW),
        )
        self.assertPass()

    def test_approved_proposal_with_review_and_verification_passes(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Delivered", "Status: approved", cls="feature",
                     body=PROPOSED_BODY + self.VERIFICATION,
                     extra_header=APPROVAL.format(delivery="direct").strip()),
        )
        self.assertPass()

    def test_proposal_without_a_review_record_passes(self) -> None:
        # Absence is a stage fact, not a defect: no result is recorded yet.
        self.tree.write("proposed/architecture/2026-11-20-event-bus.md",
                        proposal("Adopt an event bus", "Status: proposed"))
        self.assertPass()

    def test_review_on_an_approved_proposal_is_temporarily_allowed(self) -> None:
        # A post-approval re-review may keep one current `## Review` section.
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Delivered", "Status: approved", cls="feature",
                     body=PROPOSED_BODY + self.REVIEW,
                     extra_header=APPROVAL.format(delivery="direct").strip()),
        )
        self.assertPass()

    def test_verification_on_an_unapproved_proposal_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-event-bus.md",
            proposal("Adopt an event bus", "Status: proposed", body=PROPOSED_BODY + self.VERIFICATION),
        )
        self.assertFailsWith("REVIEW_SECTION_WRONG_STAGE")

    def test_verification_left_after_migration_is_rejected(self) -> None:
        # The migration step removes the record; a leftover is a contradiction.
        self.tree.write(
            "implemented/architecture/2026-10-02-single-loader.md",
            proposal("Single loader", "Status: implemented",
                     body=IMPLEMENTED_BODY + self.VERIFICATION),
        )
        self.assertFailsWith("REVIEW_SECTION_WRONG_STAGE")

    def test_both_records_on_an_approved_file_pass_in_stage_order(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Delivered", "Status: approved", cls="feature",
                     body=PROPOSED_BODY + self.REVIEW + self.VERIFICATION,
                     extra_header=APPROVAL.format(delivery="direct").strip()),
        )
        self.assertPass()

    def test_both_records_out_of_order_are_rejected(self) -> None:
        self.tree.write(
            "proposed/feature/2026-11-21-x.md",
            proposal("Delivered", "Status: approved", cls="feature",
                     body=PROPOSED_BODY + self.VERIFICATION + self.REVIEW,
                     extra_header=APPROVAL.format(delivery="direct").strip()),
        )
        self.assertFailsWith("REVIEW_SECTION_WRONG_STAGE")

    def test_review_left_on_an_implemented_proposal_is_still_rejected(self) -> None:
        self.tree.write(
            "implemented/architecture/2026-10-02-single-loader.md",
            proposal("Single loader", "Status: implemented",
                     body=IMPLEMENTED_BODY + self.REVIEW),
        )
        self.assertFailsWith("REVIEW_SECTION_WRONG_STAGE")

    def test_duplicate_section_for_the_current_stage_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-event-bus.md",
            proposal("Adopt an event bus", "Status: proposed",
                     body=PROPOSED_BODY + self.REVIEW + self.REVIEW),
        )
        self.assertFailsWith("REVIEW_SECTION_WRONG_STAGE")

    def test_review_record_without_a_verdict_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-event-bus.md",
            proposal("Adopt an event bus", "Status: proposed",
                     body=PROPOSED_BODY + "\n## Review\n\nNo defects found.\n"),
        )
        self.assertFailsWith("REVIEW_VERDICT_MISSING")

    def test_verdict_accepts_every_documented_value(self) -> None:
        for verdict, name in (("PASS", "a"), ("REVISE", "b"), ("BLOCK", "c")):
            with self.subTest(verdict=verdict):
                self.tree.write(
                    f"proposed/architecture/2026-11-2{len(name)}-{name}-{verdict.lower()}.md",
                    proposal(name, "Status: proposed",
                             body=PROPOSED_BODY + f"\n## Review\n\n- **Verdict**: {verdict}\n"),
                )
        self.assertPass()

    def test_rejected_and_archived_records_are_exempt(self) -> None:
        self.tree.write(
            "rejected/bug-fix/2026-11-15-retry.md",
            proposal("Retry validation", "Status: rejected — parse errors are deterministic",
                     cls="bug-fix", body=REJECTED_BODY + self.REVIEW),
        )
        self.tree.write(
            "archived/process/2026-09-01-weekly-release.md",
            proposal("Weekly release", "Status: implemented\nArchived: 2026-11-20",
                     cls="process", body=IMPLEMENTED_BODY + self.VERIFICATION),
        )
        self.assertPass()


class ReviewFieldTests(BaseCase):
    """Header Verification (required) and Review (optional) fields, strict scope, and partial details."""

    def _proposal(self, status_line: str = "Status: proposed",
                  cls: str = "architecture",
                  review: str | None = None,
                  verification: str | None = "PENDING",
                  extra_header: str = "", body: str = PROPOSED_BODY) -> str:
        fields = ""
        if review is not None:
            fields += f"- **Review**: {review}\n"
        if verification is not None:
            fields += f"- **Verification**: {verification}\n"
        return proposal("Review fields", status_line, cls=cls, body=body,
                        extra_header=(fields + extra_header).strip())

    def _approved(self, review: str | None, verification: str, body: str = PROPOSED_BODY) -> str:
        return self._proposal(
            "Status: approved", cls="feature", review=review, verification=verification,
            extra_header=APPROVAL.format(delivery="direct").strip(),
            body=body,
        )

    def _strict_run(self, rel: str, *extra: str) -> subprocess.CompletedProcess:
        return run(self.tree.root, "--require-review-fields", str(self.tree.root / rel), *extra)

    def test_strict_new_proposal_without_review_passes(self) -> None:
        rel = "proposed/architecture/2026-11-20-event-bus.md"
        self.tree.write(rel, self._proposal())
        result = self._strict_run(rel, "--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_strict_rejects_review_pending_and_skipped_while_default_tolerates_legacy(self) -> None:
        for name, value in (("pending", "PENDING"), ("skipped", "SKIPPED — 2026-12-16")):
            with self.subTest(name=name):
                rel = f"proposed/architecture/2026-11-2{len(name) % 9}-{name}.md"
                self.tree.write(rel, self._proposal(review=value))
                self.assertEqual(run(self.tree.root, "--json").returncode, 0)
                strict = self._strict_run(rel, "--json")
                self.assertEqual(strict.returncode, 1, strict.stdout)
                self.assertIn("REVIEW_FIELD_INVALID", codes(strict))

    def test_legacy_document_passes_default_and_mixed_tree_is_not_migrated(self) -> None:
        old = "proposed/architecture/2026-11-20-old.md"
        new = "proposed/feature/2026-11-21-new.md"
        self.tree.write(old, proposal("Old", "Status: proposed"))
        self.tree.write(new, self._proposal(cls="feature"))
        result = run(self.tree.root, "--json")
        self.assertEqual(result.returncode, 0, result.stdout)
        result = self._strict_run(new, "--json")
        self.assertEqual(result.returncode, 0, result.stdout)
        result = self._strict_run(old, "--json")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("REVIEW_FIELD_MISSING", codes(result))

    def test_existing_invalid_field_fails_without_strict(self) -> None:
        rel = "proposed/architecture/2026-11-20-event-bus.md"
        self.tree.write(rel, self._proposal(verification="maybe"))
        self.assertFailsWith("REVIEW_FIELD_INVALID")

    def test_missing_strict_verification_reports_missing(self) -> None:
        rel = "proposed/architecture/2026-11-20-event-bus.md"
        self.tree.write(rel, self._proposal(verification=None))
        result = self._strict_run(rel, "--json")
        self.assertIn("REVIEW_FIELD_MISSING", codes(result))

    def test_duplicate_field_reports_duplicate(self) -> None:
        rel = "proposed/architecture/2026-11-20-event-bus.md"
        self.tree.write(rel, self._proposal(review="PASS — 2026-12-16",
                                            extra_header="- **Review**: PASS — 2026-12-17"))
        self.assertFailsWith("REVIEW_FIELD_DUPLICATE")

    def test_invalid_values_dates_and_unknown_status_are_rejected(self) -> None:
        cases = {
            "bad-date": ("PASS — 2026-02-31", "PENDING"),
            "lower-case": ("pass — 2026-12-16", "PENDING"),
            "trailing-junk": ("PASS — 2026-12-16 extra", "PENDING"),
            "missing-date": ("SKIPPED", "PENDING"),
            "empty-verification": (None, ""),
        }
        for name, (review, verification) in cases.items():
            with self.subTest(name=name):
                rel = f"proposed/architecture/2026-11-{20 + len(name)}-{name}.md"
                self.tree.write(rel, self._proposal(review=review, verification=verification))
                self.assertFailsWith("REVIEW_FIELD_INVALID")

    def test_proposed_review_detail_and_pass_preservation(self) -> None:
        rel = "proposed/architecture/2026-11-20-event-bus.md"
        # PASS with matching detail passes.
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: PASS\n"
        self.tree.write(rel, self._proposal(review="PASS — 2026-12-16", body=body))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # PASS without detail also passes (e.g., returned from approved or detail cleaned).
        self.tree.write(rel, self._proposal(review="PASS — 2026-12-16"))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # Unresolved REVISE/BLOCK on proposed requires its retained detail.
        self.tree.write(rel, self._proposal(review="REVISE — 2026-12-16"))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")
        # Mismatched header vs detail fails.
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: REVISE\n"
        self.tree.write(rel, self._proposal(review="PASS — 2026-12-16", body=body))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")
        # Detail without Review header fails under strict mode.
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: PASS\n"
        self.tree.write(rel, self._proposal(review=None, body=body))
        strict = self._strict_run(rel, "--json")
        self.assertEqual(strict.returncode, 1, strict.stdout)
        self.assertIn("REVIEW_FIELD_MISMATCH", codes(strict))

    def test_legacy_skipped_and_pending_with_detail_are_mismatch(self) -> None:
        rel = "proposed/architecture/2026-11-20-event-bus.md"
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: PASS\n"
        self.tree.write(rel, self._proposal(review="SKIPPED — 2026-12-16", body=body))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")
        self.tree.write(rel, self._proposal(review="PENDING", body=body))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")

    def test_approved_proposal_allows_omitted_or_passed_review(self) -> None:
        rel = "proposed/feature/2026-11-21-x.md"
        # Approved directly without pre-work review.
        self.tree.write(rel, self._approved(None, "PENDING"))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # Approved after review passed.
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PENDING"))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: PASS\n"
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PENDING", body=body))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: BLOCK\n"
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PENDING", body=body))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")

    def test_approved_verification_verdict_needs_matching_detail(self) -> None:
        rel = "proposed/feature/2026-11-21-x.md"
        body = PROPOSED_BODY + ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                                "\nChecked delivery version.\n")
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PASS — 2026-12-16", body=body))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PASS — 2026-12-16"))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")
        body = PROPOSED_BODY + "\n## Review and Verification\n\n- **Verdict**: BLOCK\n"
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PASS — 2026-12-16", body=body))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")

    def test_implementation_review_cannot_be_skipped(self) -> None:
        rel = "proposed/feature/2026-11-21-x.md"
        self.tree.write(rel, self._approved(None, "SKIPPED — 2026-12-17"))
        self.assertFailsWith("REVIEW_FIELD_INVALID")

    def test_implemented_requires_verification_allows_omitted_review_and_legacy_skip(self) -> None:
        rel = "implemented/feature/2026-11-21-x.md"
        # New format: omitted Review + PASS Verification passes strict.
        self.tree.write(rel, proposal(
            "Done", "Status: implemented", cls="feature", body=IMPLEMENTED_BODY,
            extra_header="- **Verification**: PASS — 2026-12-17",
        ))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # Legacy implemented doc with Review: SKIPPED passes default scan, fails strict.
        self.tree.write(rel, proposal(
            "Legacy Done", "Status: implemented", cls="feature", body=IMPLEMENTED_BODY,
            extra_header="- **Review**: SKIPPED — 2026-12-16\n- **Verification**: PASS — 2026-12-17",
        ))
        self.assertEqual(run(self.tree.root, "--json").returncode, 0)
        strict = self._strict_run(rel, "--json")
        self.assertEqual(strict.returncode, 1)
        self.assertIn("REVIEW_FIELD_INVALID", codes(strict))
        # Verification: SKIPPED always fails.
        self.tree.write(rel, proposal(
            "Bad Verification", "Status: implemented", cls="feature", body=IMPLEMENTED_BODY,
            extra_header="- **Verification**: SKIPPED — 2026-12-17",
        ))
        self.assertFailsWith("REVIEW_FIELD_INVALID")

    def test_warning_disposition_can_finalize_as_pass(self) -> None:
        rel = "proposed/feature/2026-11-21-x.md"
        body = PROPOSED_BODY + "\n## Review and Verification\n\n- **Verdict**: REVISE\n"
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "REVISE — 2026-12-16", body=body))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        (self.tree.root / rel).unlink()
        closed = "implemented/feature/2026-11-21-x.md"
        self.tree.write(closed, proposal(
            "Done", "Status: implemented", cls="feature", body=IMPLEMENTED_BODY,
            extra_header="- **Review**: PASS — 2026-12-16\n- **Verification**: PASS — 2026-12-17",
        ))
        self.assertEqual(self._strict_run(closed, "--json").returncode, 0)

    def test_partial_scope_only_coexists_with_pending_verification(self) -> None:
        rel = "proposed/feature/2026-11-21-x.md"
        partial = ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                   "- **Scope**: partial — first delivery stage\n\nChecked stage one.\n")
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PENDING", body=PROPOSED_BODY + partial))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # A non-partial detail cannot stand with a PENDING whole-proposal header.
        non_partial = ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                       "\nChecked delivery version.\n")
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PENDING", body=PROPOSED_BODY + non_partial))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")
        # A partial scope line cannot sit under a whole-proposal PASS header.
        self.tree.write(rel, self._approved("PASS — 2026-12-16", "PASS — 2026-12-16", body=PROPOSED_BODY + partial))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")

    def test_implemented_keeps_headers_without_details_and_needs_results(self) -> None:
        rel = "implemented/feature/2026-11-21-x.md"
        self.tree.write(rel, proposal(
            "Done", "Status: implemented", cls="feature", body=IMPLEMENTED_BODY,
            extra_header="- **Review**: PASS — 2026-12-16\n- **Verification**: PASS — 2026-12-16",
        ))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        self.tree.write(rel, proposal(
            "Pending", "Status: implemented", cls="feature", body=IMPLEMENTED_BODY,
            extra_header="- **Review**: PASS — 2026-12-16\n- **Verification**: PENDING",
        ))
        result = self._strict_run(rel, "--json")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("REVIEW_FIELD_MISMATCH", codes(result))
        detail = "\n## Review and Verification\n\n- **Verdict**: PASS\n"
        self.tree.write(rel, proposal(
            "Detail", "Status: implemented", cls="feature", body=IMPLEMENTED_BODY + detail,
            extra_header="- **Review**: PASS — 2026-12-16\n- **Verification**: PASS — 2026-12-16",
        ))
        result = run(self.tree.root, "--json")
        self.assertIn("REVIEW_SECTION_WRONG_STAGE", codes(result))

    def test_implemented_rejects_unresolved_block_or_revise_results(self) -> None:
        rel = "implemented/feature/2026-11-21-x.md"
        for review, verification in (
            ("PASS — 2026-12-16", "BLOCK — 2026-12-17"),
            ("PASS — 2026-12-16", "REVISE — 2026-12-17"),
            ("BLOCK — 2026-12-16", "PASS — 2026-12-17"),
            ("REVISE — 2026-12-16", "PASS — 2026-12-17"),
        ):
            with self.subTest(review=review, verification=verification):
                self.tree.write(rel, proposal(
                    "Unresolved", "Status: implemented", cls="feature", body=IMPLEMENTED_BODY,
                    extra_header=f"- **Review**: {review}\n- **Verification**: {verification}",
                ))
                result = self._strict_run(rel, "--json")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(codes(result), ["REVIEW_FIELD_MISMATCH"])

    def test_approved_review_failure_needs_its_retained_detail(self) -> None:
        rel = "proposed/feature/2026-11-21-x.md"
        self.tree.write(rel, self._approved("BLOCK — 2026-12-16", "PENDING"))
        self.assertFailsWith("REVIEW_FIELD_MISMATCH")
        detail = "\n## Review\n\n- **Verdict**: BLOCK\n\nRemaining defect.\n"
        self.tree.write(rel, self._approved("BLOCK — 2026-12-16", "PENDING", body=PROPOSED_BODY + detail))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)

    def test_ambiguous_or_repeated_verdict_lines_are_rejected(self) -> None:
        rel = "proposed/architecture/2026-11-20-event-bus.md"
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: PASS / BLOCK\n"
        self.tree.write(rel, self._proposal(review="PASS — 2026-12-16", body=body))
        self.assertFailsWith("REVIEW_VERDICT_MISSING")
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: PASS extra\n"
        self.tree.write(rel, self._proposal(review="PASS — 2026-12-16", body=body))
        self.assertFailsWith("REVIEW_VERDICT_MISSING")
        body = PROPOSED_BODY + "\n## Review\n\n- **Verdict**: PASS\n- **Verdict**: BLOCK\n"
        self.tree.write(rel, self._proposal(review="PASS — 2026-12-16", body=body))
        self.assertFailsWith("REVIEW_VERDICT_MISSING")

    def test_partial_scope_must_be_canonical_and_adjacent(self) -> None:
        rel = "proposed/feature/2026-11-21-x.md"
        cases = {
            "ascii-dash": ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                           "- **Scope**: partial - first stage\n\nChecked stage one.\n"),
            "misplaced": ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                          "\nChecked stage one.\n\n- **Scope**: partial — first stage\n"),
            "duplicated": ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                           "- **Scope**: partial — first stage\n"
                           "- **Scope**: partial — second stage\n"),
            "empty-range": ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                            "- **Scope**: partial —\n"),
            "blank-line-between": ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                                   "\n- **Scope**: partial — first stage\n\nChecked stage one.\n"),
            "fence-between": ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                              "\n```\ncode\n```\n\n"
                              "- **Scope**: partial — first stage\n\nChecked stage one.\n"),
        }
        for name, detail in cases.items():
            with self.subTest(name=name):
                self.tree.write(rel, self._approved(
                    "PASS — 2026-12-16", "PENDING", body=PROPOSED_BODY + detail))
                self.assertFailsWith("REVIEW_FIELD_MISMATCH")

    def test_scope_mention_in_prose_and_fenced_examples_is_not_a_field(self) -> None:
        rel = "proposed/feature/2026-11-21-x.md"
        # A whole-delivery PASS whose prose quotes the format is not partial.
        prose = ("\n## Review and Verification\n\n- **Verdict**: PASS\n\n"
                 "Full delivery complete. Format reminder: "
                 "'- **Scope**: partial — <range>'.\n")
        self.tree.write(rel, self._approved(
            "PASS — 2026-12-16", "PASS — 2026-12-16", body=PROPOSED_BODY + prose))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # A canonical partial record may show the format inside a fenced example,
        # and a fenced code block quoting a verdict line is not a second record.
        partial = ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                   "- **Scope**: partial — first stage\n\nChecked stage one.\n\n"
                   "```\n- **Verdict**: PASS\n- **Scope**: partial — inside fence\n```\n")
        self.tree.write(rel, self._approved(
            "PASS — 2026-12-16", "PENDING", body=PROPOSED_BODY + partial))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # The same fenced example under a whole-delivery PASS is not a defect either.
        full = ("\n## Review and Verification\n\n- **Verdict**: PASS\n\n"
                "Checked the whole delivery.\n\n```\n- **Verdict**: BLOCK\n```\n")
        self.tree.write(rel, self._approved(
            "PASS — 2026-12-16", "PASS — 2026-12-16", body=PROPOSED_BODY + full))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)

    def test_strict_rejected_target_actually_checks_review_fields(self) -> None:
        rel = "rejected/bug-fix/2026-11-15-retry.md"
        self.tree.write(rel, proposal(
            "Retry validation", "Status: rejected — parse errors are deterministic",
            cls="bug-fix", body=REJECTED_BODY))
        # Default tree scan keeps closed rejected records compatible.
        self.assertEqual(run(self.tree.root, "--json").returncode, 0)
        result = self._strict_run(rel, "--json")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("REVIEW_FIELD_MISSING", codes(result))
        # Verification alone (without Review) passes strict mode.
        self.tree.write(rel, proposal(
            "Retry validation", "Status: rejected — parse errors are deterministic",
            cls="bug-fix", body=REJECTED_BODY,
            extra_header="- **Verification**: PENDING"))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # With an explicit Review verdict + Verification also passes strict mode.
        self.tree.write(rel, proposal(
            "Retry validation", "Status: rejected — parse errors are deterministic",
            cls="bug-fix", body=REJECTED_BODY,
            extra_header="- **Review**: PASS — 2026-12-16\n- **Verification**: PENDING"))
        self.assertEqual(self._strict_run(rel, "--json").returncode, 0)
        # Missing Verification fails even if Review is present.
        self.tree.write(rel, proposal(
            "Retry validation", "Status: rejected — parse errors are deterministic",
            cls="bug-fix", body=REJECTED_BODY,
            extra_header="- **Review**: PASS — 2026-12-16"))
        result = self._strict_run(rel, "--json")
        self.assertIn("REVIEW_FIELD_MISSING", codes(result))

    def test_strict_path_must_target_one_non_archived_checked_proposal(self) -> None:
        archived = "archived/process/2026-09-01-weekly-release.md"
        self.tree.write(archived, proposal("Weekly", "Status: implemented\nArchived: 2026-11-20",
                                          cls="process", body=IMPLEMENTED_BODY))
        other = "proposed/architecture/2026-11-20-other.md"
        self.tree.write(other, self._proposal())
        outside = self.tree.root.parent / "outside-proposal.md"
        outside.write_text(self._proposal(), encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        cases = [
            ("archived", str(self.tree.root / archived)),
            ("outside", str(outside)),
            ("directory", str(self.tree.root / "proposed")),
            ("missing", str(self.tree.root / "proposed/feature/missing.md")),
        ]
        for name, target in cases:
            with self.subTest(name=name):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), str(self.tree.root),
                     "--require-review-fields", target],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)

    def test_strict_path_resolves_from_cwd(self) -> None:
        rel = "proposed/architecture/2026-11-20-event-bus.md"
        self.tree.write(rel, self._proposal())
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.tree.root),
             "--require-review-fields", rel],
            capture_output=True, text=True, cwd=self.tree.root,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_b05_style_headerless_verification_detail_remains_compatible(self) -> None:
        rel = "proposed/architecture/2026-11-20-refactor.md"
        body = PROPOSED_BODY + "\n## Review and Verification\n\n- **Verdict**: BLOCK\n\nRemaining condition.\n"
        self.tree.write(rel, proposal(
            "Legacy detail", "Status: approved", body=body,
            extra_header=("- **Review**: PASS — 2026-12-16\n" +
                          APPROVAL.format(delivery="direct").strip()),
        ))
        result = run(self.tree.root, "--json")
        self.assertEqual(result.returncode, 0, result.stdout)


class ArchiveAdjacencyTests(BaseCase):
    def test_archive_date_on_the_next_line_passes(self) -> None:
        self.tree.write(
            "archived/process/2026-09-01-x.md",
            proposal("Adjacent", "Status: implemented\nArchived: 2026-11-20",
                     cls="process", body=IMPLEMENTED_BODY),
        )
        self.assertPass()

    def test_archive_date_detached_by_a_blank_line_is_rejected(self) -> None:
        self.tree.write(
            "archived/process/2026-09-01-x.md",
            proposal("Detached", "Status: implemented\n\nArchived: 2026-11-20",
                     cls="process", body=IMPLEMENTED_BODY),
        )
        self.assertFailsWith("ARCHIVE_DATE_MISPLACED")

    def test_archive_date_below_the_identity_fields_is_rejected(self) -> None:
        self.tree.write(
            "archived/process/2026-09-01-x.md",
            "# Late\n\nStatus: implemented\n\n- **Class**: process\n"
            "- **Created**: 2026-09-01\nArchived: 2026-11-20\n" + IMPLEMENTED_BODY,
        )
        self.assertFailsWith("ARCHIVE_DATE_MISPLACED")

    def test_archive_date_in_the_body_is_not_accepted(self) -> None:
        self.tree.write(
            "archived/process/2026-09-01-x.md",
            proposal("Body date", "Status: implemented", cls="process",
                     body=IMPLEMENTED_BODY + "\nArchived: 2026-11-20\n"),
        )
        self.assertFailsWith("ARCHIVE_MISSING_DATE")


class FilenameDateTests(BaseCase):
    def test_impossible_filename_date_is_rejected(self) -> None:
        self.tree.write("proposed/architecture/2026-99-99-alpha-beta.md",
                        proposal("Bad date", "Status: proposed"))
        self.assertFailsWith("LAYOUT_BAD_FILENAME")

    def test_single_word_slug_is_accepted(self) -> None:
        # Slug length is a writing preference, not a structural invariant.
        self.tree.write("proposed/architecture/2026-11-20-alpha.md",
                        proposal("Short slug", "Status: proposed"))
        self.assertPass()

    def test_long_slug_is_accepted(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-one-two-three-four-five.md",
                        proposal("Long slug", "Status: proposed"))
        self.assertPass()


class PosixPathTests(BaseCase):
    def test_home_directory_path_in_inline_code_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("Linux path", "Status: proposed",
                     body=PROPOSED_BODY.replace("## Proposal\n",
                                                "## Proposal\n\nSee `/home/sam/secret.md`.\n")),
        )
        self.assertFailsWith("LINK_ABSOLUTE_PATH")

    def test_root_owned_path_is_rejected(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("Root path", "Status: proposed",
                     body=PROPOSED_BODY.replace("## Proposal\n",
                                                "## Proposal\n\nConfig lives at `/root/conf.md`.\n")),
        )
        self.assertFailsWith("LINK_ABSOLUTE_PATH")

    def test_https_link_containing_home_is_not_an_absolute_path(self) -> None:
        # A URL path segment is not a local absolute path.
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("External doc", "Status: proposed",
                     body=PROPOSED_BODY.replace(
                         "## Proposal\n",
                         "## Proposal\n\nSee [help](https://example.com/home/help.md).\n")),
        )
        self.assertPass()

    def test_https_link_containing_root_is_not_an_absolute_path(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("External doc", "Status: proposed",
                     body=PROPOSED_BODY.replace(
                         "## Proposal\n",
                         "## Proposal\n\nSee [docs](https://example.com/root/docs.md).\n")),
        )
        self.assertPass()

    def test_https_link_containing_users_is_not_an_absolute_path(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("External doc", "Status: proposed",
                     body=PROPOSED_BODY.replace(
                         "## Proposal\n",
                         "## Proposal\n\nSee https://example.com/Users/foo.md\n")),
        )
        self.assertPass()

    def test_local_absolute_path_beside_an_https_link_is_still_caught(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("Mixed", "Status: proposed",
                     body=PROPOSED_BODY.replace(
                         "## Proposal\n",
                         "## Proposal\n\nSee [help](https://example.com/home/help.md) "
                         "and `/home/sam/secret.md`.\n")),
        )
        self.assertFailsWith("LINK_ABSOLUTE_PATH")

    def test_local_path_immediately_after_a_url_is_still_caught(self) -> None:
        # The URL exemption must not swallow a citation that follows the link.
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("Adjacent", "Status: proposed",
                     body=PROPOSED_BODY.replace(
                         "## Proposal\n",
                         "## Proposal\n\nSee https://example.com/home/a.md then "
                         "`/home/sam/secret.md`.\n")),
        )
        self.assertFailsWith("LINK_ABSOLUTE_PATH")

    def test_link_target_with_a_home_segment_is_ignored(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("Remote", "Status: proposed",
                     body=PROPOSED_BODY.replace(
                         "## Proposal\n",
                         "## Proposal\n\nRead [x](http://example.com/root/x.md) first.\n")),
        )
        self.assertPass()

    def test_route_like_paths_are_not_mistaken_for_absolute_ones(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal("Relative", "Status: proposed",
                     body=PROPOSED_BODY.replace(
                         "## Proposal\n",
                         "## Proposal\n\nRoutes live under `/api/v1/orders` and "
                         "settings under `/etc/wopal/`; both are runtime coordinates.\n",
                     )),
        )
        self.assertPass()

    def test_embedded_home_and_root_segments_are_not_flagged_as_absolute(self) -> None:
        self.tree.write(
            "proposed/architecture/2026-11-20-x.md",
            proposal(
                "Embedded path segments",
                "Status: proposed",
                body=PROPOSED_BODY.replace(
                    "## Proposal\n",
                    "## Proposal\n\nStore config under `$WOPAL_HOME/dsh/home/profiles/web/cordis.patch.yml`, "
                    "pass `name/root/ontology`, and bundle `$bunfs/root/worker.js`.\n",
                ),
            ),
        )
        self.assertPass()

    def test_standalone_home_and_root_paths_in_parens_or_backticks_are_rejected(self) -> None:
        for snippet in ("See `/home/sam/file.md`.", "See (/root/x.md)."):
            with self.subTest(snippet=snippet):
                self.tree.write(
                    "proposed/architecture/2026-11-20-x.md",
                    proposal(
                        "Standalone POSIX path",
                        "Status: proposed",
                        body=PROPOSED_BODY.replace("## Proposal\n", f"## Proposal\n\n{snippet}\n"),
                    ),
                )
                self.assertFailsWith("LINK_ABSOLUTE_PATH")


class UncoveredCodeTests(BaseCase):
    """Every issue code the verifier can emit has a test that pins it."""

    def test_unexpected_directory_depth_is_rejected(self) -> None:
        self.tree.write("proposed/architecture/nested/deep/2026-11-20-x.md",
                        proposal("Deep", "Status: proposed"))
        self.assertFailsWith("LAYOUT_UNEXPECTED_PATH")

    def test_class_field_that_disagrees_with_the_directory_is_rejected(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        proposal("Mismatch", "Status: proposed", cls="feature"))
        self.assertFailsWith("CLASS_FIELD_MISMATCH")

    def test_unknown_class_field_value_is_rejected(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        proposal("Unknown", "Status: proposed", cls="refactor"))
        self.assertFailsWith("CLASS_UNKNOWN_VALUE")

    def test_root_level_markdown_is_rejected(self) -> None:
        self.tree.write("2026-01-05-flat-style.md", "# Flat\n\nSits outside any lifecycle.\n")
        self.assertFailsWith("LAYOUT_UNEXPECTED_PATH")

    def test_headerless_file_at_valid_path_is_rejected(self) -> None:
        self.tree.write("proposed/architecture/2026-01-05-x.md", "# No header\n")
        self.assertFailsWith("STATUS_MISSING")

    def test_headerless_file_in_unknown_class_is_rejected(self) -> None:
        self.tree.write("proposed/unknown/2026-01-05-x.md", "# No header\n")
        self.assertFailsWith("LAYOUT_UNKNOWN_CLASS")

    def test_headerless_file_in_unknown_lifecycle_is_rejected(self) -> None:
        self.tree.write("unknown/architecture/2026-01-05-x.md", "# No header\n")
        self.assertFailsWith("LAYOUT_UNKNOWN_LIFECYCLE")


class ParentRootTests(BaseCase):
    """A parent directory is a documented entry point; both roots are visible."""

    def test_singular_sibling_next_to_proposals_is_rejected(self) -> None:
        self.tree.write("proposals/proposed/architecture/2026-11-20-x.md",
                        proposal("Main root", "Status: proposed"))
        self.tree.write("proposal/feature/2026-11-20-old.md",
                        proposal("Old root", "Status: proposed", cls="feature"))
        self.assertFailsWith("LAYOUT_SINGULAR_SIBLING")

    def test_parent_entry_with_a_single_root_passes(self) -> None:
        self.tree.write("proposals/proposed/architecture/2026-11-20-x.md",
                        proposal("Main root", "Status: proposed"))
        self.assertPass()

    def test_direct_proposals_root_is_unaffected_by_a_parent_sibling(self) -> None:
        self.tree.write("proposals/proposed/architecture/2026-11-20-x.md",
                        proposal("Main root", "Status: proposed"))
        self.tree.write("proposal/feature/2026-11-20-old.md",
                        proposal("Old root", "Status: proposed", cls="feature"))
        result = run(self.tree.root / "proposals", "--json")
        self.assertEqual(result.returncode, 0, msg=result.stdout)


class ReportingTests(BaseCase):
    def test_json_report_names_counts_and_fix_hint(self) -> None:
        self.tree.write("proposed/refactor/2026-11-20-x.md",
                        proposal("Unknown class", "Status: proposed", cls="refactor"))
        result = run(self.tree.root, "--json")
        report = json.loads(result.stdout)
        self.assertEqual(report["verdict"], "FAIL")
        self.assertGreaterEqual(report["counts"]["errors"], 1)
        issue = next(i for i in report["issues"] if i["code"] == "LAYOUT_UNKNOWN_CLASS")
        self.assertIn("path", issue)
        self.assertIn("fix", issue)
        self.assertTrue(issue["fix"])

    def test_human_report_is_readable(self) -> None:
        self.tree.write("INDEX.md", "# Index\n")
        result = run(self.tree.root)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FAIL", result.stdout)
        self.assertIn("INDEX", result.stdout.upper())

    def test_missing_root_is_an_error_not_a_crash(self) -> None:
        missing = self.tree.root / "does-not-exist"
        result = subprocess.run([sys.executable, str(SCRIPT), str(missing)],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_link_scope_is_reported(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        proposal("Ok", "Status: proposed"))
        self.assertFailsWith("LINK_SCOPE_MISSING", "--link-scope", str(self.tree.root / "absent"))

    def test_missing_root_is_reported_as_a_code(self) -> None:
        missing = self.tree.root / "does-not-exist"
        result = subprocess.run([sys.executable, str(SCRIPT), str(missing), "--json"],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(codes(result), ["ROOT_MISSING"])

    def test_exit_code_distinguishes_pass_from_fail(self) -> None:
        self.tree.write("proposed/architecture/2026-11-20-x.md",
                        proposal("Ok", "Status: proposed"))
        self.assertEqual(run(self.tree.root).returncode, 0)
        self.tree.write("INDEX.md", "# Index\n")
        self.assertEqual(run(self.tree.root).returncode, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
