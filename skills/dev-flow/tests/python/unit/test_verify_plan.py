#!/usr/bin/env python3
# test_verify_plan.py - Behavior tests for the read-only Plan document validator
#
# Scenarios:
#   1. Valid wopal-plan/v1 samples pass (proposal / issue sources, tasks, zero tasks)
#   2. Header metadata contract: missing title, legacy/unsupported format,
#      duplicate known fields, project mismatch, source rules
#   3. Task contract: duplicate ids, duplicate Done markers, fenced code skipped
#   4. Document quality residue (HTML comment, author placeholder) and path scope
#   5. Validator results agree with the real `wopal space plan view` CLI

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from support.bootstrap import ensure_scripts_path

SCRIPTS_DIR = ensure_scripts_path()
VERIFY_PLAN = Path(SCRIPTS_DIR) / "verify-plan.py"

sys.path.insert(0, SCRIPTS_DIR)
from plan_document import PlanDocumentError, parse_plan_document, validate_plan_file  # noqa: E402


def _plan_file(root: Path, project_dir: str, name: str, content: str, done: bool = False) -> Path:
    directory = root / ".wopal-space" / "plans" / project_dir
    if done:
        directory = directory / "done"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.md"
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")
    return path


def _sample(project_id: str = "projects/app",
            source: str = "proposal:projects/app:2026-12-01-app-impl",
            extra: str = "", tasks: str = "", header: str | None = None) -> str:
    if header is None:
        header = (
            "# Demo Plan\n\n"
            "- **Format**: wopal-plan/v1\n"
            f"- **Project ID**: {project_id}\n"
            f"- **Source**: {source}\n"
            "- **Design Source**: projects/app/docs/DESIGN.md\n"
        )
    return header + extra + "\n## Implementation\n\n" + tasks


class _TempPlanCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, path: Path, *options: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(VERIFY_PLAN), str(path), *options],
            capture_output=True, text=True,
        )


class TestValidPlans(_TempPlanCase):
    def test_proposal_source_with_tasks_passes(self):
        path = _plan_file(
            self.tmp, "app", "feat-demo",
            _sample(tasks="### Task 1: First step\n- [x] Done\n\n### Task 2: Second step\n- [ ] Done\n"),
        )
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        parsed = parse_plan_document(path.read_text(), "projects/app")
        self.assertEqual(parsed["title"], "Demo Plan")
        self.assertEqual(parsed["tasks"], [
            {"id": "1", "title": "First step", "completed": True},
            {"id": "2", "title": "Second step", "completed": False},
        ])
        self.assertEqual(parsed["taskSummary"], {"total": 2, "completed": 1})

    def test_zero_tasks_and_archived_location_pass(self):
        path = _plan_file(self.tmp, "app", "feat-zero", _sample(), done=True)
        result = self.run_cli(path, "--project", "projects/app")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_nested_project_directory_derives_full_project_id(self):
        content = _sample(
            project_id="projects/group/app",
            source="proposal:projects/group/app:2026-12-01-app-impl",
        )
        directory = self.tmp / ".wopal-space" / "plans" / "group" / "app"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "feat-nested.md"
        path.write_text(content, encoding="utf-8")
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_issue_source_for_project_passes(self):
        content = _sample(project_id="projects/app", source="issue:github.com/org/app#12")
        path = _plan_file(self.tmp, "app", "feat-issue", content)
        self.assertEqual(self.run_cli(path).returncode, 0)

    def test_ontology_proposal_source_passes(self):
        content = _sample(project_id=".wopal", source="proposal:.wopal:2026-12-01-refactor-dev-flow")
        path = _plan_file(self.tmp, ".wopal", "refactor-dev-flow", content)
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fenced_code_block_pseudo_markers_are_ignored(self):
        tasks = (
            "```markdown\n"
            "### Task 9: Fake\n"
            "- [x] Done\n"
            "- **Format**: other\n"
            "```\n\n"
            "### Task 1: Real\n"
            "- [x] Done\n"
        )
        path = _plan_file(self.tmp, "app", "feat-fenced", _sample(tasks=tasks))
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        parsed = parse_plan_document(path.read_text(), "projects/app")
        self.assertEqual([t["id"] for t in parsed["tasks"]], ["1"])


class TestParserUnicodeParity(_TempPlanCase):
    def test_unicode_digit_sources_rejected(self):
        cases = [
            "proposal:projects/app:٢٠٢٦-١٢-٠١-app-impl",
            "issue:github.com/org/app#١",
            "issue:github.com/org/﻿app#1",
        ]
        for source in cases:
            with self.subTest(source=source):
                path = _plan_file(self.tmp, "app", "feat-unicode", _sample(source=source))
                result = self.run_cli(path)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("PLAN_FORMAT_INVALID", result.stdout + result.stderr)

    def test_js_whitespace_and_dot_task_semantics(self):
        cases = [
            ("u2028-in-task-title", "### Task 1: A\u2028B\n- [x] Done\n", []),
            ("feff-after-task-colon", "### Task 1:\ufeffTitle\n- [x] Done\n",
             [{"id": "1", "title": "Title", "completed": True}]),
            ("fs-after-task-colon", "### Task 1:\x1cTitle\n- [x] Done\n", []),
            ("feff-before-closing-fence",
             "```\n### Task 9: Fake\n- [x] Done\n\ufeff```\n### Task 1: Real\n- [x] Done\n",
             [{"id": "1", "title": "Real", "completed": True}]),
            ("fs-before-closing-fence",
             "```\n### Task 9: Fake\n- [x] Done\n\x1c```\n### Task 1: Real\n- [x] Done\n",
             []),
        ]
        for name, tasks, expected in cases:
            with self.subTest(name=name):
                path = _plan_file(self.tmp, "app", "feat-unicode", _sample(tasks=tasks))
                result = self.run_cli(path)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                parsed = parse_plan_document(path.read_text(encoding="utf-8"), "projects/app")
                self.assertEqual(parsed["tasks"], expected)

    def test_js_whitespace_around_metadata_value(self):
        header = (
            "# Demo Plan\n\n"
            "- **Format**:\ufeffwopal-plan/v1\n"
            "- **Project ID**: projects/app\n"
            "- **Source**: proposal:projects/app:2026-12-01-app-impl\n"
            "- **Design Source**: projects/app/docs/DESIGN.md\n"
        )
        path = _plan_file(self.tmp, "app", "feat-meta-ws", _sample(header=header))
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_line_terminator_in_title_is_not_title(self):
        cases = [
            ("carriage-return", _sample().replace("# Demo Plan", "# A\rB")),
            ("file-separator", _sample().replace("# Demo Plan", "#\x1cDemo Plan")),
        ]
        for name, content in cases:
            with self.subTest(name=name):
                path = _plan_file(self.tmp, "app", "feat-bad-title", content)
                result = self.run_cli(path)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("PLAN_FORMAT_INVALID", result.stdout + result.stderr)

    def test_invalid_utf8_is_replaced_not_traceback(self):
        content = _sample(tasks="### Task 1: First\n- [x] Done\n").encode("utf-8") + b"\xff\xfe\n"
        path = _plan_file(self.tmp, "app", "feat-utf8", content)
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("Plan valid", result.stdout)


class TestInvalidMetadata(_TempPlanCase):
    def assert_rejected(self, content: str, code: str, name: str = "feat-bad",
                        project_dir: str = "app"):
        path = _plan_file(self.tmp, project_dir, name, content)
        result = self.run_cli(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(code, result.stdout + result.stderr)

    def test_missing_title_rejected(self):
        self.assert_rejected(
            "- **Format**: wopal-plan/v1\n- **Project ID**: projects/app\n"
            "- **Source**: proposal:projects/app:2026-12-01-app-impl\n",
            "PLAN_FORMAT_INVALID",
        )

    def test_missing_format_is_legacy_unsupported(self):
        content = _sample(header=(
            "# Legacy Plan\n\n"
            "- **Project ID**: projects/app\n"
            "- **Source**: proposal:projects/app:2026-12-01-app-impl\n"
        ))
        self.assert_rejected(content, "PLAN_LEGACY_FORMAT_UNSUPPORTED")

    def test_unknown_format_is_unsupported(self):
        content = _sample(header=(
            "# Plan\n\n"
            "- **Format**: wopal-plan/v2\n"
            "- **Project ID**: projects/app\n"
            "- **Source**: proposal:projects/app:2026-12-01-app-impl\n"
        ))
        self.assert_rejected(content, "PLAN_FORMAT_UNSUPPORTED")

    def test_duplicate_known_fields_rejected(self):
        for key, value in [
            ("Format", "wopal-plan/v1"),
            ("Project ID", "projects/app"),
            ("Source", "proposal:projects/app:2026-12-01-app-impl"),
            ("Design Source", "projects/app/docs/DESIGN.md"),
        ]:
            with self.subTest(key=key):
                self.assert_rejected(_sample(extra=f"- **{key}**: {value}\n"), "PLAN_FORMAT_INVALID")

    def test_project_id_mismatch_rejected(self):
        self.assert_rejected(_sample(project_id="projects/other"), "PLAN_FORMAT_INVALID")

    def test_cross_project_proposal_source_rejected(self):
        self.assert_rejected(
            _sample(source="proposal:projects/other:2026-12-01-app-impl"),
            "PLAN_FORMAT_INVALID",
        )

    def test_ontology_issue_source_rejected(self):
        content = _sample(project_id=".wopal", source="issue:github.com/org/app#3")
        self.assert_rejected(content, "PLAN_FORMAT_INVALID", project_dir=".wopal")

    def test_product_and_request_sources_rejected(self):
        for source in ["proposal:product:2026-12-01-app-impl", "request:abc-123",
                       "issue:github.com/org/app#0"]:
            with self.subTest(source=source):
                self.assert_rejected(_sample(source=source), "PLAN_FORMAT_INVALID")


class TestInvalidTaskContract(_TempPlanCase):
    def assert_rejected(self, tasks: str, code: str):
        path = _plan_file(self.tmp, "app", "feat-task", _sample(tasks=tasks))
        result = self.run_cli(path)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(code, result.stdout + result.stderr)

    def test_duplicate_task_id_rejected(self):
        self.assert_rejected("### Task A: One\n- [ ] Done\n\n### Task A: Two\n", "PLAN_FORMAT_INVALID")

    def test_duplicate_done_marker_rejected(self):
        self.assert_rejected("### Task 1: One\n- [ ] Done\n- [x] Done\n", "PLAN_FORMAT_INVALID")

    def test_non_matching_task_header_is_not_a_task(self):
        path = _plan_file(self.tmp, "app", "feat-task", _sample(tasks="### Task -bad: x\n- [x] Done\n"))
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        parsed = parse_plan_document(path.read_text(), "projects/app")
        self.assertEqual(parsed["tasks"], [])


class TestDocumentQuality(_TempPlanCase):
    def test_html_comment_rejected(self):
        path = _plan_file(self.tmp, "app", "feat-doc", _sample(extra="<!-- author guidance -->\n"))
        result = self.run_cli(path)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("HTML comment", result.stdout + result.stderr)

    def test_author_placeholder_rejected(self):
        path = _plan_file(self.tmp, "app", "feat-doc", _sample(extra="<Describe the Plan goal in one sentence.>\n"))
        result = self.run_cli(path)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("author placeholder", result.stdout + result.stderr)

    def test_technical_metavariable_allowed(self):
        path = _plan_file(self.tmp, "app", "feat-doc", _sample(extra="Use `<name>` as protocol metavariable.\n"))
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_invalid_plan_filename_rejected(self):
        path = _plan_file(self.tmp, "app", "Bad_Name", _sample())
        result = self.run_cli(path)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PLAN_SCOPE_INVALID", result.stdout + result.stderr)

    def test_path_outside_plan_layout_rejected(self):
        loose = self.tmp / "loose.md"
        loose.write_text(_sample(), encoding="utf-8")
        result = self.run_cli(loose)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PLAN_SCOPE_INVALID", result.stdout + result.stderr)

    def test_current_template_author_placeholders_rejected(self):
        placeholders = [
            "<One-sentence implementation goal for this project.>",
            "<Context the reviewer and implementer need>",
            "<Cross-Task constraints, or N/A>",
            "<verification item and pass standard>",
            "<task title>",
            "<authorized target clause>",
            "<observable outcome in plain language>",
            "<important failure or boundary outcome>",
            "<optional task-local contract>",
            "<optional hard implementation limits>",
            "<real command(s) or clear pass standard>",
            "<paths>",
        ]
        for placeholder in placeholders:
            with self.subTest(placeholder=placeholder):
                content = _sample(extra=placeholder + "\n")
                path = _plan_file(self.tmp, "app", "feat-placeholder", content)
                result = self.run_cli(path)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("author placeholder", result.stdout + result.stderr)

    def test_current_template_brace_placeholders_rejected(self):
        cases = {
            "title": _sample().replace("# Demo Plan", "# {plan_name}"),
            "project": _sample(extra="Context for {project_id}.\n"),
            "source": _sample(extra="Source is {source_locator}.\n"),
            "design": _sample(extra="Design is {design_source}.\n"),
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                path = _plan_file(self.tmp, "app", "feat-brace", content)
                result = self.run_cli(path)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("template placeholder", result.stdout + result.stderr)

    def test_template_residue_inside_fenced_block_allowed(self):
        fenced = (
            "```markdown\n"
            "<!-- author guidance -->\n"
            "<task title>\n"
            "# {plan_name}\n"
            "```\n"
        )
        path = _plan_file(self.tmp, "app", "feat-fenced-residue", _sample(extra=fenced))
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class TestPathScope(_TempPlanCase):
    def test_symlink_outside_scope_reports_path_escape(self):
        outside = self.tmp / "outside.md"
        outside.write_text(_sample(), encoding="utf-8")
        directory = self.tmp / ".wopal-space" / "plans" / "app"
        directory.mkdir(parents=True, exist_ok=True)
        link = directory / "feat-link.md"
        link.symlink_to(outside)
        result = self.run_cli(link)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("PLAN_PATH_ESCAPE", result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_symlink_directory_outside_scope_reports_path_escape(self):
        outside = self.tmp / "plans-outside"
        outside.mkdir()
        (outside / "feat-dir.md").write_text(_sample(), encoding="utf-8")
        base = self.tmp / ".wopal-space" / "plans"
        base.mkdir(parents=True, exist_ok=True)
        (base / "evil").symlink_to(outside)
        result = self.run_cli(base / "evil" / "feat-dir.md")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("PLAN_PATH_ESCAPE", result.stdout + result.stderr)

    def test_symlink_does_not_hide_illegal_plan_name(self):
        directory = self.tmp / ".wopal-space" / "plans" / "app"
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / "feat-valid.md"
        target.write_text(_sample(), encoding="utf-8")
        link = directory / "Bad_Name.md"
        link.symlink_to(target)
        result = self.run_cli(link)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("PLAN_SCOPE_INVALID", result.stdout + result.stderr)

    def test_dangling_symlink_reports_path_escape(self):
        directory = self.tmp / ".wopal-space" / "plans" / "app"
        directory.mkdir(parents=True, exist_ok=True)
        link = directory / "feat-dangling.md"
        link.symlink_to(self.tmp / "missing-target.md")
        result = self.run_cli(link)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("PLAN_PATH_ESCAPE", result.stdout + result.stderr)

    def test_symlink_to_other_project_reports_path_escape(self):
        other = _plan_file(self.tmp, "other", "feat-origin", _sample(project_id="projects/other",
                          source="proposal:projects/other:2026-12-01-app-impl"))
        directory = self.tmp / ".wopal-space" / "plans" / "app"
        directory.mkdir(parents=True, exist_ok=True)
        link = directory / "feat-alias.md"
        link.symlink_to(other)
        result = self.run_cli(link)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("PLAN_PATH_ESCAPE", result.stdout + result.stderr)

    def test_project_named_done_active_plan_passes(self):
        path = _plan_file(self.tmp, "done", "feat-done",
                          _sample(project_id="projects/done",
                                  source="proposal:projects/done:2026-12-01-done-impl"))
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_nested_project_with_done_segment_passes(self):
        directory = self.tmp / ".wopal-space" / "plans" / "group" / "done" / "app"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "feat-nested.md"
        path.write_text(_sample(
            project_id="projects/group/done/app",
            source="proposal:projects/group/done/app:2026-12-01-app-impl",
        ), encoding="utf-8")
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_active_project_ending_in_done_is_not_forced_to_parent(self):
        path = _plan_file(self.tmp, "foo/done", "feat-active",
                          _sample(project_id="projects/foo/done",
                                  source="proposal:projects/foo/done:2026-12-01-foo-impl"))
        result = self.run_cli(path, "--project", "projects/foo/done")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_scope_is_resolved_before_reading(self):
        outside = self.tmp / "outside.md"
        outside.write_text(_sample(), encoding="utf-8")
        path = _plan_file(self.tmp, "app", "feat-outside", _sample())
        path.unlink()
        path.symlink_to(outside)
        with patch.object(Path, "read_bytes", side_effect=AssertionError("out-of-scope read")):
            with self.assertRaises(PlanDocumentError) as error:
                validate_plan_file(path)
        self.assertEqual(error.exception.code, "PLAN_PATH_ESCAPE")

    def test_ambiguous_scope_requires_independent_project(self):
        content = _sample(project_id="projects/app/done", source="issue:github.com/org/app#12")
        path = _plan_file(self.tmp, "app", "feat-ambiguous", content, done=True)
        for options, expected in (((), "PLAN_SCOPE_INVALID"),
                                  (("--project", "projects/app"), "PLAN_FORMAT_INVALID")):
            with self.subTest(options=options):
                result = self.run_cli(path, *options)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(expected, result.stdout)

    def test_default_entry_leaves_no_files(self):
        path = _plan_file(self.tmp, "app", "feat-read-only", _sample())
        runtime = self.tmp / "runtime"
        runtime.mkdir()
        for source in (VERIFY_PLAN, VERIFY_PLAN.with_name("plan_document.py")):
            shutil.copyfile(source, runtime / source.name)
        env = dict(os.environ)
        for key in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX"):
            env.pop(key, None)
        before = sorted(self.tmp.rglob("*"))
        result = subprocess.run([sys.executable, str(runtime / VERIFY_PLAN.name), str(path)],
                                env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(sorted(self.tmp.rglob("*")), before)

    def test_ontology_nested_directory_rejected(self):
        directory = self.tmp / ".wopal-space" / "plans" / ".wopal" / "nested"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "feat-bad.md"
        path.write_text(_sample(project_id=".wopal",
                                source="proposal:.wopal:2026-12-01-refactor-dev-flow"),
                        encoding="utf-8")
        result = self.run_cli(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("PLAN_SCOPE_INVALID", result.stdout + result.stderr)


class TestReviewFields(_TempPlanCase):
    """Header Review/Verification fields and stage/detail consistency."""

    def _header(self, status: str | None = "proposed", review: str | None = None,
                verification: str | None = None) -> str:
        lines = [
            "# Demo Plan",
            "",
            "- **Format**: wopal-plan/v1",
            "- **Project ID**: projects/app",
            "- **Source**: proposal:projects/app:2026-12-01-app-impl",
            "- **Design Source**: projects/app/docs/DESIGN.md",
        ]
        if status is not None:
            lines.append(f"- **Status**: {status}")
        if review is not None:
            lines.append(f"- **Review**: {review}")
        if verification is not None:
            lines.append(f"- **Verification**: {verification}")
        return "\n".join(lines) + "\n"

    def _write(self, header: str, body: str = "", name: str = "feat-review") -> Path:
        return _plan_file(self.tmp, "app", name, _sample(header=header, extra=body))

    def assert_rejected(self, path: Path, *options: str) -> subprocess.CompletedProcess:
        result = self.run_cli(path, *options)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("PLAN_DOCUMENT_INVALID", result.stdout)
        return result

    def test_new_template_plan_passes_strict(self):
        path = self._write(self._header("proposed", "PENDING", "PENDING"))
        result = self.run_cli(path, "--require-review-fields")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_legacy_plan_passes_default_but_fails_strict(self):
        path = self._write(self._header(None, None, None))
        self.assertEqual(self.run_cli(path).returncode, 0)
        self.assert_rejected(path, "--require-review-fields")

    def test_existing_invalid_field_fails_even_without_strict(self):
        path = self._write(self._header("proposed", "PENDING", "maybe"))
        self.assert_rejected(path)

    def test_duplicate_review_field_rejected(self):
        header = self._header("proposed", "PENDING", "PENDING") + "- **Review**: PENDING\n"
        self.assert_rejected(self._write(header))

    def test_invalid_status_value_rejected(self):
        path = self._write(self._header("reviewing", "PENDING", "PENDING"))
        self.assert_rejected(path)
        self.assert_rejected(path, "--require-review-fields")

    def test_strict_requires_status(self):
        path = self._write(self._header(None, "PENDING", "PENDING"))
        self.assertEqual(self.run_cli(path).returncode, 0)
        self.assert_rejected(path, "--require-review-fields")

    def test_bad_date_and_case_rejected(self):
        for value in ("PASS — 2026-02-31", "pass — 2026-12-16", "PASS — 2026-12-16 extra",
                      "PASS"):
            with self.subTest(value=value):
                path = _plan_file(self.tmp, "app", "feat-bad-val",
                                  _sample(header=self._header("proposed", value, "PENDING")))
                self.assert_rejected(path)

    def test_skipped_field_passes_and_mismatched_detail_rejected(self):
        detail = "\n## Review\n\n- **Verdict**: PASS\n"
        path = self._write(self._header("proposed", "SKIPPED — 2026-12-16", "PENDING"), detail)
        self.assert_rejected(path)
        path = self._write(self._header("proposed", "SKIPPED — 2026-12-16", "PENDING"))
        self.assertEqual(self.run_cli(path, "--require-review-fields").returncode, 0)

    def test_proposed_review_requires_matching_detail(self):
        detail = "\n## Review\n\n- **Verdict**: PASS\n"
        path = self._write(self._header("proposed", "PASS — 2026-12-16", "PENDING"), detail)
        result = self.run_cli(path, "--require-review-fields")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        path = self._write(self._header("proposed", "PASS — 2026-12-16", "PENDING"))
        self.assert_rejected(path)
        detail = "\n## Review\n\n- **Verdict**: REVISE\n"
        path = self._write(self._header("proposed", "PASS — 2026-12-16", "PENDING"), detail)
        self.assert_rejected(path)

    def test_proposed_verification_must_be_pending(self):
        path = self._write(self._header("proposed", "PENDING", "PASS — 2026-12-16"))
        self.assert_rejected(path)

    def test_approved_allows_review_section_temporarily_and_verification_detail(self):
        detail = ("\n## Review\n\n- **Verdict**: PASS\n"
                  "\n## Review and Verification\n\n- **Verdict**: PASS\n")
        path = self._write(self._header("approved", "PASS — 2026-12-16", "PASS — 2026-12-16"), detail)
        self.assertEqual(self.run_cli(path).returncode, 0, path.read_text())
        # Both sections must remain unique and stage-ordered.
        path = self._write(self._header("approved", "PASS — 2026-12-16", "PASS — 2026-12-16"),
                           "\n## Review and Verification\n\n- **Verdict**: PASS\n"
                           "\n## Review\n\n- **Verdict**: PASS\n")
        self.assert_rejected(path)
        path = self._write(self._header("approved", "PASS — 2026-12-16", "PASS — 2026-12-16"),
                           "\n## Review\n\n- **Verdict**: PASS\n"
                           "\n## Review\n\n- **Verdict**: PASS\n")
        self.assert_rejected(path)

    def test_approved_verification_verdict_requires_matching_detail(self):
        path = self._write(self._header("approved", "PASS — 2026-12-16", "PASS — 2026-12-16"))
        self.assert_rejected(path)
        detail = "\n## Review and Verification\n\n- **Verdict**: REVISE\n"
        path = self._write(self._header("approved", "PASS — 2026-12-16", "PASS — 2026-12-16"), detail)
        self.assert_rejected(path)
        detail = "\n## Review and Verification\n\n- **Verdict**: PASS\n"
        path = self._write(self._header("approved", "PASS — 2026-12-16", "PASS — 2026-12-16"), detail)
        self.assertEqual(self.run_cli(path).returncode, 0, path.read_text())

    def test_approved_verification_skipped_has_no_detail(self):
        path = self._write(self._header("approved", "SKIPPED — 2026-12-16", "SKIPPED — 2026-12-16"))
        self.assertEqual(self.run_cli(path).returncode, 0, path.read_text())
        detail = "\n## Review and Verification\n\n- **Verdict**: PASS\n"
        path = self._write(self._header("approved", "SKIPPED — 2026-12-16", "SKIPPED — 2026-12-16"), detail)
        self.assert_rejected(path)

    def test_done_forbids_details_and_pending_verification(self):
        path = _plan_file(self.tmp, "app", "feat-done", _sample(
            header=self._header("done", "PASS — 2026-12-16", "PASS — 2026-12-16")), done=True)
        self.assertEqual(self.run_cli(path, "--project", "projects/app").returncode, 0)
        path = _plan_file(self.tmp, "app", "feat-done-pending", _sample(
            header=self._header("done", "PASS — 2026-12-16", "PENDING")), done=True)
        self.assert_rejected(path, "--project", "projects/app")
        path = _plan_file(self.tmp, "app", "feat-done-detail", _sample(
            header=self._header("done", "PASS — 2026-12-16", "PASS — 2026-12-16"),
            extra="\n## Review\n\n- **Verdict**: PASS\n"), done=True)
        self.assert_rejected(path, "--project", "projects/app")

    def test_done_rejects_unresolved_block_or_revise_verdicts(self):
        for field, verdict in (("Review", "BLOCK"), ("Review", "REVISE"),
                               ("Verification", "BLOCK"), ("Verification", "REVISE")):
            with self.subTest(field=field, verdict=verdict):
                review = "PASS — 2026-12-16"
                verification = "PASS — 2026-12-16"
                if field == "Review":
                    review = f"{verdict} — 2026-12-16"
                else:
                    verification = f"{verdict} — 2026-12-16"
                path = _plan_file(
                    self.tmp, "app", f"feat-done-{field.lower()}-{verdict.lower()}",
                    _sample(header=self._header("done", review, verification)), done=True)
                result = self.assert_rejected(path, "--project", "projects/app")
                self.assertIn("cannot be", result.stdout)

    def test_approved_review_block_without_detail_is_rejected(self):
        path = self._write(self._header("approved", "BLOCK — 2026-12-16", "PENDING"))
        self.assert_rejected(path)
        detail = "\n## Review\n\n- **Verdict**: BLOCK\n\nRemaining defect.\n"
        path = self._write(
            self._header("approved", "BLOCK — 2026-12-16", "PENDING"), detail)
        self.assertEqual(self.run_cli(path).returncode, 0, path.read_text())

    def test_ambiguous_or_repeated_verdict_lines_are_rejected(self):
        header = self._header("approved", "PASS — 2026-12-16", "PASS — 2026-12-16")
        for name, detail in (
            ("multi", "\n## Review and Verification\n\n- **Verdict**: PASS / BLOCK\n"),
            ("extra", "\n## Review and Verification\n\n- **Verdict**: PASS extra\n"),
            ("twice", "\n## Review and Verification\n\n- **Verdict**: PASS\n"
                       "- **Verdict**: BLOCK\n"),
        ):
            with self.subTest(name=name):
                self.assert_rejected(self._write(header, detail, name=f"feat-{name}"))

    def test_plan_has_no_partial_scope_rule(self):
        detail = ("\n## Review and Verification\n\n- **Verdict**: PASS\n"
                  "- **Scope**: partial — first stage\n")
        path = self._write(
            self._header("approved", "PASS — 2026-12-16", "PENDING"), detail)
        self.assert_rejected(path)

    def test_strict_flag_order_and_duplicate_usage(self):
        path = self._write(self._header("proposed", "PENDING", "PENDING"))
        ok = self.run_cli(path, "--require-review-fields", "--project", "projects/app")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        bad = self.run_cli(path, "--require-review-fields", "--require-review-fields")
        self.assertEqual(bad.returncode, 2, bad.stdout + bad.stderr)

    def test_shared_parse_still_ignores_new_fields(self):
        path = self._write(self._header("proposed", "PENDING", "PENDING"))
        parsed = parse_plan_document(path.read_text(), "projects/app")
        self.assertNotIn("review", parsed)
        self.assertEqual(parsed["title"], "Demo Plan")


class TestCliConsistency(unittest.TestCase):
    """Real CLI `wopal space plan view` and verify-plan.py agree on samples."""

    @classmethod
    def setUpClass(cls):
        if shutil.which("wopal") is None:
            raise AssertionError("wopal CLI is required for real CLI consistency tests")
        cls.tmp = Path(tempfile.mkdtemp())
        cls.space = cls.tmp / "space"
        cls.home = cls.tmp / "home"
        (cls.home / "config").mkdir(parents=True)
        project = cls.space / "projects" / "app"
        project.mkdir(parents=True)
        for cmd in (["git", "init", "-q"], ["git", "config", "user.email", "t@t"],
                    ["git", "config", "user.name", "t"]):
            subprocess.run(cmd, cwd=project, check=True, capture_output=True)
        (project / "README.md").write_text("# app\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=project, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=project, check=True, capture_output=True)
        project_done = cls.space / "projects" / "done"
        project_done.mkdir(parents=True)
        for cmd in (["git", "init", "-q"], ["git", "config", "user.email", "t@t"],
                    ["git", "config", "user.name", "t"]):
            subprocess.run(cmd, cwd=project_done, check=True, capture_output=True)
        (project_done / "README.md").write_text("# done\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=project_done, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=project_done, check=True, capture_output=True)
        settings = {
            "spaces": {"probe": {
                "path": str(cls.space), "name": "probe", "ontology": "none",
                "branch": "main", "type": "coding",
            }},
            "ontologies": {},
        }
        settings_path = cls.home / "config" / "settings.jsonc"
        settings_path.write_text(json.dumps(settings), encoding="utf-8")
        cls.env = dict(os.environ)
        cls.env.update({
            "HOME": str(cls.home),
            "WOPAL_HOME": str(cls.home),
            "WOPAL_SETTINGS_PATH": str(settings_path),
        })

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _cli_view(self, plan_name: str, project: str = "projects/app") -> tuple[dict, int]:
        result = subprocess.run(
            ["wopal", "space", "plan", "view", plan_name, "--project", project,
             "--json", "--space", "probe"],
            capture_output=True, text=True, env=self.env, cwd=self.space,
        )
        try:
            return json.loads(result.stdout), result.returncode
        except json.JSONDecodeError:
            return {"raw": result.stdout + result.stderr}, result.returncode

    def _verify(self, path: Path) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(VERIFY_PLAN), str(path)],
                              capture_output=True, text=True)

    def test_legal_samples_agree(self):
        samples = {
            "legal-demo": _sample(tasks="### Task 1: First\n- [x] Done\n\n### Task 2: Second\n- [ ] Done\n"),
            "legal-zero": _sample(),
        }
        for name, content in samples.items():
            with self.subTest(name=name):
                path = _plan_file(self.space, "app", name, content)
                cli, code = self._cli_view(name)
                self.assertEqual(code, 0, cli)
                verify = self._verify(path)
                self.assertEqual(verify.returncode, 0, verify.stdout + verify.stderr)
                parsed = parse_plan_document(content, "projects/app")
                self.assertEqual(parsed["title"], cli["title"])
                self.assertEqual(parsed["source"], cli["source"])
                self.assertEqual(parsed["tasks"], cli["tasks"])
                self.assertEqual(parsed["taskSummary"], cli["taskSummary"])

    def test_illegal_samples_agree_on_code(self):
        samples = {
            "legacy": (_sample(header=(
                "# Legacy\n\n- **Project ID**: projects/app\n"
                "- **Source**: proposal:projects/app:2026-12-01-app-impl\n"
            )), "PLAN_LEGACY_FORMAT_UNSUPPORTED"),
            "dup": (_sample(extra="- **Format**: wopal-plan/v1\n"), "PLAN_FORMAT_INVALID"),
            "cross": (_sample(source="proposal:projects/other:2026-12-01-app-impl"), "PLAN_FORMAT_INVALID"),
            "taskdup": (_sample(tasks="### Task A: One\n- [ ] Done\n\n### Task A: Two\n"), "PLAN_FORMAT_INVALID"),
            "unsupported": (_sample(header=(
                "# Plan\n\n- **Format**: wopal-plan/v9\n"
                "- **Project ID**: projects/app\n"
                "- **Source**: proposal:projects/app:2026-12-01-app-impl\n"
            )), "PLAN_FORMAT_UNSUPPORTED"),
        }
        for name, (content, expected_code) in samples.items():
            with self.subTest(name=name):
                path = _plan_file(self.space, "app", name, content)
                cli, code = self._cli_view(name)
                self.assertNotEqual(code, 0, cli)
                self.assertEqual(cli.get("error", {}).get("code"), expected_code, cli)
                verify = self._verify(path)
                self.assertNotEqual(verify.returncode, 0, verify.stdout)
                self.assertIn(expected_code, verify.stdout + verify.stderr)

    def test_unicode_and_utf8_samples_agree_with_real_cli(self):
        illegal = {
            "unicode-digit": _sample(source="proposal:projects/app:٢٠٢٦-١٢-٠١-app-impl"),
            "feff-issue": _sample(source="issue:github.com/org/\ufeffapp#1"),
            "u2028-title": _sample().replace("# Demo Plan", "# A\u2028B"),
        }
        for name, content in illegal.items():
            with self.subTest(name=name):
                path = _plan_file(self.space, "app", name, content)
                cli, code = self._cli_view(name)
                self.assertNotEqual(code, 0, cli)
                self.assertEqual(cli.get("error", {}).get("code"), "PLAN_FORMAT_INVALID", cli)
                verify = self._verify(path)
                self.assertNotEqual(verify.returncode, 0, verify.stdout)
                self.assertIn("PLAN_FORMAT_INVALID", verify.stdout + verify.stderr)

        legal_path = _plan_file(
            self.space, "app", "feff-task",
            _sample(tasks="### Task 1:\ufeffTitle\n- [x] Done\n"),
        )
        cli, code = self._cli_view("feff-task")
        self.assertEqual(code, 0, cli)
        verify = self._verify(legal_path)
        self.assertEqual(verify.returncode, 0, verify.stdout + verify.stderr)
        parsed = parse_plan_document(legal_path.read_text(encoding="utf-8"), "projects/app")
        self.assertEqual(parsed["tasks"], cli["tasks"])

    def test_invalid_utf8_agrees_with_real_cli(self):
        raw = _sample().encode("utf-8") + b"\xff\xfe\n"
        path = _plan_file(self.space, "app", "invalid-utf8", raw)
        cli, code = self._cli_view("invalid-utf8")
        self.assertEqual(code, 0, cli)
        verify = self._verify(path)
        self.assertEqual(verify.returncode, 0, verify.stdout + verify.stderr)
        self.assertNotIn("Traceback", verify.stderr)

    def test_symlink_escape_agrees_with_real_cli(self):
        outside = self.tmp / "outside.md"
        outside.write_text(_sample(), encoding="utf-8")
        directory = self.space / ".wopal-space" / "plans" / "app"
        directory.mkdir(parents=True, exist_ok=True)
        link = directory / "feat-link.md"
        link.symlink_to(outside)
        cli, code = self._cli_view("feat-link")
        self.assertNotEqual(code, 0, cli)
        self.assertEqual(cli.get("error", {}).get("code"), "PLAN_PATH_ESCAPE", cli)
        verify = self._verify(link)
        self.assertNotEqual(verify.returncode, 0, verify.stdout)
        self.assertIn("PLAN_PATH_ESCAPE", verify.stdout + verify.stderr)

    def test_archived_project_identity_agrees_with_real_cli(self):
        path = _plan_file(self.space, "app", "archived-wrong-project",
                          _sample(project_id="projects/app/done", source="issue:github.com/org/app#12"),
                          done=True)
        cli, code = self._cli_view("archived-wrong-project", "projects/app")
        self.assertNotEqual(code, 0, cli)
        self.assertEqual(cli.get("error", {}).get("code"), "PLAN_FORMAT_INVALID", cli)
        result = subprocess.run([sys.executable, str(VERIFY_PLAN), str(path), "--project", "projects/app"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("PLAN_FORMAT_INVALID", result.stdout)

    def test_project_named_done_agrees_with_real_cli(self):
        content = _sample(project_id="projects/done",
                          source="proposal:projects/done:2026-12-01-done-impl")
        path = _plan_file(self.space, "done", "feat-done", content)
        cli, code = self._cli_view("feat-done", "projects/done")
        self.assertEqual(code, 0, cli)
        verify = self._verify(path)
        self.assertEqual(verify.returncode, 0, verify.stdout + verify.stderr)


if __name__ == "__main__":
    unittest.main()
