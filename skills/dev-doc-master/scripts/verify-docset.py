#!/usr/bin/env python3
"""Verify a documentation set against the dev-doc-master consistency rules.

Usage:
  python3 verify-docset.py <docs-dir> [--main DESIGN.md] [--strict] [--check-sync [--base <git-ref>] [--pure-refactor <reason>]]

Severity tiers:
  - FAIL: Hard structural or contract-hygiene violation; always exits 1.
  - WARN: High-signal drift or hygiene issue; exits 0 by default, exits 1 with --strict.
  - WARN (advisory): Informational guidance (e.g. >500 lines, legacy Key Decisions); never fails.

Checks:
  1. Discover sub-documents (DESIGN-*.md / PRD-*.md) on disk and verify every sub-document header carries a parent link to the main document (main header Sub-DESIGNs enumeration is retired and unchecked).
  2. No absolute paths (file:/// or /Users/... or /Volumes/...) in any .md.
  3. Relative links resolve to existing files, and #anchor fragments resolve to existing headings (WARN on broken anchor).
  4. End section (References, optional; legacy Reference Documents also recognized) contains no header duplicates (FAIL) and no same-project DESIGN/PRD, proposals, or AGENTS.md files (WARN).
  5. No process-state or status-leakage vocabulary outside code blocks/inline code (已废弃/已放弃/不再执行/历史机制/待修/deprecated/moved from/no longer/WIP/TBD/TODO/open issue).
  6. Every document header carries a valid Updated date (YYYY-MM-DD).
  7. Header field names come from the fixed English vocabulary.
  8. Every document's Status is Draft / Proposed / Active.
  9. Every discovered sub-document is linked from the main document body outside References (no orphan sub-DESIGNs).
 10. No unreplaced template placeholders or completely empty table skeleton rows.
 11. Non-empty ## sections (unless immediately followed by a ### subsection with content) and required boundaries on Project/Active Module DESIGNs.
 12. Section headings (##..######) use English and have no chapter numbering.
 13. No links or file references to transient proposals (`proposals/proposed/.../*.md` or `proposals/rejected/.../*.md`); only `proposals/implemented/` and `proposals/archived/` may be linked from design-set documents.
 14. Source Carrier paths in main DESIGN.md and backticked repo-relative source file paths exist on disk (WARN).
 15. Optional (--check-sync): map changed code paths via Module Architecture's Source Carrier column and require owning DESIGN updates unless --pure-refactor is justified; warn on large DESIGN shrinkage (>=40% and >=50 lines net deleted).
 16. Optional GLOSSARY.md is scanned as a companion and must be registered in the owning main DESIGN or PRD header.

Exit code 0 on pass, 1 on any failure (or any non-advisory WARN when --strict is set). Prints a report.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

# High-signal process-state vocabulary. These mark historical/process narration in
# design docs. Lower-signal terms like 迁移 (data/config migration) and legacy
# (release taxonomy) are legitimate domain vocabulary and deliberately excluded.
PROCESS_STATE_TERMS = [
    "已废弃", "已放弃", "不再执行", "历史机制", "原方案已废弃", "原实现已废弃",
    "待修", "待修复",
    "deprecated", "moved from", "no longer",
]
PROCESS_STATE_WORD_RES = [
    ("WIP", re.compile(r"\bWIP\b")),
    ("TBD", re.compile(r"\bTBD\b")),
    ("TODO", re.compile(r"\bTODO\b")),
    ("open issue", re.compile(r"\bopen issue\b", re.IGNORECASE)),
]

# Unreplaced template placeholders copied straight from templates/*.md.
TEMPLATE_PLACEHOLDERS = (
    "# <Project Name>",
    "# <Product Name>",
    "# DESIGN — <Topic or Module>",
    "Updated**: YYYY-MM-DD",
    "<parent-design-path or N/A>",
    "<parent-product-prd-path or N/A>",
    "<product-design-path or N/A>",
    "<product-prd-path or N/A>",
    "<ASCII architecture diagram>",
    "## <Topic or Module Overview>",
    "## <Domain Concept or Core Mechanism 1..N>",
    "## <Cross-Cutting Mechanism>",
    "<yyyy-mm-dd-slug>",
    "<decision>",
    "<settled conclusion and concise rationale>",
    "<reference-only material; never repeat Parent, Parent Architecture, or Parent Product>",
    "<external-source>",
    "<what this external specification, upstream repo, or cross-repo doc contributes>",
    "<prd-path>",
    "<canonical term>",
    "<one or two sentences defining the concept and its relevant relationships>",
    "<optional actual ambiguity or link to owning contract>",
    "<product or project domain>",
    "<标准术语>",
    "<一至两句定义概念及相关概念关系>",
    "<可选的真实歧义或所属契约链接>",
    "<产品或项目领域>",
)

_EMPTY_TABLE_ROW_RE = re.compile(r"^\|\s*(?:\|\s*)+$")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
_H2_PLUS_RE = re.compile(r"^#{2,6}\s+(.+?)\s*$")
_H3_PLUS_RE = re.compile(r"^#{3,6}\s+(.+?)\s*$")
_ANY_HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*$")
_NUMBERED_HEADING_RE = re.compile(r"^\d+(?:\.\d+)*[\.\)、]\s*")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_INLINE_CODE_RE = re.compile(r"`[^`]*`")

# Project/module present-state DESIGNs carry exactly two mandatory anchors. Every
# other section is conditional on what the module actually has: an interfaces
# section only where callers exist, a state model only where durable state exists
# (otherwise one "stateless" sentence), and references only for external sources.
MANDATORY_MODULE_ANCHORS = (
    "Overview and Scope",
    "Business Rules and Failure Boundaries",
)
MANDATORY_MODULE_ANCHOR_ALIASES = {
    "Business Rules and Failure Boundaries": (
        "Business Rules and Failure Boundaries",
        "Business Rules & Failure Boundaries",
    ),
}
_TEST_PATH_RE = re.compile(
    r"(?:^|/)(?:test|tests|__tests__)/|\.(?:test|spec)\.[^/]+$|_test\.[^/]+$",
    re.IGNORECASE,
)


def fail(report, *lines):
    for line in lines:
        report.append(f"  FAIL: {line}")


def warn(report, *lines):
    for line in lines:
        report.append(f"  WARN: {line}")


def advisory(report, *lines):
    """Informational warning that never fails, even under --strict."""
    for line in lines:
        report.append(f"  WARN (advisory): {line}")


# Design-set documents only: DESIGN*.md, PRD*.md, BRANDING*, API-CONTRACT*, GLOSSARY.md.
# Excludes PLAN-TODOS.md (task lists), TODO.md, research/, and other auxiliary material.
_DESIGN_DOC_RE = re.compile(r"^(?:(DESIGN|PRD|BRANDING|API-CONTRACT)[\w-]*|GLOSSARY)\.md$")


def _doc_files(doc_dir):
    """Top-level design-set documents only.
    Excludes research/, references/, assets/, and task-list docs (PLAN-*.md, TODO.md)."""
    skip_dirs = {"research", "references", "assets", "images"}
    for p in sorted(Path(doc_dir).glob("*.md")):
        if any(part in skip_dirs for part in p.parts):
            continue
        if not _DESIGN_DOC_RE.match(p.name):
            continue
        yield p


def _iter_lines_with_fence_state(text):
    """Yield (line_number, line_text, in_fence) across a document."""
    fence_char = None
    for idx, line in enumerate(text.splitlines(), 1):
        m = _FENCE_RE.match(line)
        if m:
            marker = m.group(1)[0]
            if fence_char is None:
                fence_char = marker
                yield idx, line, True
                continue
            elif fence_char == marker:
                yield idx, line, True
                fence_char = None
                continue
        yield idx, line, (fence_char is not None)


def _split_non_ref_text(text, *, skip_header=False):
    """Return text before ## References (or legacy ## Reference Documents / ## 参考文档, ignoring fenced blocks).

    `skip_header=True` drops everything before the first level-2 heading. Header
    fields bind documents through lineage (`Parent`, `Parent Architecture`) and
    must never satisfy the body-reachability rule: a sub-document that is only
    named in the main header is an orphan, and counting the header as body would
    hide exactly that defect.
    """
    kept = []
    seen_h2 = False
    for _, line, in_fence in _iter_lines_with_fence_state(text):
        if not in_fence and _H2_RE.match(line):
            seen_h2 = True
        if skip_header and not (seen_h2 or in_fence):
            continue
        if not in_fence and line.strip() in ("## References", "## Reference Documents", "## 参考文档"):
            break
        kept.append(line)
    return "\n".join(kept)


def _find_git_root(doc_dir):
    """Return enclosing git repository root Path, or None when not in a git repo."""
    top = subprocess.run(
        ["git", "-C", str(doc_dir), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
    )
    if top.returncode != 0:
        return None
    return Path(top.stdout.strip()).resolve()


def discover_subdesigns(doc_dir, main_name, report):
    """Verify the main document exists and discover sub-documents on disk.

    Main DESIGNs (product and project alike) no longer list `Sub-DESIGNs` in
    their headers; sub-documents identify themselves by filename and `Parent`.
    """
    prefix = "PRD-" if main_name.startswith("PRD") else "DESIGN-"
    sub_files = sorted(
        p.name for p in Path(doc_dir).glob(f"{prefix}*.md")
        if p.parent == Path(doc_dir)
    )
    main_path = Path(doc_dir) / main_name
    if not main_path.exists():
        fail(report, f"main document {main_name} not found")
        return sub_files

    report.append(f"  OK: Discovered {len(sub_files)} sub-documents for {main_name}")
    return sub_files


_MD_TARGET_RE = re.compile(r"\]\(([^)#]+?)(?:#[^)]*)?\)")
_MD_FULL_TARGET_RE = re.compile(r"\]\(([^)\s]+)\)")
_MD_LINK_RE = re.compile(r"\[[^\]]*\]\([^)]*\)")
_REL_TICK_RE = re.compile(r"`((?:\.{1,2}/)[^`\s]*?\.md)`")
_COMPANION_RE = re.compile(r"^>\s*\*\*Companion Documents\*\*:\s*(.*)$")


def _relative_targets(line):
    """Extract actual link destinations, never Markdown display labels."""
    yield from _MD_TARGET_RE.findall(line)
    yield from _REL_TICK_RE.findall(_MD_LINK_RE.sub("", line))


def _companion_targets(value):
    """Companion paths are document-relative, including bare local names."""
    yield from _relative_targets(value)
    prose = _MD_LINK_RE.sub("", value)
    for match in _LINK_RE.finditer(prose):
        yield match.group(1) or match.group(2)


def _github_slug(heading_text):
    """Approximate GitHub Markdown heading slug for #anchor validation."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading_text)
    text = text.replace("`", "").replace("*", "").replace("_", "")
    text = text.strip().lower()
    # Keep word chars (including Unicode letters/digits), spaces, and hyphens
    text = re.sub(r"[^\w\s-]", "", text)
    text = text.replace(" ", "-")
    return text


def _collect_heading_anchors(md_path, cache):
    """Return the set of GitHub-style heading anchors in a Markdown file."""
    resolved = md_path.resolve()
    if resolved in cache:
        return cache[resolved]
    anchors = set()
    counts = {}
    try:
        text = resolved.read_text(encoding="utf-8")
    except OSError:
        cache[resolved] = anchors
        return anchors
    for _, line, in_fence in _iter_lines_with_fence_state(text):
        if in_fence:
            continue
        m = _ANY_HEADING_RE.match(line)
        if not m:
            continue
        base = _github_slug(m.group(1))
        if not base:
            continue
        count = counts.get(base, 0)
        slug = base if count == 0 else f"{base}-{count}"
        counts[base] = count + 1
        anchors.add(slug)
    cache[resolved] = anchors
    return anchors


def check_glossary_registration(doc_dir, report):
    """Require a real companion target for an existing local glossary."""
    glossary = Path(doc_dir) / "GLOSSARY.md"
    registered = False
    for name in ("DESIGN.md", "PRD.md"):
        main = Path(doc_dir) / name
        if not main.is_file():
            continue
        header = main.read_text(encoding="utf-8").split("##", 1)[0]
        for i, line in enumerate(header.splitlines(), 1):
            match = _COMPANION_RE.match(line)
            if not match:
                continue
            for target in set(_companion_targets(match.group(1))):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                if (main.parent / target).resolve() != glossary.resolve():
                    continue
                registered = True
                # Explicit relative paths and Markdown destinations are
                # checked by check_relative_links; handle bare header paths here.
                if not glossary.is_file() and target not in set(_relative_targets(line)):
                    fail(report, f"{main.name}:{i}: broken link {target}")
    if glossary.is_file() and not registered:
        fail(report, "GLOSSARY.md: missing Companion Documents registration in DESIGN.md or PRD.md")


def check_sub_parent_links(doc_dir, main_name, sub_files, report):
    """Each sub-document must carry a Parent (上级) link to the main document."""
    for name in sub_files:
        p = Path(doc_dir) / name
        text = p.read_text(encoding="utf-8")
        header = text.split("##")[0]
        parent_ref = f"./{main_name}"
        # allow 上级 / 上级架构 pointing at the main doc
        ok = (
            parent_ref in header
            or (f"`{main_name}`" in header and "上级" in header)
        )
        if not ok:
            fail(report, f"{name}: missing 上级 parent link to ./{main_name}")


def check_absolute_paths(doc_dir, report):
    for p in _doc_files(doc_dir):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if "file:///" in line or re.search(r"/Users/|/Volumes/", line):
                fail(report, f"{p.name}:{i}: absolute path: {line.strip()[:80]}")


def check_relative_links(doc_dir, report):
    """Verify relative document links resolve on disk and #anchor fragments match headings.

    Documents reference each other two ways: as a Markdown link
    (`[text](./x.md#sec)`) and as a backticked path (`` `./x.md` ``). Both are
    checked for file existence. Markdown links with `#anchor` fragments also
    validate that the anchor exists in the target Markdown file (WARN on mismatch).
    """
    errors = []
    anchor_warnings = []
    anchor_cache = {}
    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        for i, line, in_fence in _iter_lines_with_fence_state(text):
            if in_fence:
                continue
            for target in _relative_targets(line):
                if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target = target.split("#")[0]
                if not target or "://" in target or "*" in target:
                    continue
                resolved = (p.parent / target).resolve()
                if not resolved.exists():
                    errors.append(f"{p.name}:{i}: broken link {target}")

            for full_target in _MD_FULL_TARGET_RE.findall(line):
                if not full_target or full_target.startswith(("http://", "https://", "mailto:")):
                    continue
                if "#" not in full_target or "://" in full_target or "*" in full_target:
                    continue
                path_part, anchor = full_target.split("#", 1)
                anchor = anchor.strip().lower()
                if not anchor:
                    continue
                target_file = p if not path_part else (p.parent / path_part).resolve()
                if not target_file.is_file() or target_file.suffix.lower() != ".md":
                    continue
                anchors = _collect_heading_anchors(target_file, anchor_cache)
                if anchor not in anchors:
                    anchor_warnings.append(
                        f"{p.name}:{i}: broken anchor '#{anchor}' in {target_file.name}"
                    )
    for e in errors:
        fail(report, e)
    for w in anchor_warnings:
        warn(report, w)


_TRANSIENT_PROPOSAL_MD_RE = re.compile(r"(?:^|/)proposals/(proposed|rejected)/[^`\s)#>]+?\.md$", re.IGNORECASE)
_TEMP_NON_DESIGN_DOC_RE = re.compile(
    r"(?:^|/)(?:TODO(?:-[^`\s)#>]+)?\.md|PLAN-[^`\s)#>]+\.md|GAPS\.md|\.tmp/[^`\s)#>]+)$",
    re.IGNORECASE,
)
_TMP_PATH_TICK_RE = re.compile(r"`([^`\s]*\.tmp/[^`\s]+)`")


def check_transient_proposal_links(doc_dir, report):
    """Reject links or file paths pointing to transient proposals or temporary/non-design docs.

    Proposals under `proposals/proposed/` or `proposals/rejected/` change path or
    disappear over their lifecycle. Temporary/non-design documents (`TODO.md`,
    `PLAN-*.md`, `GAPS.md`, `.tmp/...`) live outside the design documentation
    system and must never be linked or referenced from any design-set document.
    Only `proposals/implemented/` and `proposals/archived/` records may be linked.

    Directory-only mentions (e.g. explaining the `proposals/proposed/` folder in
    workflow documentation) carry no `.md` filename and are intentionally allowed.
    """
    md_link_re = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        for i, line, in_fence in _iter_lines_with_fence_state(text):
            if in_fence:
                continue
            seen_on_line = set()
            candidates = list(md_link_re.findall(line))
            for m in _LINK_RE.finditer(line):
                target = m.group(1) or m.group(2)
                if target:
                    candidates.append(target)
            candidates.extend(_TMP_PATH_TICK_RE.findall(line))
            for raw in candidates:
                target = raw.split("#")[0].strip()
                if not target or target in seen_on_line:
                    continue
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                if _TRANSIENT_PROPOSAL_MD_RE.search(target):
                    seen_on_line.add(target)
                    fail(
                        report,
                        f"{p.name}:{i}: transient proposal link '{target}' is forbidden in design-set documents "
                        "(only proposals/implemented/ or proposals/archived/ may be linked)",
                    )
                elif _TEMP_NON_DESIGN_DOC_RE.search(target):
                    seen_on_line.add(target)
                    fail(
                        report,
                        f"{p.name}:{i}: temporary/non-design document link '{target}' is forbidden in design-set documents",
                    )


# A link may be written as a backticked path (`./DESIGN.md`) or as a bare
# path reference inside prose. Both forms establish a header obligation, so
# both must be caught when checking for header/end duplication.
_LINK_RE = re.compile(r"`([^`\s]+\.md)`|(?<![`\w/.-])((?:\.{1,2}/|[\w.-]+/)*[\w.-]+\.md)")


def _split_end_section(text):
    """Return the References (or legacy Reference Documents) section body, or None when absent."""
    in_ref = False
    lines = []
    for _, line, in_fence in _iter_lines_with_fence_state(text):
        if not in_fence:
            h2 = _H2_RE.match(line)
            if h2:
                heading = h2.group(1).strip()
                if in_ref:
                    break
                if heading in ("References", "Reference Documents", "参考文档"):
                    in_ref = True
                continue
        if in_ref:
            lines.append((line, in_fence))
    if not in_ref:
        return None
    return "\n".join(line for line, in_fence in lines if not in_fence)


def _extract_md_targets(text):
    """Extract Markdown link destinations and backticked/bare .md paths."""
    seen = []
    seen_set = set()
    for target in _MD_TARGET_RE.findall(text):
        cleaned = target.split("#")[0].strip()
        if cleaned and cleaned not in seen_set:
            seen_set.add(cleaned)
            seen.append(cleaned)
    prose = _MD_LINK_RE.sub("", text)
    for m in _LINK_RE.finditer(prose):
        target = (m.group(1) or m.group(2) or "").split("#")[0].strip()
        if target and target not in seen_set:
            seen_set.add(target)
            seen.append(target)
    return seen


def _is_within(path, root):
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _resolve_project_candidate(target, doc_path, project_root):
    """Resolve a local link target against the doc directory or project root."""
    if target.startswith(("./", "../")):
        return (doc_path.parent / target).resolve()
    from_doc = (doc_path.parent / target).resolve()
    if from_doc.exists():
        return from_doc
    from_proj = (project_root / target).resolve()
    if from_proj.exists():
        return from_proj
    return from_doc


_LOCAL_DESIGN_NAME_RE = re.compile(r"^(?:DESIGN|PRD)(?:-.+)?\.md$")
_AGENTS_NAME_RE = re.compile(r"^AGENTS(?:\.[^/]+)?\.md$")


def check_end_section(doc_dir, main_name, sub_files, report):
    """Check that optional References holds external references only.

    One rule fails, because it makes the document ambiguous to a reader: a link
    listed in both the header and the end section.

    Three rules warn (failing under --strict):
    1. Same-docset DESIGN/PRD files (main or sibling sub-DESIGNs) belong inline
       in prose where the reader needs them.
    2. A same-project Proposal is linked inline from the sentence whose behavior
       it justifies; DESIGN keeps no decision log.
    3. A same-project `AGENTS*.md` rulebook is linked inline where the
       operational handoff matters.
    """
    doc_dir_resolved = Path(doc_dir).resolve()
    project_root = doc_dir_resolved.parent
    proposals_root = doc_dir_resolved / "proposals"

    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        end = _split_end_section(text)
        if end is None:
            continue

        header = text.split("##", 1)[0]
        header_targets = _extract_md_targets(header)
        header_raw = set(header_targets)
        header_resolved = {
            _resolve_project_candidate(t, p, project_root)
            for t in header_targets
            if not t.startswith(("http://", "https://", "mailto:", "#"))
        }

        for target in _extract_md_targets(end):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            resolved = _resolve_project_candidate(target, p, project_root)

            if target in header_raw or resolved in header_resolved:
                fail(report, f"{p.name}: '{target}' listed in both header and end section")
                continue

            if resolved.parent == doc_dir_resolved and _LOCAL_DESIGN_NAME_RE.match(resolved.name):
                warn(
                    report,
                    f"{p.name}: same-docset document '{target}' must not appear in References "
                    "(link inline in prose instead)",
                )
                continue

            if _is_within(resolved, proposals_root):
                warn(
                    report,
                    f"{p.name}: project proposal '{target}' must not appear in References "
                    "(link it inline from the sentence that states its behavior)",
                )
                continue

            if _AGENTS_NAME_RE.match(resolved.name) and _is_within(resolved, project_root):
                warn(
                    report,
                    f"{p.name}: project rules file '{target}' must not appear in References "
                    "(link inline in prose instead)",
                )


def check_sub_body_reachability(doc_dir, main_name, sub_files, report):
    """Every sub-document on disk must be linked from the main document body.

    The body is the text between the first level-2 heading and `## Reference
    Documents`. The header is excluded on purpose: header fields carry lineage
    only, so a sub-document named solely in the header is an orphan even though
    its name appears in the file.
    """
    main_path = Path(doc_dir) / main_name
    if not main_path.exists() or not sub_files:
        return

    non_ref = _split_non_ref_text(main_path.read_text(encoding="utf-8"), skip_header=True)
    md_link_re = re.compile(r"\]\(([^)#\s]+?)(?:#[^)]*)?\)")
    referenced = set()
    for _, line, in_fence in _iter_lines_with_fence_state(non_ref):
        if in_fence:
            continue
        for target in md_link_re.findall(line):
            referenced.add(target.strip())
        for m in _LINK_RE.finditer(line):
            target = m.group(1) or m.group(2)
            if target:
                referenced.add(target.strip())

    for sub_name in sub_files:
        local = {sub_name, f"./{sub_name}"}
        if not (referenced & local):
            fail(report, f"{main_name}: orphan sub-document {sub_name} is not linked from main document body")


def _length_target_files(doc_dir):
    """Design docs plus project rulebooks, for the advisory length check."""
    files = list(_doc_files(doc_dir))
    project_root = Path(doc_dir).resolve().parent
    for candidate in (project_root / "AGENTS.md", Path(doc_dir).resolve() / "AGENTS.md"):
        if candidate.is_file() and candidate not in files:
            files.append(candidate)
    return files


LENGTH_TARGET_LINES = 300
LENGTH_WARN_LINES = 500


def check_doc_length(doc_dir, report):
    """Advisory length check: 300 lines is a target, 500 lines triggers an advisory warning.

    This never fails a delivery (even under --strict). Contract completeness
    outranks line count; split by responsibility rather than dropping facts.
    """
    for p in _length_target_files(doc_dir):
        try:
            line_count = len(p.read_text(encoding="utf-8").splitlines())
        except OSError:
            continue
        if line_count > LENGTH_WARN_LINES:
            advisory(
                report,
                f"{p.name}: {line_count} lines (target <= {LENGTH_TARGET_LINES}). "
                "Consider relocating content to its owning document or splitting by responsibility; advisory only.",
            )


def check_legacy_key_decisions(doc_dir, report):
    """Advisory warning on legacy `## Key Decisions` sections.

    Decision rationale belongs to the Proposal. DESIGN states current behavior
    and may link a Proposal inline; it does not keep a decision log. Existing
    documents are not rewritten mechanically — the warning asks the user to
    either backfill a Proposal or delete the section. This never fails.
    """
    for p in _length_target_files(doc_dir):
        try:
            text = p.read_text(encoding="utf-8")
        except OSError:
            continue
        for i, line, in_fence in _iter_lines_with_fence_state(text):
            if in_fence:
                continue
            m = _H2_RE.match(line)
            if m and m.group(1).strip() in ("Key Decisions", "关键决策", "决策记录"):
                advisory(
                    report,
                    f"{p.name}:{i}: legacy '## Key Decisions' section. Decision rationale belongs in a Proposal; "
                    "link it inline from the sentence that states the behavior, or delete the section. "
                    "Ask the user which applies — advisory only.",
                )


def check_template_placeholders(doc_dir, report):
    """Reject unreplaced template placeholders and completely empty table skeleton rows."""
    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        for i, line, in_fence in _iter_lines_with_fence_state(text):
            for placeholder in TEMPLATE_PLACEHOLDERS:
                if placeholder in line:
                    fail(report, f"{p.name}:{i}: unreplaced template placeholder '{placeholder}'")
            if not in_fence and _EMPTY_TABLE_ROW_RE.match(line):
                fail(report, f"{p.name}:{i}: empty template table row")


def check_heading_conventions(doc_dir, report):
    """Enforce consistency.md heading rules: English headings and no chapter numbering."""
    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        for i, line, in_fence in _iter_lines_with_fence_state(text):
            if in_fence:
                continue
            m = _H2_PLUS_RE.match(line)
            if not m:
                continue
            heading = m.group(1).strip()
            if _NUMBERED_HEADING_RE.match(heading):
                fail(
                    report,
                    f"{p.name}:{i}: numbered heading '{heading}' is forbidden (use plain Markdown heading levels)",
                )
            if _CJK_RE.search(heading):
                fail(
                    report,
                    f"{p.name}:{i}: non-English heading '{heading}' (section headings must be English)",
                )


def check_required_sections(doc_dir, main_name, report):
    """Verify non-empty ## sections and mandatory boundaries on Project/Active Module DESIGNs."""
    main_path = Path(doc_dir) / main_name
    main_is_product = False
    if main_path.exists():
        main_header = main_path.read_text(encoding="utf-8").split("##")[0]
        main_is_product = bool(re.search(r"^> \*\*Product Intent\*\*:", main_header, re.M))

    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        header = text.split("##")[0]
        sections = []
        current = None
        for i, line, in_fence in _iter_lines_with_fence_state(text):
            if not in_fence:
                m = _H2_RE.match(line)
                if m:
                    current = {"line": i, "heading": m.group(1).strip(), "body": []}
                    sections.append(current)
                    continue
            if current is not None:
                current["body"].append((line, in_fence))

        h2_names = set()
        for sec in sections:
            h2_names.add(sec["heading"])
            meaningful = []
            for body_line, in_fence in sec["body"]:
                stripped = body_line.strip()
                if not stripped or stripped == "---":
                    continue
                meaningful.append((stripped, in_fence))
            has_non_heading_content = any(
                in_fence or not _H3_PLUS_RE.match(line) for line, in_fence in meaningful
            )
            if not has_non_heading_content:
                fail(report, f"{p.name}:{sec['line']}: empty section '## {sec['heading']}' has no content")

        has_parent_arch = bool(re.search(r"^> \*\*Parent Architecture\*\*:", header, re.M))
        has_parent = bool(re.search(r"^> \*\*Parent\*\*:", header, re.M))
        status_m = _STATUS_RE.search(header)
        status_val = status_m.group(1).strip() if status_m else ""

        if p.name == main_name and has_parent_arch and not has_parent:
            if "Module Architecture" not in h2_names:
                fail(report, f"{p.name}: missing required '## Module Architecture' section")
            if not ({"Business Rules and Failure Boundaries", "Business Rules & Failure Boundaries"} & h2_names):
                fail(report, f"{p.name}: missing required '## Business Rules and Failure Boundaries' section")
        elif p.name != main_name and p.name.startswith("DESIGN-") and not main_is_product:
            if has_parent and has_parent_arch and status_val == "Active":
                for anchor in MANDATORY_MODULE_ANCHORS:
                    accepted = MANDATORY_MODULE_ANCHOR_ALIASES.get(anchor, (anchor,))
                    if not (set(accepted) & h2_names):
                        fail(report, f"{p.name}: missing required '## {anchor}' section")


def check_process_state(doc_dir, report):
    """Reject process-state and status-leakage terms in prose (skipping code fences and inline code)."""
    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        reported = set()
        for i, line, in_fence in _iter_lines_with_fence_state(text):
            if in_fence:
                continue
            prose = _INLINE_CODE_RE.sub("", line)
            for term in PROCESS_STATE_TERMS:
                if term not in reported and term in prose:
                    reported.add(term)
                    fail(report, f"{p.name}:{i}: process-state term '{term}'")
            for label, pattern in PROCESS_STATE_WORD_RES:
                if label not in reported and pattern.search(prose):
                    reported.add(label)
                    fail(report, f"{p.name}:{i}: process-state term '{label}'")


_UPDATED_HEADER_RE = re.compile(r"^>\s*\*\*Updated\*\*:\s*20\d\d-\d\d-\d\d\b", re.M)


def check_updated_dates(doc_dir, report):
    """Every document header must carry a valid Updated date (YYYY-MM-DD)."""
    for p in _doc_files(doc_dir):
        header = p.read_text(encoding="utf-8").split("##", 1)[0]
        if not _UPDATED_HEADER_RE.search(header):
            fail(report, f"{p.name}: header missing valid 'Updated' date (YYYY-MM-DD)")


# Field names allowed in a document header. English only: a localized field
# name would force every consumer (script and reader alike) to carry both
# vocabularies, which is exactly the ambiguity this rule removes.
CANONICAL_HEADER_FIELDS = {
    "Status", "Updated", "Parent", "Parent Architecture", "Parent Product",
    "Product Intent", "Sibling DESIGNs", "Sub-PRDs", "Companion Documents", "Scope",
}
# Tolerated on untouched legacy documents without failing unrelated edits.
LEGACY_HEADER_FIELDS = {
    "Sub-DESIGNs", "Sub-PRs", "Design Source", "Companion",
    "Product PRD", "Product DESIGN", "Phase ID", "Product",
}
ALLOWED_HEADER_FIELDS = CANONICAL_HEADER_FIELDS | LEGACY_HEADER_FIELDS

# Status values a design document may carry. Draft (`Draft` / `Proposed`)
# indicates a work in progress; `Active` indicates a live, verified contract.
# Design docs never carry a `Completed` state.
ALLOWED_STATUS_VALUES = {"Draft", "Proposed", "Active"}
_STATUS_RE = re.compile(r"^> \*\*Status\*\*:\s*([A-Za-z ]+?)\s*$", re.M)
_FIELD_RE = re.compile(r"^> \*\*([^*]+)\*\*:", re.M)


def check_header_fields(doc_dir, report):
    """Header field names come from one fixed English vocabulary.

    A document that invents a field name, or writes one in a localized form,
    makes its header unreadable to tooling and inconsistent with its siblings.
    The header is metadata; its field names are part of the contract, not part
    of the prose.
    """
    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        header = text.split("##")[0]
        for m in _FIELD_RE.finditer(header):
            field = m.group(1).strip()
            if field not in ALLOWED_HEADER_FIELDS:
                fail(report, f"{p.name}: unknown header field '{field}'")


def check_status_values(doc_dir, report):
    """A design document's Status is one of the lifecycle values.

    The lifecycle has exactly two classes: draft (`Draft` / `Proposed`) and
    formal (`Active`). A value outside the set — including a retired one such
    as `Target Shape`, or `Completed`, which is a Plan state rather than a
    design state — leaves the document unclassifiable, so no consumer can tell
    whether its target shape is settled.
    """
    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        header = text.split("##")[0]
        m = _STATUS_RE.search(header)
        if not m:
            fail(report, f"{p.name}: header missing 'Status' field")
            continue
        value = m.group(1).strip()
        if value not in ALLOWED_STATUS_VALUES:
            fail(report, f"{p.name}: unknown Status value '{value}' "
                         f"(use {' / '.join(sorted(ALLOWED_STATUS_VALUES))})")


def _git_nul_paths(git_root, args):
    """Run git command with NUL-delimited path output; return normalized POSIX paths or None on failure."""
    res = subprocess.run(
        ["git", "-C", str(git_root), "-c", "core.fsmonitor=false", *args],
        capture_output=True,
    )
    if res.returncode != 0:
        return None
    paths = []
    for raw in res.stdout.split(b"\x00"):
        if raw:
            paths.append(raw.decode("utf-8", errors="replace").replace("\\", "/"))
    return paths


def _collect_git_modified_paths(doc_dir, base_ref):
    """Locate enclosing Git repo and collect changed repository-relative paths."""
    git_root = _find_git_root(doc_dir)
    if git_root is None:
        return None, None

    changed = set()

    staged = _git_nul_paths(git_root, ["diff", "--cached", "--no-renames", "--name-only", "-z", "--"]) or []
    unstaged = _git_nul_paths(git_root, ["diff", "--no-renames", "--name-only", "-z", "--"]) or []
    untracked = _git_nul_paths(git_root, ["ls-files", "--others", "--exclude-standard", "-z", "--"]) or []

    if base_ref:
        committed = _git_nul_paths(git_root, ["diff", "--no-renames", "--name-only", "-z", f"{base_ref}...HEAD", "--"])
        if committed is None:
            committed = _git_nul_paths(git_root, ["diff", "--no-renames", "--name-only", "-z", f"{base_ref}..HEAD", "--"]) or []
        changed.update(committed)
        changed.update(staged)
        changed.update(unstaged)
        changed.update(untracked)
    else:
        changed.update(staged)
        changed.update(unstaged)
        changed.update(untracked)
        if not changed:
            prev = _git_nul_paths(git_root, ["diff", "--no-renames", "--name-only", "-z", "HEAD~1..HEAD", "--"])
            if prev is None:
                prev = _git_nul_paths(git_root, ["diff-tree", "--no-commit-id", "--name-only", "-r", "-z", "HEAD"]) or []
            changed.update(prev)

    return git_root, sorted(changed)


def _parse_module_carriers(main_path, main_name):
    """Extract (carrier_prefixes, owning_doc) mappings from ## Module Architecture table."""
    if not main_path.exists():
        return []

    text = main_path.read_text(encoding="utf-8")
    in_section = False
    section_lines = []
    for _, line, in_fence in _iter_lines_with_fence_state(text):
        if not in_fence:
            h2 = _H2_RE.match(line)
            if h2:
                if in_section:
                    break
                if h2.group(1).strip() == "Module Architecture":
                    in_section = True
                continue
        if in_section and not in_fence:
            section_lines.append(line)

    md_link_re = re.compile(r"\]\(([^)#\s]+?)(?:#[^)]*)?\)")
    rows = []
    headers = None
    carrier_idx = None
    sub_idx = None

    for raw in section_lines:
        line = raw.strip()
        if not line.startswith("|"):
            if headers is not None and not line:
                continue
            elif headers is not None:
                break
            continue

        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c.replace(" ", "")) or not c for c in cells):
            continue

        if headers is None:
            headers = [c.lower() for c in cells]
            for idx, name in enumerate(headers):
                if "source carrier" in name or "carrier" in name:
                    carrier_idx = idx
                elif "sub-design" in name:
                    sub_idx = idx
            continue

        if carrier_idx is None or carrier_idx >= len(cells):
            continue

        carrier_cell = cells[carrier_idx]
        if not carrier_cell or carrier_cell in ("-", "N/A", "`N/A`", "`<path>`", "<path>"):
            continue

        carriers = re.findall(r"`([^`]+)`", carrier_cell)
        if not carriers:
            carriers = [part.strip() for part in re.split(r"[,;]", carrier_cell) if part.strip()]
        carriers = [
            (c[2:] if c.startswith("./") else c.lstrip("/")).rstrip("/")
            for c in carriers
            if c and c not in ("-", "N/A", "<path>")
        ]
        if not carriers:
            continue

        owning_doc = main_name
        if sub_idx is not None and sub_idx < len(cells):
            sub_cell = cells[sub_idx]
            m = md_link_re.search(sub_cell)
            if m:
                candidate = Path(m.group(1)).name
                if candidate.endswith(".md"):
                    owning_doc = candidate
            else:
                m2 = _LINK_RE.search(sub_cell)
                if m2:
                    candidate = Path(m2.group(1) or m2.group(2)).name
                    if candidate.endswith(".md"):
                        owning_doc = candidate

        rows.append((carriers, owning_doc))

    return rows


def check_source_carriers(doc_dir, main_name, report):
    """Warn when a Source Carrier declared in ## Module Architecture does not exist on disk."""
    main_path = Path(doc_dir) / main_name
    rows = _parse_module_carriers(main_path, main_name)
    if not rows:
        return

    project_root = Path(doc_dir).resolve().parent
    git_root = _find_git_root(doc_dir)
    checked = set()

    for carriers, _ in rows:
        for carrier in carriers:
            if carrier in checked or any(ch in carrier for ch in ("*", "<", ">", "{", "}", "$")):
                continue
            checked.add(carrier)
            exists = (project_root / carrier).exists() or (
                git_root is not None and (git_root / carrier).exists()
            )
            if not exists:
                warn(report, f"{main_name}: Source Carrier '{carrier}' does not exist on disk")


_SOURCE_PATH_TICK_RE = re.compile(
    r"`((?:packages|apps|src|crates|services|scripts|cmd|internal|lib)/[^`\s*<>{}$]+?\."
    r"(?:ts|tsx|js|jsx|mjs|cjs|py|go|rs|json|yaml|yml|toml|sh|sql|css))`"
)


def check_source_path_refs(doc_dir, main_name, report):
    """Warn when backticked repo-relative source file paths no longer exist on disk."""
    project_root = Path(doc_dir).resolve().parent
    git_root = _find_git_root(doc_dir)
    module_rows = _parse_module_carriers(Path(doc_dir) / main_name, main_name)
    carriers_by_doc = {}
    all_carriers = []
    for carriers, owning_doc in module_rows:
        carriers_by_doc.setdefault(owning_doc, []).extend(carriers)
        all_carriers.extend(carriers)

    for p in _doc_files(doc_dir):
        text = p.read_text(encoding="utf-8")
        seen = set()
        doc_carriers = all_carriers if p.name == main_name else carriers_by_doc.get(p.name, [])
        for i, line, in_fence in _iter_lines_with_fence_state(text):
            if in_fence:
                continue
            for rel_path in _SOURCE_PATH_TICK_RE.findall(line):
                if rel_path in seen:
                    continue
                seen.add(rel_path)
                exists = (project_root / rel_path).exists() or (
                    git_root is not None and (git_root / rel_path).exists()
                )
                if not exists and rel_path.startswith("src/"):
                    for carrier in doc_carriers:
                        if (project_root / carrier / rel_path).exists() or (
                            git_root is not None and (git_root / carrier / rel_path).exists()
                        ):
                            exists = True
                            break
                if not exists:
                    warn(report, f"{p.name}:{i}: referenced source path '{rel_path}' does not exist on disk")


SHRINK_WARN_RATIO = 0.40
SHRINK_WARN_MIN_DELETED = 50


def _check_large_design_shrinkage(doc_dir, git_root, base_ref, report):
    """Warn when a DESIGN*.md shrinks substantially in a single change (contract-loss guard)."""
    diff_target = base_ref if base_ref else "HEAD"
    try:
        doc_dir_rel = Path(doc_dir).resolve().relative_to(git_root).as_posix()
    except ValueError:
        return

    res = subprocess.run(
        ["git", "-C", str(git_root), "-c", "core.fsmonitor=false", "diff", "--numstat", diff_target, "--", doc_dir_rel],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        return

    for line in res.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        added_s, deleted_s, rel_path = parts[0], parts[1], parts[2]
        if added_s == "-" or deleted_s == "-":
            continue
        fname = Path(rel_path).name
        if not _LOCAL_DESIGN_NAME_RE.match(fname):
            continue
        added, deleted = int(added_s), int(deleted_s)
        net_deleted = deleted - added
        if net_deleted < SHRINK_WARN_MIN_DELETED:
            continue
        disk_path = git_root / rel_path
        if not disk_path.is_file():
            continue
        current_lines = len(disk_path.read_text(encoding="utf-8").splitlines())
        old_lines = current_lines + net_deleted
        if old_lines <= 0:
            continue
        ratio = net_deleted / old_lines
        if ratio >= SHRINK_WARN_RATIO:
            pct = int(round(ratio * 100))
            warn(
                report,
                f"doc-sync: {fname} shrank by {net_deleted} lines ({pct}% of {old_lines}); "
                "verify no error codes, safety guards, or failure boundaries were dropped (Contract Preservation Check)",
            )


def check_doc_sync(doc_dir, main_name, base_ref, pure_refactor, report):
    """Map changed non-test code files to owning DESIGNs via Module Architecture Source Carriers."""
    git_root, modified_git_paths = _collect_git_modified_paths(doc_dir, base_ref)
    if git_root is None:
        fail(report, "doc-sync: --check-sync requires a Git repository")
        return

    _check_large_design_shrinkage(doc_dir, git_root, base_ref, report)

    project_root = Path(doc_dir).resolve().parent
    try:
        project_rel = project_root.relative_to(git_root).as_posix()
    except ValueError:
        project_rel = "."

    try:
        doc_dir_rel = Path(doc_dir).resolve().relative_to(git_root).as_posix()
    except ValueError:
        doc_dir_rel = "docs"

    modified_set = set(modified_git_paths)
    project_code_files = []
    for git_path in modified_git_paths:
        if project_rel == ".":
            proj_path = git_path
        elif git_path.startswith(project_rel + "/"):
            proj_path = git_path[len(project_rel) + 1:]
        else:
            continue

        if doc_dir_rel != "." and (git_path == doc_dir_rel or git_path.startswith(doc_dir_rel + "/")):
            continue
        if proj_path.startswith("docs/") or proj_path.endswith(".md"):
            continue
        if _TEST_PATH_RE.search(proj_path):
            continue
        project_code_files.append((git_path, proj_path))

    if not project_code_files:
        report.append("  OK: doc-sync skipped (no non-test code changes detected in scope)")
        return

    module_rows = _parse_module_carriers(Path(doc_dir) / main_name, main_name)
    triggered = []
    seen_docs = set()

    for git_path, proj_path in project_code_files:
        candidates = []
        for carriers, owning_doc in module_rows:
            for carrier in carriers:
                matches_git = git_path == carrier or git_path.startswith(carrier + "/")
                matches_proj = proj_path == carrier or proj_path.startswith(carrier + "/")
                if matches_git or matches_proj:
                    candidates.append((len(carrier), carrier, owning_doc, proj_path))
        if candidates:
            best_len = max(c[0] for c in candidates)
            for clen, carrier, owning_doc, sample_file in candidates:
                if clen == best_len and owning_doc not in seen_docs:
                    seen_docs.add(owning_doc)
                    triggered.append((carrier, owning_doc, sample_file))

    if not triggered:
        triggered.append((".", main_name, project_code_files[0][1]))

    for carrier, owning_doc, sample_file in triggered:
        expected_doc_rel = owning_doc if doc_dir_rel == "." else f"{doc_dir_rel}/{owning_doc}"
        if expected_doc_rel in modified_set:
            report.append(f"  OK: code changes in '{carrier}' synced with {owning_doc}")
        elif pure_refactor and pure_refactor.strip():
            warn(
                report,
                f"code under '{carrier}' changed without updating {owning_doc} "
                f"(pure-refactor declared: {pure_refactor.strip()}) — independent review must verify zero observable contract change",
            )
        else:
            fail(
                report,
                f"doc-sync: code under '{carrier}' ({sample_file}) changed but owning '{owning_doc}' "
                "was not updated (sync the doc or pass --pure-refactor '<reason>')",
            )


def _parse_args(argv):
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("doc_dir")
    parser.add_argument("--main", default="DESIGN.md")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--check-sync", action="store_true")
    parser.add_argument("--base", default=None)
    parser.add_argument("--pure-refactor", default=None)
    return parser.parse_args(argv)


def main():
    args_list = sys.argv[1:]
    if not args_list or args_list[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if args_list else 2)

    try:
        opts = _parse_args(args_list)
    except SystemExit:
        print(__doc__)
        sys.exit(2)

    doc_dir = Path(opts.doc_dir).resolve()
    main_name = opts.main

    report = [f"Document set verification: {doc_dir}", "=" * 50]
    sub_files = discover_subdesigns(doc_dir, main_name, report)
    check_glossary_registration(doc_dir, report)
    check_sub_parent_links(doc_dir, main_name, sub_files, report)
    check_sub_body_reachability(doc_dir, main_name, sub_files, report)
    check_absolute_paths(doc_dir, report)
    check_relative_links(doc_dir, report)
    check_transient_proposal_links(doc_dir, report)
    check_end_section(doc_dir, main_name, sub_files, report)
    check_doc_length(doc_dir, report)
    check_legacy_key_decisions(doc_dir, report)
    check_template_placeholders(doc_dir, report)
    check_heading_conventions(doc_dir, report)
    check_required_sections(doc_dir, main_name, report)
    check_process_state(doc_dir, report)
    check_updated_dates(doc_dir, report)
    check_header_fields(doc_dir, report)
    check_status_values(doc_dir, report)
    check_source_carriers(doc_dir, main_name, report)
    check_source_path_refs(doc_dir, main_name, report)
    if opts.check_sync:
        check_doc_sync(doc_dir, main_name, opts.base, opts.pure_refactor, report)

    print("\n".join(report))
    failed = any(line.startswith("  FAIL:") for line in report)
    if opts.strict:
        failed = failed or any(line.startswith("  WARN:") for line in report)
    print("=" * 50)
    print("RESULT:", "FAIL" if failed else "PASS")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
