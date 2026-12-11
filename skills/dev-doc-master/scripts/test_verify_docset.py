#!/usr/bin/env python3
"""Glossary integration tests for the real docset gate."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("verify-docset.py")
MAIN = """# Project

> **Status**: Active
> **Updated**: 2026-01-01

## Overview

The service manages subscriptions.
"""
GLOSSARY = """# Domain Glossary

> **Status**: Active
> **Updated**: 2026-01-01
> **Scope**: Subscriptions

## Terms

| Term | Definition |
|---|---|
| Subscription | An agreement between a customer and a service. |
"""


class GlossaryGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.docs = Path(self.temp.name)
        self.main = self.docs / "DESIGN.md"
        self.glossary = self.docs / "GLOSSARY.md"
        self.main.write_text(MAIN, encoding="utf-8")

    def run_gate(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.docs)],
            capture_output=True, text=True, check=False,
        )

    def assert_gate(self, expected, message=None):
        result = self.run_gate()
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        if message:
            self.assertIn(message, result.stdout)

    def register(self):
        self.main.write_text(
            MAIN.replace("## Overview", "> **Companion Documents**: `./GLOSSARY.md`\n\n## Overview"),
            encoding="utf-8",
        )

    def test_glossary_is_optional(self):
        self.assert_gate(0)

    def test_valid_registered_glossary(self):
        self.register()
        self.glossary.write_text(GLOSSARY, encoding="utf-8")
        self.assert_gate(0)

    def test_missing_registered_glossary_fails(self):
        self.register()
        self.assert_gate(1, "broken link ./GLOSSARY.md")

    def test_missing_bare_glossary_reference_fails(self):
        self.main.write_text(MAIN.replace("## Overview", "> **Companion Documents**: `GLOSSARY.md`\n\n## Overview"), encoding="utf-8")
        self.assert_gate(1, "broken link GLOSSARY.md")

    def test_glossary_label_is_not_registration(self):
        self.main.write_text(MAIN.replace("## Overview", "> **Companion Documents**: [GLOSSARY.md](./DESIGN.md)\n\n## Overview"), encoding="utf-8")
        self.glossary.write_text(GLOSSARY, encoding="utf-8")
        self.assert_gate(1, "missing Companion Documents registration")

    def test_markdown_glossary_target_is_registration(self):
        self.main.write_text(MAIN.replace("## Overview", "> **Companion Documents**: [Terms](GLOSSARY.md)\n\n## Overview"), encoding="utf-8")
        self.glossary.write_text(GLOSSARY, encoding="utf-8")
        self.assert_gate(0)

    def test_unregistered_glossary_fails(self):
        self.glossary.write_text(GLOSSARY, encoding="utf-8")
        self.assert_gate(1, "GLOSSARY.md: missing Companion Documents registration")

    def test_glossary_is_scanned_for_broken_links(self):
        self.register()
        self.glossary.write_text(GLOSSARY + "\n[Contract](./missing.md)\n", encoding="utf-8")
        self.assert_gate(1, "broken link ./missing.md")

    def test_glossary_cannot_link_transient_proposal(self):
        self.register()
        target = self.docs / "proposals/proposed/feature/2026-01-01-subscription.md"
        target.parent.mkdir(parents=True)
        target.write_text("# Proposal\n", encoding="utf-8")
        self.glossary.write_text(GLOSSARY + f"\n[Proposal](./{target.relative_to(self.docs)})\n", encoding="utf-8")
        self.assert_gate(1, "transient proposal link")

    def test_glossary_rejects_unfilled_template(self):
        self.register()
        self.glossary.write_text(GLOSSARY.replace("Subscription |", "<canonical term> |"), encoding="utf-8")
        self.assert_gate(1, "unreplaced template placeholder")


class KeyDecisionsAndReferencesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "project-a"
        self.docs = self.project / "docs"
        self.docs.mkdir(parents=True)
        (self.project / "AGENTS.md").write_text("# Rules\n", encoding="utf-8")
        (self.project / "packages/app").mkdir(parents=True)
        (self.project / "packages/app/AGENTS.md").write_text("# App Rules\n", encoding="utf-8")

        self.other = self.root / "project-b" / "docs"
        self.other.mkdir(parents=True)
        (self.other / "DESIGN.md").write_text("# Other\n", encoding="utf-8")

        self.proposal = self.docs / "proposals/implemented/testing/2026-11-26-sample.md"
        self.proposal.parent.mkdir(parents=True)
        self.proposal.write_text("# Sample\n\nStatus: implemented\n", encoding="utf-8")

        self.main = self.docs / "DESIGN.md"
        self.main.write_text(
            "# Project A\n\n"
            "> **Status**: Active\n"
            "> **Updated**: 2026-11-29\n"
            "> **Parent Architecture**: `N/A`\n"
            "> **Parent Product**: `N/A`\n\n"
            "## Module Architecture\n\n"
            "| Module | Responsibility | Source Carrier | Sub-DESIGN |\n"
            "|---|---|---|---|\n"
            "| Gates | Quality gates | `src/gates/` | [DESIGN-gates.md](./DESIGN-gates.md) |\n"
            "| Core | Core runtime | `src/core/` | [DESIGN-core.md](./DESIGN-core.md) |\n\n"
            "## Business Rules and Failure Boundaries\n\n"
            "All modules stay within project scope.\n",
            encoding="utf-8",
        )
        self.core = self.docs / "DESIGN-core.md"
        self.core.write_text(
            "# DESIGN — Core\n\n"
            "> **Status**: Active\n"
            "> **Updated**: 2026-11-29\n"
            "> **Parent**: `./DESIGN.md`\n"
            "> **Parent Architecture**: `N/A`\n"
            "> **Parent Product**: `N/A`\n\n"
            "## Overview and Scope\n\n"
            "Core runtime.\n\n"
            "## Business Rules and Failure Boundaries\n\n"
            "Fails closed on invalid config.\n",
            encoding="utf-8",
        )
        self.gates = self.docs / "DESIGN-gates.md"
        self.gates_base = (
            "# DESIGN — Gates\n\n"
            "> **Status**: Active\n"
            "> **Updated**: 2026-11-29\n"
            "> **Parent**: `./DESIGN.md`\n"
            "> **Parent Architecture**: `N/A`\n"
            "> **Parent Product**: `N/A`\n\n"
            "## Overview and Scope\n\n"
            "Quality gates for this repo.\n\n"
            "## Business Rules and Failure Boundaries\n\n"
            "Gates exit 1 on violation; the baseline may only shrink "
            "([decision](./proposals/implemented/testing/2026-11-26-sample.md)).\n"
        )
        self.gates.write_text(self.gates_base, encoding="utf-8")

    def run_gate(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.docs), "--main", "DESIGN.md"],
            capture_output=True, text=True, check=False,
        )

    def assert_gate(self, expected, message=None):
        result = self.run_gate()
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        if message:
            self.assertIn(message, result.stdout)

    def assert_warns(self, message):
        """An advisory finding: the gate passes but reports the concern."""
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        warn_lines = [line for line in result.stdout.splitlines() if "WARN:" in line]
        self.assertTrue(warn_lines, result.stdout)
        self.assertTrue(
            any(message in line for line in warn_lines),
            f"{message!r} not found in:\n" + "\n".join(warn_lines),
        )

    def test_subdesign_inline_decision_link_and_omitted_references_pass(self):
        self.assert_gate(0)

    def test_module_subdesign_requires_overview_anchor(self):
        self.core.write_text(
            self.core.read_text(encoding="utf-8").replace("## Overview and Scope", "## Purpose"),
            encoding="utf-8",
        )
        self.assert_gate(1, "DESIGN-core.md: missing required '## Overview and Scope' section")

    def test_module_subdesign_requires_business_rules_anchor(self):
        self.core.write_text(
            self.core.read_text(encoding="utf-8").replace(
                "## Business Rules and Failure Boundaries", "## Boundaries"
            ),
            encoding="utf-8",
        )
        self.assert_gate(1, "DESIGN-core.md: missing required '## Business Rules and Failure Boundaries' section")

    def test_module_subdesign_accepts_ampersand_business_rules_heading(self):
        self.core.write_text(
            self.core.read_text(encoding="utf-8").replace(
                "## Business Rules and Failure Boundaries", "## Business Rules & Failure Boundaries"
            ),
            encoding="utf-8",
        )
        self.assert_gate(0)

    def test_module_subdesign_does_not_require_conditional_anchors(self):
        """Interfaces, state model and references are conditional, not mandatory."""
        text = self.core.read_text(encoding="utf-8")
        for conditional in ("## Usage and Interface Contracts", "## Data and State Model", "## References"):
            text = text.replace(conditional, "## Retired Section")
        self.core.write_text(text, encoding="utf-8")
        self.assert_gate(0)

    def test_inline_decision_link_to_proposal_is_allowed(self):
        self.assert_gate(0)
        self.assertIn("2026-11-26-sample", self.gates.read_text(encoding="utf-8"))

    def test_external_url_and_cross_repo_references_pass(self):
        self.gates.write_text(
            self.gates_base
            + "\n## References\n\n"
            + "| Document | Purpose |\n"
            + "|---|---|\n"
            + "| [External Spec](https://example.com/spec) | Upstream standard |\n"
            + "| [Project B](../../project-b/docs/DESIGN.md) | Cross-repo consumer |\n",
            encoding="utf-8",
        )
        self.assert_gate(0)

    def test_same_docset_sibling_in_references_warns(self):
        self.gates.write_text(
            self.gates_base
            + "\n## References\n\n"
            + "| Document | Purpose |\n"
            + "|---|---|\n"
            + "| [Core](./DESIGN-core.md) | Sibling module |\n",
            encoding="utf-8",
        )
        self.assert_warns("same-docset document './DESIGN-core.md' must not appear in References")

    def test_legacy_reference_documents_heading_still_enforced(self):
        self.gates.write_text(
            self.gates_base
            + "\n## Reference Documents\n\n"
            + "| Document | Purpose |\n"
            + "|---|---|\n"
            + "| [Core](./DESIGN-core.md) | Sibling module |\n",
            encoding="utf-8",
        )
        self.assert_warns("same-docset document './DESIGN-core.md' must not appear in References")

    def test_same_project_proposal_in_references_warns(self):
        self.gates.write_text(
            self.gates_base
            + "\n## References\n\n"
            + "| Document | Purpose |\n"
            + "|---|---|\n"
            + "| [Sample](./proposals/implemented/testing/2026-11-26-sample.md) | Settled decision |\n",
            encoding="utf-8",
        )
        self.assert_warns("project proposal './proposals/implemented/testing/2026-11-26-sample.md' must not appear in References")

    def test_same_project_agents_in_references_warns(self):
        self.gates.write_text(
            self.gates_base
            + "\n## References\n\n"
            + "| Document | Purpose |\n"
            + "|---|---|\n"
            + "| [AGENTS](../AGENTS.md) | Repo rules |\n"
            + "| `packages/app/AGENTS.md` | Package rules |\n",
            encoding="utf-8",
        )
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("WARN", result.stdout)
        self.assertIn("project rules file '../AGENTS.md'", result.stdout)
        self.assertIn("project rules file 'packages/app/AGENTS.md'", result.stdout)

    def test_long_document_and_legacy_key_decisions_warn_but_pass(self):
        self.gates.write_text(
            self.gates_base
            + "\n## Key Decisions\n\n"
            + "| Decision | Summary & Rationale | Proposal |\n"
            + "|---|---|---|\n"
            + "| Sample gate | Enforces baseline shrinking | N/A |\n"
            + "\n".join(f"filler line {n}" for n in range(520))
            + "\n",
            encoding="utf-8",
        )
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("WARN", result.stdout)
        self.assertIn("legacy '## Key Decisions' section", result.stdout)
        self.assertIn("lines (target <= 300)", result.stdout)

    def test_header_duplicate_markdown_link_in_references_fails(self):
        self.gates.write_text(
            self.gates_base
            + "\n## References\n\n"
            + "- [Main](./DESIGN.md)\n",
            encoding="utf-8",
        )
        self.assert_gate(1, "listed in both header and end section")


class StrictAndExtendedGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "project-x"
        self.docs = self.project / "docs"
        self.docs.mkdir(parents=True)
        (self.project / "src/core").mkdir(parents=True)
        (self.project / "src/core/index.ts").write_text("export const ok = true;\n", encoding="utf-8")

        self.main = self.docs / "DESIGN.md"
        self.main.write_text(
            "# Project X\n\n"
            "> **Status**: Active\n"
            "> **Updated**: 2026-12-10\n"
            "> **Parent Architecture**: `N/A`\n"
            "> **Parent Product**: `N/A`\n\n"
            "## Module Architecture\n\n"
            "| Module | Responsibility | Source Carrier | Sub-DESIGN |\n"
            "|---|---|---|---|\n"
            "| Core | Core runtime | `src/core/` | [DESIGN-core.md](./DESIGN-core.md) |\n\n"
            "## Business Rules and Failure Boundaries\n\n"
            "All modules stay within project scope.\n",
            encoding="utf-8",
        )
        self.core = self.docs / "DESIGN-core.md"
        self.core_base = (
            "# DESIGN — Core\n\n"
            "> **Status**: Active\n"
            "> **Updated**: 2026-12-10\n"
            "> **Parent**: `./DESIGN.md`\n"
            "> **Parent Architecture**: `N/A`\n"
            "> **Parent Product**: `N/A`\n\n"
            "## Overview and Scope\n\n"
            "Core runtime implemented in `src/core/index.ts`.\n\n"
            "## Business Rules and Failure Boundaries\n\n"
            "Fails closed on invalid config.\n"
        )
        self.core.write_text(self.core_base, encoding="utf-8")

    def run_gate(self, *extra_args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.docs), "--main", "DESIGN.md", *extra_args],
            capture_output=True, text=True, check=False,
        )

    def test_clean_docset_passes_strict(self):
        result = self.run_gate("--strict")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_strict_allows_advisory_but_fails_on_warn(self):
        self.core.write_text(
            self.core_base
            + "\n## Key Decisions\n\n"
            + "Legacy note.\n"
            + "\n".join(f"line {i}" for i in range(520))
            + "\n",
            encoding="utf-8",
        )
        result = self.run_gate("--strict")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("WARN (advisory):", result.stdout)

        # Adding a non-advisory WARN (broken anchor) fails under --strict
        self.core.write_text(
            self.core_base + "\nSee [Main](./DESIGN.md#nonexistent-anchor).\n",
            encoding="utf-8",
        )
        non_strict = self.run_gate()
        self.assertEqual(non_strict.returncode, 0, non_strict.stdout + non_strict.stderr)
        self.assertIn("broken anchor '#nonexistent-anchor'", non_strict.stdout)

        strict = self.run_gate("--strict")
        self.assertEqual(strict.returncode, 1, strict.stdout + strict.stderr)
        self.assertIn("broken anchor '#nonexistent-anchor'", strict.stdout)

    def test_valid_cross_doc_anchor_passes_strict(self):
        self.core.write_text(
            self.core_base + "\nSee [Map](./DESIGN.md#module-architecture).\n",
            encoding="utf-8",
        )
        result = self.run_gate("--strict")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_updated_date_must_live_in_header(self):
        self.core.write_text(
            self.core_base.replace("> **Updated**: 2026-12-10\n", "")
            + "\nSee date 2026-12-10 in prose.\n",
            encoding="utf-8",
        )
        result = self.run_gate()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("header missing valid 'Updated' date", result.stdout)

    def test_process_state_skips_code_and_catches_status_leakage(self):
        self.core.write_text(
            self.core_base
            + "\nInline `deprecated` and `TODO_MODE` are allowed.\n\n"
            + "```json\n{\"deprecated\": true, \"note\": \"WIP\"}\n```\n",
            encoding="utf-8",
        )
        clean = self.run_gate("--strict")
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)

        self.core.write_text(self.core_base + "\nThis endpoint is WIP and 待修.\n", encoding="utf-8")
        dirty = self.run_gate()
        self.assertEqual(dirty.returncode, 1, dirty.stdout + dirty.stderr)
        self.assertIn("process-state term 'WIP'", dirty.stdout)
        self.assertIn("process-state term '待修'", dirty.stdout)

    def test_heading_conventions_enforce_english_and_no_numbering(self):
        self.core.write_text(
            self.core_base + "\n## 1. Numbered Section\n\nBody.\n",
            encoding="utf-8",
        )
        numbered = self.run_gate()
        self.assertEqual(numbered.returncode, 1, numbered.stdout + numbered.stderr)
        self.assertIn("numbered heading", numbered.stdout)

        self.core.write_text(
            self.core_base + "\n## 中文标题\n\nBody.\n",
            encoding="utf-8",
        )
        chinese = self.run_gate()
        self.assertEqual(chinese.returncode, 1, chinese.stdout + chinese.stderr)
        self.assertIn("non-English heading", chinese.stdout)

    def test_missing_source_carrier_and_source_path_warn_and_fail_strict(self):
        self.main.write_text(
            self.main.read_text(encoding="utf-8").replace("`src/core/`", "`src/deleted/`"),
            encoding="utf-8",
        )
        self.core.write_text(
            self.core_base.replace("`src/core/index.ts`", "`src/core/missing.ts`"),
            encoding="utf-8",
        )
        result = self.run_gate("--strict")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Source Carrier 'src/deleted' does not exist on disk", result.stdout)
        self.assertIn("referenced source path 'src/core/missing.ts' does not exist on disk", result.stdout)

    def test_large_design_shrinkage_warns_in_check_sync(self):
        subprocess.run(["git", "init"], cwd=self.project, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.project, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.project, check=True, capture_output=True)
        long_core = self.core_base + "\n" + "\n".join(f"- Contract rule {i}" for i in range(120)) + "\n"
        self.core.write_text(long_core, encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.project, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=self.project, check=True, capture_output=True)

        # Shrink DESIGN-core.md by >60%
        self.core.write_text(self.core_base, encoding="utf-8")
        non_strict = self.run_gate("--check-sync")
        self.assertEqual(non_strict.returncode, 0, non_strict.stdout + non_strict.stderr)
        self.assertIn("Contract Preservation Check", non_strict.stdout)

        strict = self.run_gate("--check-sync", "--strict")
        self.assertEqual(strict.returncode, 1, strict.stdout + strict.stderr)
        self.assertIn("Contract Preservation Check", strict.stdout)

    def test_dotfile_carrier_and_package_relative_src_path_pass_strict(self):
        (self.project / ".github/workflows").mkdir(parents=True)
        (self.project / ".github/workflows/ci.yml").write_text("name: ci\n", encoding="utf-8")
        (self.project / "apps/desktop/src/main").mkdir(parents=True)
        (self.project / "apps/desktop/src/main/index.ts").write_text("export {};\n", encoding="utf-8")

        self.main.write_text(
            "# Project X\n\n"
            "> **Status**: Active\n"
            "> **Updated**: 2026-12-10\n"
            "> **Parent Architecture**: `N/A`\n"
            "> **Parent Product**: `N/A`\n\n"
            "## Module Architecture\n\n"
            "| Module | Responsibility | Source Carrier | Sub-DESIGN |\n"
            "|---|---|---|---|\n"
            "| Core | Core runtime | `src/core/`, `.github/workflows/ci.yml` | [DESIGN-core.md](./DESIGN-core.md) |\n"
            "| Desktop | Desktop app | `apps/desktop` | [DESIGN-desktop.md](./DESIGN-desktop.md) |\n\n"
            "## Business Rules and Failure Boundaries\n\n"
            "All modules stay within project scope.\n",
            encoding="utf-8",
        )
        (self.docs / "DESIGN-desktop.md").write_text(
            "# DESIGN — Desktop\n\n"
            "> **Status**: Active\n"
            "> **Updated**: 2026-12-10\n"
            "> **Parent**: `./DESIGN.md`\n"
            "> **Parent Architecture**: `N/A`\n"
            "> **Parent Product**: `N/A`\n\n"
            "## Overview and Scope\n\n"
            "Desktop entry lives in `src/main/index.ts`.\n\n"
            "## Business Rules and Failure Boundaries\n\n"
            "Single-instance lock enforced.\n",
            encoding="utf-8",
        )
        result = self.run_gate("--strict")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_temporary_non_design_doc_links_fail(self):
        (self.docs / "TODO.md").write_text("# Temporary tracker\n", encoding="utf-8")
        self.core.write_text(
            self.core_base
            + "\nSee [deferred items](./TODO.md), `./PLAN-TODOS.md`, and `.tmp/review.md`.\n",
            encoding="utf-8",
        )
        result = self.run_gate()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("temporary/non-design document link './TODO.md'", result.stdout)
        self.assertIn("temporary/non-design document link './PLAN-TODOS.md'", result.stdout)
        self.assertIn("temporary/non-design document link '.tmp/review.md'", result.stdout)


if __name__ == "__main__":
    unittest.main()
