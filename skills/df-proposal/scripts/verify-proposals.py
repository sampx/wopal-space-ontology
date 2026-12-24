#!/usr/bin/env python3
"""Verify a Business Proposal tree against the df-proposal contract.

Usage:
  python3 verify-proposals.py <proposals-root> [--json]
                              [--link-scope <docs-dir>]...

The root may be the `proposals/` directory itself or any directory that holds
one (for example a project's `docs/`); `<dir>/proposals` is used when present.

Single-snapshot, static, deterministic checks only:

  1. Layout: `{lifecycle}/{class}/yyyy-mm-dd-<slug>.md` under the closed
     lifecycles `proposed | implemented | rejected | archived` and the closed
     classes `feature | bug-fix | simplification | architecture | process |
     testing`. Rejects a singular `proposal/` directory, unknown class
     directories, a centralized `INDEX.md`, and an `archived/implemented/`
     nesting.
  2. Status agreement: `proposed`/`approved` only in `proposed/`;
     `implemented` only in `implemented/` or an `archived/` record that carries
     `Archived: YYYY-MM-DD`; `rejected — <reason>` only in `rejected/`.
  3. Skeleton: the future-tense sections in `proposed/`, the present-tense
     sections in `implemented/` with planning-era headings forbidden, and the
     proposal-time sections in `rejected/`. Active records use the Design
     Basis skeleton. Archived bodies are frozen and not checked.
  4. Review records: `## Review` only while the proposal is unapproved (or
     temporarily during a post-approval re-review before `## Review and
     Verification`), `## Review and Verification` only while it is approved,
     and either one starts with exactly one `- **Verdict**: PASS | REVISE |
     BLOCK` line. The section name is the stage, so a record left behind after
     a migration fails instead of surviving on trust. Under
     `--require-review-fields`, new-format documents require `Verification`,
     keep pre-implementation `Review` optional (omit when unreviewed; when
     present, only `PASS | REVISE | BLOCK — YYYY-MM-DD` is accepted), forbid
     `BLOCK`/`REVISE` on finished records, and require a retained detail for
     unresolved `BLOCK`/`REVISE` verdicts. Default tree scans stay compatible
     with historical `Review: PENDING` / `SKIPPED — YYYY-MM-DD` records. A
     partial detail places one canonical `- **Scope**: partial — <covered
     range>` line directly after Verdict and leaves the whole-proposal
     `Verification` as `PENDING`.
  5. Authorization: `Status: approved` carries `Approved` and `Delivery: direct
     | plan`, with a real calendar date and a named approver. This checks shape
     only; it can never prove that a human approved anything.
  6. Links: relative outbound links resolve inside a non-frozen tree, with no
     local absolute paths. A path segment inside an HTTP(S) URL is a remote
     reference, not a local coordinate, so it is exempt. Archived records are
     excluded from both, because a frozen
     snapshot may legitimately point at paths that no longer exist. A broken
     inbound link from within the same tree is the same defect seen from the
     referring file, so it surfaces as that file's outbound error.
     Pass `--link-scope <docs-dir>` for each directory whose Markdown cites
     proposal paths (a project `docs/` directory, for example). Every `.md`
     under that scope is checked as a referring file too, so a link left
     dangling by a move or deletion is caught at its caller. A scope that does
     not exist is an error, not a silent skip.
     A relative target that resolves outside the referring file's Git
     repository is a cross-repository reference. Its shape is enforced: it must
     climb exactly as many levels as separate the file from the space root
     (the nearest ancestor holding `.wopal-space/STRUCTURE.md`) and then
     descend through a real space-level name, otherwise the link is rejected as
     `LINK_UNANCHORED_CROSS_PROJECT` — that is the shape which survives a
     worktree checkout. When the file is in a space but the target is absent
     from this layout, the reachability check is reported as
     `LINK_OUTSIDE_REPOSITORY`, a warning: the other repository cannot be seen
     from here, so proving the link is a manual check. Outside a Git
     repository the strict rule applies, since every relative target is then
     this checker's responsibility.

Deliberately absent: a history database, a frozen-content hash manifest, Git
history rollback comparison, and cross-repository scans. Cross-commit rewinds
and archived-body tampering are guarded by the agent rules and normal review.

A parent directory is a valid entry point, so `<dir>/proposals` is used when
present. A competing singular `<dir>/proposal` is reported rather than ignored:
two roots in one project defeat the claim that the path is the index.

All Markdown in the proposal tree must follow the current layout and metadata.

Warnings never change the verdict: they mark checks this snapshot cannot decide.
Exit code 0 when clean, 1 on any issue, 2 on a usage error.
"""

from __future__ import annotations

import argparse
import functools
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

LIFECYCLES = ("proposed", "implemented", "rejected", "archived")
CLASSES = ("feature", "bug-fix", "simplification", "architecture", "process", "testing")

IMPLEMENTED_FORBIDDEN = ("Proposal", "Plan", "Migration plan", "Acceptance criteria")

# Temporary review records are stage markers: the section name states the stage
# it belongs to, so a record left behind after a migration is a contradiction
# rather than a harmless leftover. Archived bodies are frozen and not checked.
REVIEW_SECTION_PROPOSED = "Review"
REVIEW_SECTION_APPROVED = "Review and Verification"

REQUIRED_BY_LIFECYCLE = {
    "proposed": ("Problem", "Design Basis", "Proposal", "Acceptance criteria"),
    "implemented": ("Problem", "Design Basis", "Decision", "Consequences"),
    "rejected": ("Problem", "Design Basis", "Proposal"),
    "archived": (),
}
FORBIDDEN_BY_LIFECYCLE = {
    "proposed": (),
    "implemented": IMPLEMENTED_FORBIDDEN,
    "rejected": (),
    "archived": (),
}

ALLOWED_STATUS_BY_LIFECYCLE = {
    "proposed": ("proposed", "approved"),
    "implemented": ("implemented",),
    "rejected": ("rejected",),
    "archived": ("implemented",),
}

FIX_HINTS = {
    "LAYOUT_SINGULAR_DIR": "merge the singular 'proposal/' directory into 'proposals/<lifecycle>/<class>/'",
    "LAYOUT_INDEX_FILE": "delete the centralized index; the directory paths are the index",
    "LAYOUT_UNKNOWN_CLASS": "move the file under one of: " + ", ".join(CLASSES),
    "LAYOUT_UNKNOWN_LIFECYCLE": "move the file under one of: " + ", ".join(LIFECYCLES),
    "LAYOUT_ARCHIVED_NESTED": "archived records sit at 'archived/<class>/', with no 'implemented' level",
    "LAYOUT_BAD_FILENAME": "rename to '<yyyy-mm-dd-slug>.md' using the first-proposed date",
    "LAYOUT_SINGULAR_SIBLING": "merge or delete the singular 'proposal/' directory next to 'proposals/'",
    "LAYOUT_UNEXPECTED_PATH": "place the file at '{lifecycle}/{class}/yyyy-mm-dd-<slug>.md'",
    "STATUS_MISSING": "add a 'Status: <value>' line before the first '## ' heading",
    "STATUS_UNKNOWN_VALUE": "use 'proposed', 'approved', 'implemented', or 'rejected — <reason>'",
    "STATUS_DUPLICATE": "keep exactly one 'Status:' line before the first '## ' heading",
    "CREATED_MISSING": "add '- **Created**: <YYYY-MM-DD>' to the header block",
    "CREATED_BAD_DATE": "set 'Created' to a real calendar date as YYYY-MM-DD",
    "CLASS_MISSING": "add '- **Class**: <class>' matching the class directory",
    "STATUS_REJECTED_NO_REASON": "write 'Status: rejected — <one-line reason>'",
    "STATUS_PATH_MISMATCH": "align the Status value with the lifecycle directory that holds the file",
    "SKELETON_MISSING_SECTION": "add the required section for this lifecycle",
    "SKELETON_FORBIDDEN_SECTION": "remove the planning-era heading and fold it into '## Consequences'",
    "REVIEW_SECTION_WRONG_STAGE": "move the record to the stage it describes, or remove it once that stage is over",
    "REVIEW_VERDICT_MISSING": "start the review record with '- **Verdict**: PASS', 'REVISE' or 'BLOCK'",
    "APPROVAL_MISSING": "add 'Approved' and 'Delivery' before treating it as authorized",
    "APPROVAL_BAD_DELIVERY": "set 'Delivery' to 'direct' or 'plan'",
    "APPROVAL_BAD_DATE": "write '- **Approved**: YYYY-MM-DD \u2014 <approver>' with a real calendar date",
    "CLASS_FIELD_MISMATCH": "make the '**Class**' field match the class directory",
    "CLASS_UNKNOWN_VALUE": "set '**Class**' to one of: " + ", ".join(CLASSES),
    "ARCHIVE_MISSING_DATE": "insert 'Archived: YYYY-MM-DD' immediately below 'Status: implemented'",
    "ARCHIVE_DATE_MISPLACED": "move 'Archived: YYYY-MM-DD' to the line directly below 'Status: implemented'",
    "LINK_BROKEN_OUTBOUND": "fix or remove the relative link; repair inbound references when a file moved",
    "LINK_OUTSIDE_REPOSITORY": "cross-repository reference: verify it by hand or anchor it inside this repository's own sibling layout",
    "LINK_UNANCHORED_CROSS_PROJECT": "anchor the target at the space root: climb exactly as many levels as separate this file from the space root, then descend through a space-level name such as 'projects/'",
    "LINK_ABSOLUTE_PATH": "use a relative link instead of an absolute path",
    "LINK_SCOPE_MISSING": "pass an existing directory to --link-scope, or omit the flag",
    "REVIEW_FIELD_MISSING": "add '- **Verification**' under the header fields",
    "REVIEW_FIELD_DUPLICATE": "keep at most one 'Review' and one 'Verification' header line",
    "REVIEW_FIELD_INVALID": "Verification uses PENDING or PASS/REVISE/BLOCK \u2014 YYYY-MM-DD; omit Review when unreviewed or use PASS/REVISE/BLOCK \u2014 YYYY-MM-DD with a real date",
    "REVIEW_FIELD_MISMATCH": "align the header verdict with the retained detail section, or remove the detail once its stage is over",
}

_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
_STATUS_RE = re.compile(r"^Status:\s*(.*?)\s*$")
_CLASS_RE = re.compile(r"^- \*\*Class\*\*:\s*(.*?)\s*$")
_CREATED_RE = re.compile(r"^- \*\*Created\*\*:\s*(.*?)\s*$")
_DELIVERY_RE = re.compile(r"^- \*\*Delivery\*\*:\s*(.*?)\s*$")
_APPROVED_RE = re.compile(r"^- \*\*Approved\*\*:\s*(\S.*)$")
_APPROVED_FORMAT_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\s*(?:\u2014|\u2013|---|--)\s*(\S.*?)\s*$")
_ARCHIVED_RE = re.compile(r"^Archived:\s*(\d{4}-\d{2}-\d{2})\s*$")
_FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
_MD_LINK_RE = re.compile(r"\]\(([^)#\s]+?)(?:#[^)]*)?\)")
_TICK_LINK_RE = re.compile(r"`((?:\.{1,2}/)[^`\s]*?\.md)`")
_ABSOLUTE_RE = re.compile(r"file:///|(?<![A-Za-z0-9_.$}~-])(?:/Users/|/Volumes/|/home/|/root/)")
_LINK_SCOPE_SKIP_DIRS = frozenset({"research", "references", "assets", "images"})
_URL_RE = re.compile(r"\b(?:https?://|mailto:)\S+")
_REJECT_REASON_RE = re.compile(r"^rejected\s*(?:—|-{1,2})\s*(\S.*)$")
_REVIEW_FIELD_RE = re.compile(r"^- \*\*Review\*\*:\s*(.*?)\s*$")
_VERIFICATION_FIELD_RE = re.compile(r"^- \*\*Verification\*\*:\s*(.*?)\s*$")
_VERDICT_FIELD_RE = re.compile(r"^(PASS|REVISE|BLOCK)\s+\u2014\s+(\d{4}-\d{2}-\d{2})$")
_SKIP_FIELD_RE = re.compile(r"^SKIPPED\s+\u2014\s+(\d{4}-\d{2}-\d{2})$")
_VERDICT_LINE_RE = re.compile(r"^- \*\*Verdict\*\*:\s*(PASS|REVISE|BLOCK)\s*$")
_SCOPE_PARTIAL_RE = re.compile(r"^- \*\*Scope\*\*:\s*partial\s+\u2014\s+(\S.*)$")
_UNRESOLVED_VERDICTS = ("BLOCK", "REVISE")


class Report:
    def __init__(self) -> None:
        self.issues: list[dict] = []
        self.warnings: list[dict] = []
        self.files = 0
        self.scanned: set[Path] = set()

    def _entry(self, code: str, path: Path, message: str, line: int | None) -> dict:
        return {
            "code": code,
            "path": str(path),
            "line": line,
            "message": message,
            "fix": FIX_HINTS.get(code, ""),
        }

    def add(self, code: str, path: Path, message: str, line: int | None = None) -> None:
        self.issues.append(self._entry(code, path, message, line))

    def warn(self, code: str, path: Path, message: str, line: int | None = None) -> None:
        """Record something the checker cannot decide from its own snapshot.

        A warning never changes the verdict. It exists so a check that is
        genuinely impossible here — a reference into another repository, whose
        files this run cannot see — stays visible without being reported as a
        defect the author must fix.
        """
        self.warnings.append(self._entry(code, path, message, line))

    def as_dict(self) -> dict:
        return {
            "verdict": "FAIL" if self.issues else "PASS",
            "counts": {
                "files": self.files,
                "errors": len(self.issues),
                "warnings": len(self.warnings),
            },
            "issues": self.issues,
            "warnings": self.warnings,
        }


def _header_boundary(text: str) -> int:
    """Index of the first `## ` heading line, or the text length."""
    offset = 0
    for line in text.splitlines(keepends=True):
        if _H2_RE.match(line.rstrip("\n")):
            return offset
        offset += len(line)
    return len(text)


def _fence_aware_lines(text: str):
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        marker = _FENCE_RE.match(line)
        if marker:
            char = marker.group(1)[0]
            if fence is None:
                fence = char
                yield number, line, True
                continue
            if fence == char:
                fence = None
                yield number, line, True
                continue
        yield number, line, fence is not None


def _h2_sections(text: str) -> list[str]:
    names = []
    for _, line, in_fence in _fence_aware_lines(text):
        if in_fence:
            continue
        match = _H2_RE.match(line)
        if match:
            names.append(match.group(1).strip())
    return names


def _line_of(text: str, pattern: re.Pattern) -> tuple[int | None, str | None]:
    for number, line, in_fence in _fence_aware_lines(text):
        if in_fence:
            continue
        match = pattern.match(line)
        if match:
            return number, match.group(1) if match.groups() else ""
    return None, None


def _all_lines_of(text: str, pattern: re.Pattern) -> list[tuple[int, str]]:
    """Every match, so a duplicated field cannot hide behind the first one."""
    hits = []
    for number, line, in_fence in _fence_aware_lines(text):
        if in_fence:
            continue
        match = pattern.match(line)
        if match:
            hits.append((number, match.group(1) if match.groups() else ""))
    return hits


def _is_real_date(value: str) -> bool:
    try:
        date.fromisoformat(value.strip())
    except ValueError:
        return False
    return True


def _has_local_absolute_path(line: str) -> bool:
    """True when the line cites a local absolute path outside any URL.

    A URL path segment is not a local coordinate: `https://example.com/home/x`
    cites a remote document. Matching position-by-position rather than deleting
    URL text keeps a real `/home/...` citation that sits beside a remote link
    from being swallowed along with it.
    """
    spans = [match.span() for match in _URL_RE.finditer(line)]
    for match in _ABSOLUTE_RE.finditer(line):
        if not any(start <= match.start() < end for start, end in spans):
            return True
    return False


@functools.lru_cache(maxsize=None)
def _repository_root(directory: str) -> Path | None:
    """Git top level for a directory, or None when it is outside any repository.

    The checker may only judge the files it can see. A relative target that
    escapes this root points into another repository, whose content this run
    cannot read; treating that as broken would report a guess as a defect.
    Outside a Git repository there is no such boundary, so every relative
    target stays this checker's responsibility.
    """
    try:
        completed = subprocess.run(
            ["git", "-C", directory, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    if completed.returncode != 0:
        return None
    toplevel = completed.stdout.strip()
    if not toplevel:
        return None
    return Path(toplevel).resolve()


@functools.lru_cache(maxsize=None)
def _space_root(directory: str) -> Path | None:
    """Nearest ancestor carrying the space marker, or None outside a space.

    The space root is the one directory whose depth relative to a document does
    not change between a repository checkout and a worktree checkout, which is
    exactly why cross-project links must be written against it.
    """
    current = Path(directory).resolve()
    for candidate in (current, *current.parents):
        if candidate.name == ".wopal-space":
            break  # Runtime fixtures below this directory are not projects of the live space.
        if (candidate / ".wopal-space" / "STRUCTURE.md").is_file():
            return candidate
    return None


def _ascending_segments(target: str) -> tuple[int, str]:
    """Count leading `../` segments and return the first segment after them."""
    ups = 0
    rest = target
    while rest.startswith("../"):
        ups += 1
        rest = rest[3:]
    return ups, rest.split("/", 1)[0] if rest else ""


@functools.lru_cache(maxsize=None)
def _common_git_dir(repository: Path) -> Path | None:
    result = subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True, text=True, check=False,
    )
    return Path(result.stdout.strip()).resolve() if result.returncode == 0 else None


def _registered_ontology(repository: Path | None, space: Path | None) -> Path | None:
    """Recognize the registered checkout or a linked worktree of that same Git repository."""
    if repository is None or space is None:
        return None
    registered = space / ".wopal"
    if _repository_root(str(registered)) != registered:
        return None
    if repository == registered:
        return registered
    common = _common_git_dir(repository)
    return registered if common is not None and common == _common_git_dir(registered) else None


def _anchor_violation(path: Path, target: str) -> str | None:
    """Return a reason when a cross-project target is not space-root anchored.

    A cross-project reference may only be written as "climb to the space root,
    then descend through a space-level name". Any other shape — jumping over the
    space root, or stopping at a bare directory that is not a space-level name —
    is the defect that breaks when the checkout becomes a worktree.
    """
    space = _space_root(str(path.parent))
    if space is None:
        return None
    try:
        here = path.parent.resolve().relative_to(space)
    except ValueError:
        return None
    ups, first = _ascending_segments(target)
    if not first:
        return None
    expected_ups = len(here.parts)
    if ups == expected_ups and (space / first).exists():
        # Climbed to the space root, then descended into a real space-level name.
        return None
    if ups < expected_ups:
        resolved = (path.parent / target.split("#")[0]).resolve()
        if not resolved.is_relative_to(space):
            # Still inside the repository subtree: an ordinary in-repo link.
            repository = _repository_root(str(path.parent))
            if repository is not None and resolved.is_relative_to(repository):
                return None
        return (
            f"cross-project link must climb {expected_ups} level(s) to the space root "
            f"before descending, found {ups}: {target}"
        )
    return (
        f"cross-project link overshoots the space root ({expected_ups} level(s) expected, "
        f"found {ups}): {target}"
    )


def _check_links(path: Path, text: str, report: Report, candidate: Path | None) -> None:
    repository = _repository_root(str(path.parent))
    space = _space_root(str(path.parent))
    registered = _registered_ontology(repository, space)
    coordinate = registered / path.relative_to(repository) if registered and repository else path
    candidate_registered = _registered_ontology(candidate, space) if candidate != repository else registered
    for number, line, in_fence in _fence_aware_lines(text):
        if in_fence:
            continue
        if _has_local_absolute_path(line):
            report.add("LINK_ABSOLUTE_PATH", path, f"absolute path in: {line.strip()[:80]}", number)
            continue
        targets = list(_MD_LINK_RE.findall(line)) + list(_TICK_LINK_RE.findall(line))
        for target in targets:
            target = target.strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if target.startswith("/"):
                report.add("LINK_ABSOLUTE_PATH", path, f"absolute link target: {target}", number)
                continue
            if "://" in target or "*" in target:
                continue
            resolved = (path.parent / target.split("#")[0]).resolve()
            outside_repository = repository is not None and not resolved.is_relative_to(repository)
            ontology_inbound = (
                candidate_registered is not None and candidate != repository
                and resolved.is_relative_to(candidate_registered)
            )
            if outside_repository or ontology_inbound:
                violation = _anchor_violation(coordinate, target)
                if violation:
                    report.add("LINK_UNANCHORED_CROSS_PROJECT", path, violation, number)
                    continue
                resolved = (coordinate.parent / target.split("#")[0]).resolve()
                if candidate_registered and candidate and resolved.is_relative_to(candidate_registered):
                    # Links to the ontology resolve in the checked snapshot, not
                    # in a still-live registered checkout with different records.
                    resolved = candidate / resolved.relative_to(candidate_registered)
                    if not resolved.exists():
                        report.add("LINK_BROKEN_OUTBOUND", path, f"broken relative link in candidate: {target}", number)
                        continue
            if resolved.exists():
                # Confirmed reachable. Whether it sits inside the repository is
                # irrelevant once the target is really there.
                continue
            if outside_repository:
                # The target escapes the repository and is not present in this
                # layout. It may exist in a sibling checkout this run cannot
                # see, so this is not provably a defect: warn and let a human
                # decide.
                report.warn(
                    "LINK_OUTSIDE_REPOSITORY",
                    path,
                    f"cross-repository reference, verified by hand: {target}",
                    number,
                )
                continue
            report.add("LINK_BROKEN_OUTBOUND", path, f"broken relative link: {target}", number)


def _check_link_scope(scope: Path, report: Report, seen: set[Path], candidate: Path | None) -> None:
    """Check every Markdown file in a referring directory for broken links.

    The proposal tree only sees its own files. A design document one level up
    can cite a proposal that was later moved or deleted; without this scan the
    dangling link survives until a human notices. Files already covered by the
    tree scan are skipped so one defect is not reported twice, and historical
    research/reference subdirectories are skipped unless targeted directly.
    """
    for path in sorted(scope.rglob("*.md")):
        rel_parts = path.relative_to(scope).parts[:-1]
        if any(part in _LINK_SCOPE_SKIP_DIRS for part in rel_parts):
            continue
        resolved = path.resolve()
        if candidate and resolved.is_relative_to(candidate / "docs/proposals/archived"):
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        _check_links(path, path.read_text(encoding="utf-8"), report, candidate)


def _section_body(text: str, name: str) -> tuple[int | None, list[str]]:
    """First `## <name>` section: (heading line number, body lines).

    Fenced content is blanked so an example snippet is not read as a record.
    """
    heading: int | None = None
    body: list[str] = []
    for number, line, in_fence in _fence_aware_lines(text):
        if heading is None:
            if in_fence:
                continue
            match = _H2_RE.match(line)
            if match and match.group(1).strip() == name:
                heading = number
            continue
        if in_fence:
            body.append("")
            continue
        if _H2_RE.match(line):
            break
        body.append(line)
    if heading is None:
        return None, []
    return heading, body


def _check_review_records(
    path: Path, text: str, lifecycle: str, status: str, report: Report
) -> None:
    """Stage markers and the verdict line of temporary review records.

    The section name is the stage: `## Review` belongs to an unapproved
    proposal, `## Review and Verification` to an approved one. After approval a
    single `## Review` may temporarily remain for a user-arranged re-review,
    but it must precede the verification detail. Leaving either behind after
    its stage ends is a contradiction the removal steps are meant to prevent,
    so a stale or duplicated record fails here instead of surviving on trust.
    Archived bodies are frozen, and a rejected record is a closed decision whose
    review verdict no longer governs anything, so both are exempt.
    """
    if lifecycle in ("archived", "rejected"):
        return
    if not status:
        return  # an unknown stage cannot host a stage-specific section
    present = _h2_sections(text)
    forbidden: list[str] = []
    allowed: list[str] = []
    if lifecycle == "proposed" and status == "proposed":
        forbidden, allowed = [REVIEW_SECTION_APPROVED], [REVIEW_SECTION_PROPOSED]
    elif lifecycle == "proposed" and status == "approved":
        forbidden, allowed = [], [REVIEW_SECTION_PROPOSED, REVIEW_SECTION_APPROVED]
    else:
        forbidden = [REVIEW_SECTION_PROPOSED, REVIEW_SECTION_APPROVED]
    for name in forbidden:
        if name in present:
            report.add(
                "REVIEW_SECTION_WRONG_STAGE",
                path,
                f"'## {name}' does not belong to a {lifecycle}/{status or 'unknown'} record; "
                "the stage that owned it is over",
            )
    for name in allowed:
        if present.count(name) > 1:
            report.add(
                "REVIEW_SECTION_WRONG_STAGE",
                path,
                f"'## {name}' appears {present.count(name)} times; keep one section for the current stage",
            )
    if (REVIEW_SECTION_PROPOSED in present and REVIEW_SECTION_APPROVED in present
            and present.index(REVIEW_SECTION_PROPOSED) > present.index(REVIEW_SECTION_APPROVED)):
        report.add(
            "REVIEW_SECTION_WRONG_STAGE",
            path,
            "'## Review' must precede '## Review and Verification'; the stages are ordered",
        )
    allowed_present = [name for name in allowed if name in present]
    if not allowed_present:
        return
    for name in allowed_present:
        _check_review_verdict_line(path, text, name, report)


def _check_review_verdict_line(
    path: Path, text: str, name: str, report: Report
) -> None:
    heading_line, body = _section_body(text, name)
    verdict_offset = None
    for offset, line in enumerate(body):
        if line.strip():
            verdict_offset = offset
            break
    verdict_lines = [
        (offset, line.strip())
        for offset, line in enumerate(body)
        if line.strip().startswith("- **Verdict**:")
    ]
    valid = (
        len(verdict_lines) == 1
        and verdict_offset is not None
        and _VERDICT_LINE_RE.match(body[verdict_offset].strip()) is not None
    )
    if not valid:
        line_number = heading_line
        if heading_line is not None and verdict_offset is not None:
            line_number = heading_line + verdict_offset + 1
        report.add(
            "REVIEW_VERDICT_MISSING",
            path,
            f"'## {name}' must start with one '- **Verdict**: PASS | REVISE | BLOCK' line "
            "and contain no other Verdict line",
            line_number,
        )


def _all_sections(text: str) -> list[dict]:
    """Every `## ` section in order, with heading line and body lines.

    `body` keeps blank lines so a position check can tell a truly adjacent
    line from one separated by a blank line or a fenced block; fenced content
    is blanked so example snippets are never read as records.
    """
    sections: list[dict] = []
    current: dict | None = None
    for number, line, in_fence in _fence_aware_lines(text):
        if in_fence:
            if current is not None:
                current["body"].append("")
            continue
        match = _H2_RE.match(line)
        if match:
            if current is not None:
                sections.append(current)
            current = {"name": match.group(1).strip(), "line": number, "body": []}
            continue
        if current is not None:
            current["body"].append(line)
    if current is not None:
        sections.append(current)
    return sections


def _detail_verdict(section: dict) -> str | None:
    for line in section["body"]:
        if line.strip():
            match = _VERDICT_LINE_RE.match(line.strip())
            return match.group(1) if match else None
    return None


def _parse_review_value(value: str) -> tuple[str, str | None]:
    if value == "PENDING":
        return "pending", None
    match = _VERDICT_FIELD_RE.match(value)
    if match and _is_real_date(match.group(2)):
        return "verdict", match.group(1)
    match = _SKIP_FIELD_RE.match(value)
    if match and _is_real_date(match.group(1)):
        return "skipped", None
    return "invalid", None


def _check_review_fields(
    path: Path,
    header: str,
    text: str,
    lifecycle: str,
    status: str,
    report: Report,
    require_fields: bool,
) -> None:
    """Validate optional Review and required Verification headers and details.

    Under `require_fields`, `Verification` is required while `Review` stays
    optional (omit when unreviewed; when present, only real verdicts
    `PASS / REVISE / BLOCK — YYYY-MM-DD` are allowed). Default tree scans stay
    compatible with historical documents lacking `Verification` or carrying
    legacy `Review: PENDING` / `SKIPPED — YYYY-MM-DD`, while still validating
    present fields. Archived bodies are frozen and stay exempt. Closed
    `rejected/` records stay compatible in default tree scans, but an explicit
    `--require-review-fields` check validates the file's fields without adding
    a lifecycle stage rule of its own.
    """
    if lifecycle == "archived" or (lifecycle == "rejected" and not require_fields):
        return
    hits = {
        "Review": _all_lines_of(header, _REVIEW_FIELD_RE),
        "Verification": _all_lines_of(header, _VERIFICATION_FIELD_RE),
    }
    parsed: dict[str, tuple[str, str | None] | None] = {}
    for name, found in hits.items():
        if name == "Review":
            allowed = "PASS/REVISE/BLOCK \u2014 YYYY-MM-DD (or omit when unreviewed)"
        else:
            allowed = "PENDING or PASS/REVISE/BLOCK \u2014 YYYY-MM-DD"
        if len(found) > 1:
            report.add(
                "REVIEW_FIELD_DUPLICATE",
                path,
                f"{len(found)} '**{name}**' header lines; keep at most one",
                found[1][0],
            )
            parsed[name] = None
            continue
        if not found:
            if require_fields and name == "Verification":
                report.add(
                    "REVIEW_FIELD_MISSING",
                    path,
                    f"missing '- **{name}**' header; expected {allowed}",
                )
            parsed[name] = None
            continue
        line_number, raw = found[0]
        kind, verdict = _parse_review_value(raw)
        if (
            kind == "invalid"
            or (name == "Verification" and kind == "skipped")
            or (name == "Review" and require_fields and kind in ("pending", "skipped"))
        ):
            report.add(
                "REVIEW_FIELD_INVALID",
                path,
                f"'**{name}**' must be {allowed} with a real date; found '{raw}'",
                line_number,
            )
            parsed[name] = None
        else:
            parsed[name] = (kind, verdict)

    sections = _all_sections(text)
    review = [s for s in sections if s["name"] == REVIEW_SECTION_PROPOSED]
    verification = [s for s in sections if s["name"] == REVIEW_SECTION_APPROVED]
    review_line = hits["Review"][0][0] if len(hits["Review"]) == 1 else None
    verification_line = (
        hits["Verification"][0][0] if len(hits["Verification"]) == 1 else None
    )

    def mismatch(message: str, line: int | None = None) -> None:
        report.add("REVIEW_FIELD_MISMATCH", path, message, line)

    review_field = parsed.get("Review")
    verification_field = parsed.get("Verification")
    review_section = review[0] if len(review) == 1 else None
    verification_section = verification[0] if len(verification) == 1 else None

    # Review field against stage and retained detail.
    if review_field is None:
        if require_fields and review_section is not None and not hits["Review"]:
            mismatch(
                "'## Review' detail requires a matching '- **Review**: "
                "PASS | REVISE | BLOCK \u2014 YYYY-MM-DD' header",
                review_section["line"],
            )
    else:
        kind, verdict = review_field
        if kind == "pending":
            if review_section is not None:
                mismatch(
                    "Review is PENDING but a '## Review' detail is present",
                    review_line,
                )
            if lifecycle == "proposed" and status == "approved":
                mismatch(
                    "Review cannot stay PENDING after approval; omit Review if "
                    "unreviewed or record the verdict",
                    review_line,
                )
        elif kind == "skipped":
            if review_section is not None:
                mismatch(
                    "Review is SKIPPED but a '## Review' detail is present",
                    review_line,
                )
        elif kind == "verdict":
            if review_section is not None:
                actual = _detail_verdict(review_section)
                if actual != verdict:
                    mismatch(
                        f"Review header '{verdict}' does not match the '## Review' "
                        f"verdict '{actual}'",
                        review_line,
                    )
            elif verdict in _UNRESOLVED_VERDICTS and lifecycle == "proposed":
                mismatch(
                    f"Review '{verdict}' requires a retained '## Review' detail; "
                    "an unresolved pre-implementation review cannot stand without its basis",
                    review_line,
                )

    # Verification field against stage and retained detail.
    if verification_field is not None:
        kind, verdict = verification_field
        if lifecycle == "proposed" and status == "proposed":
            if kind != "pending":
                mismatch(
                    "Verification must be PENDING until the proposal is approved",
                    verification_line,
                )
        elif lifecycle == "proposed" and status == "approved":
            if kind == "verdict":
                if verification_section is None:
                    mismatch(
                        "Verification verdict requires a matching "
                        "'## Review and Verification' detail",
                        verification_line,
                    )
                else:
                    actual = _detail_verdict(verification_section)
                    if actual != verdict:
                        mismatch(
                            f"Verification header '{verdict}' does not match the "
                            f"'## Review and Verification' verdict '{actual}'",
                            verification_line,
                        )
                    else:
                        scope_issue = _partial_scope_issue(verification_section)
                        if scope_issue is not None:
                            mismatch(scope_issue, verification_line)
                        elif _has_partial_scope(verification_section):
                            mismatch(
                                "a partial-scope detail cannot back a whole-proposal "
                                "Verification verdict",
                                verification_line,
                            )
            elif kind == "pending":
                if verification_section is not None:
                    scope_issue = _partial_scope_issue(verification_section)
                    if scope_issue is not None:
                        mismatch(scope_issue, verification_line)
                    elif not _has_partial_scope(verification_section):
                        mismatch(
                            "a retained '## Review and Verification' detail with "
                            "Verification PENDING must declare "
                            "'- **Scope**: partial \u2014 <what this round covers>'",
                            verification_line,
                        )
        elif lifecycle == "implemented":
            if kind == "pending":
                mismatch(
                    "Verification cannot stay PENDING on an implemented proposal",
                    verification_line,
                )
        elif lifecycle == "proposed":
            # Unknown status handled elsewhere; keep any present detail consistent.
            if verification_section is not None and kind == "verdict":
                if _detail_verdict(verification_section) != verdict:
                    mismatch(
                        f"Verification header '{verdict}' does not match the "
                        "'## Review and Verification' verdict "
                        f"'{_detail_verdict(verification_section)}'",
                        verification_line,
                    )

    if lifecycle == "implemented":
        if review_field is not None:
            kind, verdict = review_field
            if kind == "pending":
                mismatch(
                    "Review cannot stay PENDING on an implemented proposal",
                    review_line,
                )
            elif kind == "verdict" and verdict in _UNRESOLVED_VERDICTS:
                mismatch(
                    f"Review cannot be '{verdict}' on an implemented proposal; "
                    "record the passing review or omit Review if unreviewed",
                    review_line,
                )
        if verification_field is not None:
            kind, verdict = verification_field
            if kind == "verdict" and verdict in _UNRESOLVED_VERDICTS:
                mismatch(
                    f"Verification cannot be '{verdict}' on an implemented proposal; "
                    "record the passing verification after review findings are resolved",
                    verification_line,
                )
    elif lifecycle == "proposed" and status == "proposed":
        if verification_section is not None:
            # The stage check reports the section; a present Verification
            # PENDING header still contradicts a retained detail.
            if verification_field is not None and verification_field[0] == "pending":
                mismatch(
                    "Verification is PENDING but a '## Review and Verification' "
                    "detail is present",
                    verification_line,
                )


_SCOPE_FIELD_RE = re.compile(r"^- \*\*Scope\*\*:")


def _partial_scope_issue(section: dict) -> str | None:
    """Why a partial-scope declaration is malformed or misplaced, or None.

    Only a real top-level `- **Scope**:` field line is a declaration; prose in
    findings that merely quotes the format is not. The canonical partial
    record is one `- **Scope**: partial — <covered range>` line directly after
    the Verdict line in the raw section body (no blank line or fenced block in
    between). A Scope field elsewhere, a second one, or a non-canonical dash is
    a format defect, never a pass.
    """
    body = section["body"]
    scope_indexes = [
        index
        for index, line in enumerate(body)
        if _SCOPE_FIELD_RE.match(line)
    ]
    if not scope_indexes:
        return None
    if len(scope_indexes) > 1:
        return "a review detail may declare only one '- **Scope**: partial — <covered range>' line"
    index = scope_indexes[0]
    if not _SCOPE_PARTIAL_RE.match(body[index]):
        return (
            "a partial-scope line must read '- **Scope**: partial — <covered range>' "
            "with an em dash and a non-empty range"
        )
    expected = None
    for position, line in enumerate(body):
        if line.strip():
            expected = position
            break
    if expected is None or index != expected + 1:
        return (
            "the partial-scope line must sit directly after '- **Verdict**:' "
            "and before the findings"
        )
    return None


def _has_partial_scope(section: dict) -> bool:
    return any(_SCOPE_FIELD_RE.match(line) for line in section["body"])



def _check_skeleton(path: Path, text: str, lifecycle: str, report: Report) -> None:
    if lifecycle == "archived":
        return
    present = _h2_sections(text)
    required = REQUIRED_BY_LIFECYCLE[lifecycle]
    for name in required:
        if name not in present:
            report.add("SKELETON_MISSING_SECTION", path, f"missing required section '## {name}'")
    for name in FORBIDDEN_BY_LIFECYCLE[lifecycle]:
        if name in present:
            report.add("SKELETON_FORBIDDEN_SECTION", path, f"forbidden planning-era section '## {name}'")


def _check_authorization(path: Path, header: str, status: str, report: Report) -> None:
    if status != "approved":
        return
    checks = (
        ("Approved", _APPROVED_RE, "missing '- **Approved**: <date> — <approver>'"),
        ("Delivery", _DELIVERY_RE, "missing '- **Delivery**: direct | plan'"),
    )
    for _, pattern, message in checks:
        found = False
        for number, line, in_fence in _fence_aware_lines(header):
            if in_fence:
                continue
            if pattern.match(line):
                found = True
                break
        if not found:
            report.add("APPROVAL_MISSING", path, message)
    delivery_line, delivery = _line_of(header, _DELIVERY_RE)
    if delivery is not None and delivery not in ("direct", "plan"):
        report.add(
            "APPROVAL_BAD_DELIVERY",
            path,
            f"'Delivery' must be 'direct' or 'plan', found '{delivery}'",
            delivery_line,
        )

    approved_line, approved = _line_of(header, _APPROVED_RE)
    if approved is not None:
        # Shape only. A well-formed record still proves nothing about consent;
        # that lives in the conversation, never in this file.
        match = _APPROVED_FORMAT_RE.match(approved)
        if match is None or not _is_real_date(match.group(1)):
            report.add(
                "APPROVAL_BAD_DATE",
                path,
                "'Approved' needs a real 'YYYY-MM-DD — <approver>' value, "
                f"found '{approved}'",
                approved_line,
            )


def _archived_date_is_adjacent(text: str, status_line: int | None) -> bool:
    """`Archived: YYYY-MM-DD` must sit on the line right below `Status: implemented`.

    Archiving writes exactly one line and nothing else, so the pair is the
    frozen metadata stamp. A date somewhere else in the header is a different
    claim, not a cosmetic difference.
    """
    if status_line is None:
        return False
    lines = text.splitlines()
    index = status_line  # 0-based position of the following line
    if index >= len(lines):
        return False
    match = _ARCHIVED_RE.match(lines[index])
    return bool(match) and _is_real_date(match.group(1))


def inspect_file(path: Path, lifecycle: str, class_dir: str, report: Report,
                 candidate: Path | None, require_fields_for: set[Path] | None = None,
                 *, document: str | None = None, check_links: bool = True) -> dict:
    report.scanned.add(path.resolve())
    text = path.read_text(encoding="utf-8") if document is None else document
    header = text[: _header_boundary(text)]

    status_hits = _all_lines_of(header, _STATUS_RE)
    status_line, status = status_hits[0] if status_hits else (None, None)
    class_line, class_value = _line_of(header, _CLASS_RE)
    created_line, created_value = _line_of(header, _CREATED_RE)

    report.files += 1

    if status_line is None:
        report.add("STATUS_MISSING", path, "no 'Status:' line in the header block")
        status = ""
    elif len(status_hits) > 1:
        report.add(
            "STATUS_DUPLICATE",
            path,
            f"{len(status_hits)} 'Status:' lines in the header; a record has exactly one state",
            status_hits[1][0],
        )
    elif status not in ("proposed", "approved", "implemented") and not status.startswith("rejected"):
        report.add(
            "STATUS_UNKNOWN_VALUE",
            path,
            f"unknown Status value '{status}'",
            status_line,
        )
        status = ""

    if status.startswith("rejected"):
        if not _REJECT_REASON_RE.match(status):
            report.add(
                "STATUS_REJECTED_NO_REASON",
                path,
                "a rejected proposal needs 'Status: rejected — <one-line reason>'",
                status_line,
            )

    normalized = "rejected" if status.startswith("rejected") else status
    allowed = ALLOWED_STATUS_BY_LIFECYCLE[lifecycle]
    if normalized and normalized not in allowed:
        report.add(
            "STATUS_PATH_MISMATCH",
            path,
            f"Status '{normalized}' is not allowed under '{lifecycle}/' "
            f"(allowed: {', '.join(allowed)})",
            status_line,
        )

    if class_value is None:
        report.add(
            "CLASS_MISSING",
            path,
            "no '- **Class**: <class>' field; without it the class check has nothing to compare",
        )
    elif class_value not in CLASSES:
        report.add("CLASS_UNKNOWN_VALUE", path, f"unknown Class value '{class_value}'", class_line)
    elif class_dir and class_value != class_dir:
        report.add(
            "CLASS_FIELD_MISMATCH",
            path,
            f"Class '{class_value}' does not match directory '{class_dir}'",
            class_line,
        )

    if created_value is None:
        report.add("CREATED_MISSING", path, "no '- **Created**: <YYYY-MM-DD>' field")
    elif not _is_real_date(created_value):
        report.add(
            "CREATED_BAD_DATE",
            path,
            f"'Created' must be a real date as YYYY-MM-DD, found '{created_value}'",
            created_line,
        )

    facts = {
        "status": normalized,
        **{key: _line_of(header, pattern)[1] for key, pattern in (
            ("review", _REVIEW_FIELD_RE), ("verification", _VERIFICATION_FIELD_RE),
            ("approved", _APPROVED_RE), ("delivery", _DELIVERY_RE),
        )},
    }
    if lifecycle == "archived":
        if not _archived_date_is_adjacent(text, status_line):
            report.add(
                "ARCHIVE_MISSING_DATE"
                if _line_of(header, _ARCHIVED_RE)[0] is None
                else "ARCHIVE_DATE_MISPLACED",
                path,
                "archived record needs 'Archived: YYYY-MM-DD' on the line "
                "directly below 'Status: implemented'",
            )
        return facts

    _check_skeleton(path, text, lifecycle, report)
    _check_authorization(path, header, normalized, report)
    _check_review_records(path, text, lifecycle, normalized, report)
    _check_review_fields(
        path, header, text, lifecycle, normalized, report,
        bool(require_fields_for and path.resolve() in require_fields_for),
    )
    if check_links:
        _check_links(path, text, report, candidate)
    return facts


def validate_proposal_file(path: Path, *, document: str | None = None) -> dict:
    """Validate one proposal and return the same header facts used by the gate.

    For a historical Git document, validate its text and layout, not links
    against a different live checkout. The caller owns snapshot identity.
    """
    lifecycle, class_dir = path.parent.parent.name, path.parent.name
    match = _FILENAME_RE.match(path.name)
    if (lifecycle not in ALLOWED_STATUS_BY_LIFECYCLE or class_dir not in CLASSES
            or match is None or not _is_real_date(match.group(1))):
        raise ValueError("Invalid proposal layout")
    report = Report()
    text = path.read_text(encoding="utf-8") if document is None else document
    facts = inspect_file(path, lifecycle, class_dir, report, None,
                         document=text, check_links=document is None)
    if report.issues:
        raise ValueError("Proposal invalid: " + ", ".join(
            sorted({issue["code"] for issue in report.issues})))
    detail = next((section for section in _all_sections(text)
                   if section["name"] == REVIEW_SECTION_APPROVED), None)
    facts["verification_verdict"] = (_detail_verdict(detail) if detail else
                                    _parse_review_value(facts["verification"] or "")[1])
    facts["verification_partial"] = bool(detail and _has_partial_scope(detail))
    return facts


def inspect_lifecycle_dir(root: Path, lifecycle: str, report: Report,
                          candidate: Path | None,
                          require_fields_for: set[Path] | None = None) -> None:
    base = root / lifecycle
    for path in sorted(base.rglob("*.md")):
        parts = path.relative_to(base).parts

        if lifecycle == "archived" and parts and parts[0] == "implemented":
            report.add(
                "LAYOUT_ARCHIVED_NESTED",
                path,
                f"archived records carry no 'implemented' level: {path.relative_to(root)}",
            )
            continue

        if len(parts) != 2:
            report.add(
                "LAYOUT_UNEXPECTED_PATH",
                path,
                f"expected '{lifecycle}/<class>/<yyyy-mm-dd-slug>.md', found "
                f"'{path.relative_to(root)}'",
            )
            continue

        class_dir, filename = parts
        if class_dir not in CLASSES:
            report.add(
                "LAYOUT_UNKNOWN_CLASS",
                path,
                f"unknown class directory '{class_dir}'",
            )
            continue

        filename_match = _FILENAME_RE.match(filename)
        if filename_match is None:
            report.add(
                "LAYOUT_BAD_FILENAME",
                path,
                f"filename '{filename}' must be '<yyyy-mm-dd-slug>.md'",
            )
        elif not _is_real_date(filename_match.group(1)):
            report.add(
                "LAYOUT_BAD_FILENAME",
                path,
                f"filename date '{filename_match.group(1)}' is not a real calendar date",
            )

        inspect_file(path, lifecycle, class_dir, report, candidate, require_fields_for)


def inspect_tree(root: Path, report: Report, candidate: Path | None,
                 require_fields_for: set[Path] | None = None) -> None:
    for entry in sorted(root.iterdir()):
        if entry.name == "INDEX.md":
            report.add(
                "LAYOUT_INDEX_FILE",
                entry,
                "a centralized INDEX.md duplicates the directory layout",
            )
            continue
        if not entry.is_dir():
            if entry.suffix == ".md":
                report.add("LAYOUT_UNEXPECTED_PATH", entry,
                           "Markdown proposal must be inside a lifecycle and class directory")
            continue

        if entry.name == "proposal":
            for path in sorted(entry.rglob("*.md")):
                report.add(
                    "LAYOUT_SINGULAR_DIR",
                    path,
                    f"singular 'proposal/' directory must be 'proposals/': {path.relative_to(root)}",
                )
            continue

        if entry.name not in LIFECYCLES:
            for path in sorted(entry.rglob("*.md")):
                report.add(
                    "LAYOUT_UNKNOWN_LIFECYCLE",
                    path,
                    f"unknown lifecycle directory '{entry.name}'",
                )
            continue

        inspect_lifecycle_dir(root, entry.name, report, candidate, require_fields_for)


def _resolve_root(raw: str) -> tuple[Path | None, Path | None]:
    """Resolve the tree root, reporting a competing singular sibling.

    A parent directory is a documented entry point: pass `docs/` and the tree at
    `docs/proposals/` is used. That convenience must not hide a second, competing
    root at `docs/proposal/`, which would leave two indexes in one project.
    """
    root = Path(raw).expanduser().resolve()
    if not root.is_dir():
        return None, None
    if root.name != "proposals" and (root / "proposals").is_dir():
        sibling = root / "proposal"
        return root / "proposals", (sibling if sibling.is_dir() else None)
    return root, None


def _print_human(report: Report, root: Path) -> None:
    data = report.as_dict()
    print(f"Proposal tree verification: {root}")
    print("=" * 60)
    print(f"  Files checked: {data['counts']['files']}")
    for issue in report.issues:
        location = issue["path"] if issue["line"] is None else f"{issue['path']}:{issue['line']}"
        print(f"  FAIL: [{issue['code']}] {location}: {issue['message']}")
        if issue["fix"]:
            print(f"        fix: {issue['fix']}")
    for warning in report.warnings:
        location = warning["path"] if warning["line"] is None else f"{warning['path']}:{warning['line']}"
        print(f"  WARN: [{warning['code']}] {location}: {warning['message']}")
        if warning["fix"]:
            print(f"        note: {warning['fix']}")
    if not report.issues:
        print("  OK: layout, status, skeleton, authorization, archive metadata and links all agree")
    print("=" * 60)
    print("RESULT:", data["verdict"])


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="verify-proposals.py",
        description="Verify a Business Proposal tree (single-snapshot static checks).",
    )
    parser.add_argument("root", help="proposals root, or a directory containing one")
    parser.add_argument("--json", action="store_true", dest="as_json", help="machine-readable output")
    parser.add_argument(
        "--link-scope",
        action="append",
        default=[],
        metavar="DIR",
        help="extra directory whose Markdown may cite proposal paths (repeatable)",
    )
    parser.add_argument(
        "--require-review-fields",
        metavar="PATH",
        default=None,
        help="check this one non-archived proposal as a new-format document "
             "requiring Verification and validating optional Review (resolved from cwd)",
    )
    args = parser.parse_args(argv)

    root, singular_sibling = _resolve_root(args.root)
    if root is None:
        message = f"root not found or not a directory: {args.root}"
        if args.as_json:
            print(json.dumps({"verdict": "FAIL", "counts": {"files": 0, "errors": 1},
                              "issues": [{"code": "ROOT_MISSING", "path": args.root, "line": None,
                                          "message": message, "fix": "pass the proposals directory"}]}, indent=2))
        else:
            print(f"ERROR: {message}", file=sys.stderr)
        return 2

    report = Report()
    if singular_sibling is not None:
        for path in sorted(singular_sibling.rglob("*.md")):
            report.add(
                "LAYOUT_SINGULAR_SIBLING",
                path,
                f"singular 'proposal/' sits next to 'proposals/': "
                f"{path.relative_to(singular_sibling.parent)}",
            )
    require_fields_for: set[Path] | None = None
    if args.require_review_fields is not None:
        target = Path(args.require_review_fields).expanduser()
        if not target.is_absolute():
            target = (Path.cwd() / target)
        try:
            resolved = target.resolve(strict=True)
        except (OSError, RuntimeError):
            resolved = None
        if resolved is None or not resolved.is_file():
            print(
                f"ERROR: --require-review-fields target is not an existing proposal file: "
                f"{args.require_review_fields}",
                file=sys.stderr,
            )
            return 2
        try:
            rel = resolved.relative_to(root.resolve())
        except ValueError:
            rel = None
        parts = rel.parts if rel is not None else ()
        if rel is None or len(parts) != 3 or parts[0] not in ("proposed", "implemented", "rejected") \
                or parts[1] not in CLASSES or not parts[2].endswith(".md"):
            print(
                "ERROR: --require-review-fields must name one non-archived proposal inside "
                f"the checked tree: {args.require_review_fields}",
                file=sys.stderr,
            )
            return 2
        require_fields_for = {resolved}

    candidate = _repository_root(str(root))
    inspect_tree(root, report, candidate, require_fields_for)

    for raw_scope in args.link_scope:
        scope = Path(raw_scope).expanduser().resolve()
        if not scope.is_dir():
            report.add(
                "LINK_SCOPE_MISSING",
                scope,
                f"--link-scope directory not found: {raw_scope}",
            )
            continue
        _check_link_scope(scope, report, report.scanned, candidate)

    if args.as_json:
        print(json.dumps(report.as_dict(), indent=2))
    else:
        _print_human(report, root)
    return 1 if report.issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
