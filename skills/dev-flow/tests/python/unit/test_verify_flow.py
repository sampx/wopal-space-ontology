"""Flow check contract tests: real isolated Git, controlled CLI query boundary."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/verify-flow.py"
spec = importlib.util.spec_from_file_location("verify_flow", SCRIPT)
flow = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = flow
spec.loader.exec_module(flow)

PROJECT = "projects/app"
NAME = "2026-12-19-demo-flow"
SOURCE = f"proposal:{PROJECT}:{NAME}"
ISSUE = "issue:github.com/org/app#1"
ID = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def proposal(status="approved", mode="direct", *, review=None):
    review_line = f"- **Review**: {review}\n" if review else ""
    fields = (f"{review_line}- **Verification**: PENDING\n"
              "- **Approved**: 2026-12-19 — Test\n"
              f"- **Delivery**: {mode}\n") if status == "approved" else (
              f"{review_line}- **Verification**: PENDING\n")
    return (f"# Demo\n\nStatus: {status}\n\n- **Class**: process\n"
            "- **Created**: 2026-12-19\n" + fields +
            "\n## Problem\n\nA missed record.\n\n## Design Basis\n\nExisting rules.\n\n"
            "## Proposal\n\nCheck the record.\n\n## Acceptance criteria\n\nCheck the output.\n")


def plan(status, source, done=False, *, review=None):
    review_line = f"- **Review**: {review}\n" if review else ""
    verification = "PASS — 2026-12-19" if status == "done" else "PENDING"
    return (f"# Demo Plan\n\n- **Format**: wopal-plan/v1\n- **Project ID**: {PROJECT}\n"
            f"- **Source**: {source}\n- **Design Source**: projects/app/docs/DESIGN.md\n"
            f"- **Status**: {status}\n{review_line}- **Verification**: {verification}\n"
            f"\n## Implementation\n\n### Task 1: Check record\n- [{'x' if done else ' '}] Done\n")


class FixtureCheck(flow.Check):
    """Controlled responses follow the existing CLI JSON contract, not the checker."""

    def __init__(self, fixture, args):
        super().__init__(fixture.root, args)
        self.fixture = fixture

    def cli(self, *args):
        f = self.fixture
        if f.cli_error:
            raise flow.Unknown("Controlled CLI failure")
        if args[:2] == ("df", "status"):
            graph = json.loads(f.graph_path.read_text()) if f.graph_path.exists() else f.empty_graph()
            if f.change_graph:
                f.graph_path.write_text(json.dumps({**graph, "revision": "changed"}))
            return {"graph": graph, "revision": graph["revision"]}
        if args[:2] == ("proposal", "view"):
            project = args[args.index("--project") + 1] if "--project" in args else None
            p = f.product_path if project is None else f.proposal_paths.get(project, f.proposal_path)
            result = {"proposalName": p.stem, "path": str(p.relative_to(f.root)),
                      "document": p.read_text()}
            result.update({"productId": "demo"} if project is None else {"projectId": project})
            return result
        if args[:2] == ("issue", "view"):
            repository = args[args.index("--repository") + 1]
            host, owner, repo = repository.split("/")
            return {"projectIds": f.issue_project_map.get(repository, f.issue_projects), "number": int(args[2]),
                    "repository": {"host": host, "owner": owner, "repo": repo},
                    "state": "closed" if f.issue_closed else "open"}
        if args[:2] == ("projects", "list"):
            items = [{"id": project, "path": project} for project in f.registered_projects]
            return {"items": items, "total": len(items)}
        if args[:2] == ("plan", "list"):
            source = args[args.index("--source") + 1]
            project = args[args.index("--project") + 1]
            rows = [r for r in f.plan_rows if r["source"] == source and r["projectId"] == project]
            offset = int(args[args.index("--offset") + 1])
            return {"items": rows[offset:offset + 1], "offset": offset,
                    "total": len(rows) + int(f.partial_page),
                    "hasMore": offset + 1 < len(rows), "failures": []}
        raise AssertionError(f"Unexpected CLI query: {args}")


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="verify-flow-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / "space"
        self.root.mkdir()
        home = self.root.parent / "home"
        home.mkdir()
        env = patch.dict(os.environ, {
            "HOME": str(home), "WOPAL_HOME": str(home / "wopal"),
            "XDG_CONFIG_HOME": str(home / "config"), "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0",
        })
        env.start()
        self.addCleanup(env.stop)
        self.repo = self.root / PROJECT
        self.repo.mkdir(parents=True)
        self.git(self.root, "init", "-q", "-b", "main")
        self.git(self.repo, "init", "-q", "-b", "main")
        write(self.root / ".gitignore", "projects/\n.worktrees/\n")
        write(self.root / ".wopal-space/STRUCTURE.md", "# Test space\n")
        self.graph_path = self.root / ".wopal-space/flow-graph.json"
        self.proposal_path = self.repo / "docs/proposals/proposed/process" / (NAME + ".md")
        self.product_path = self.root / "docs/products/demo/proposals/proposed/process" / (NAME + ".md")
        self.plan_rows = []
        self.registered_projects = [PROJECT]
        self.proposal_paths = {}
        self.issue_project_map = {}
        self.issue_projects = [PROJECT]
        self.issue_closed = False
        self.partial_page = False
        self.cli_error = False
        self.change_graph = False
        self.commit(self.root)
        self.set_proposal()

    def git(self, repo, *args):
        return subprocess.check_output(
            ["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
             "-c", "commit.gpgsign=false", *args], text=True, stderr=subprocess.PIPE).strip()

    def commit(self, repo):
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-qm", "test fixture")
        return self.git(repo, "rev-parse", "HEAD")

    def set_proposal(self, status="approved", mode="direct", save=True):
        write(self.proposal_path, proposal(status, mode))
        if save:
            self.base = self.commit(self.repo)

    def add_plan(self, name, status, source=SOURCE, completed=False, save=True):
        p = self.root / ".wopal-space/plans/app"
        if status == "done":
            p /= "done"
        p = write(p / (name + ".md"), plan(status, source, completed))
        self.plan_rows.append({"planName": name, "projectId": PROJECT, "source": source,
                               "path": str(p.relative_to(self.root)),
                               "taskSummary": {"total": 1, "completed": int(completed)}})
        if save:
            self.commit(self.root)
        return p

    def empty_graph(self):
        return {"schema": "wopal-flow-graph/v1", "space": "test", "revision": None,
                "nodes": [], "edges": [], "groups": []}

    def graph(self, nodes, edges=(), save=True):
        graph = {**self.empty_graph(), "revision": "test-revision",
                 "nodes": list(nodes), "edges": list(edges)}
        write(self.graph_path, json.dumps(graph))
        if save:
            self.commit(self.root)

    def node(self, stage="pending", source=SOURCE, mode="direct", **overrides):
        work = None if stage == "pending" else {
            "relativePath": PROJECT, "branch": "main", "baseCommit": self.base}
        return {"id": ID, "projectId": PROJECT, "title": "Test", "status": stage,
                "source": {"kind": "issue" if source.startswith("issue:") else "proposal",
                           "locator": source}, "workflowMode": mode, "planIds": [],
                "targetBranch": None if stage == "pending" else "main", "worktree": work,
                "reviewCommit": None, "reviewResult": None, "userAcceptance": None,
                "delivery": None, **overrides}

    def check(self, target=None, **options):
        args = argparse.Namespace(target=str(target or self.proposal_path),
                                  project=None, authorized_direct=False,
                                  deferred=False, requires=[])
        vars(args).update(options)
        check = FixtureCheck(self, args)
        try:
            result, messages = check.decide()
        except flow.Unknown as exc:
            result, messages = "UNKNOWN", [str(exc)]
        except flow.Incomplete as exc:
            result, messages = "INCOMPLETE", [str(exc)]
        return result, " ".join(messages)

    def expect(self, outcome, message, target=None, **options):
        actual, text = self.check(target, **options)
        self.assertEqual(outcome, actual, text)
        self.assertIn(message, text)

    def test_approval_without_node_and_saved_graph(self):
        self.expect("INCOMPLETE", "Register the authorized delivery")
        self.graph([self.node()], save=False)
        self.expect("INCOMPLETE", "Commit the current Flow Graph")
        self.commit(self.root)
        self.expect("OK", "Prepare the authorized workspace")
        self.expect("INCOMPLETE", "already registered", deferred=True)

    def test_draft_and_explicit_deferral(self):
        self.expect("WAIT", "explicitly deferred", deferred=True)
        self.set_proposal("proposed")
        self.expect("WAIT", "pre-work review is optional")
        write(self.proposal_path, proposal("proposed", review="PASS — 2026-12-19"))
        self.commit(self.repo)
        self.expect("WAIT", "Wait for explicit user approval")
        self.set_proposal("proposed")
        self.graph([self.node()])
        self.expect("INCOMPLETE", "not approved")

    def test_unsaved_approval(self):
        self.set_proposal("proposed")
        self.set_proposal(save=False)
        self.expect("INCOMPLETE", "approved Proposal")

    def test_proposal_plan_four_stages(self):
        self.set_proposal(mode="plan")
        self.expect("WAIT", "Prepare the Plan")
        p = self.add_plan("current", "proposed")
        self.expect("WAIT", "pre-work review", p)
        write(p, plan("approved", SOURCE))
        self.expect("INCOMPLETE", "Commit the approved Plan", p)
        self.commit(self.root)
        self.expect("INCOMPLETE", "Register the authorized delivery", p)
        self.graph([self.node(mode="plan", planIds=["current"])])
        self.expect("OK", "Prepare the authorized workspace", p)

    def test_done_plan_path_resolves_registered_owner(self):
        self.set_proposal(mode="plan")
        old = self.add_plan("old", "done", completed=True)
        self.expect("OK", "Plan completed", old)
        # The archive directory itself does not identify a registered project.
        self.registered_projects = [PROJECT, PROJECT + "/done"]
        self.expect("UNKNOWN", "no unique registered project owner", old)
        self.registered_projects = []
        self.expect("UNKNOWN", "no unique registered project owner", old)

    def test_direct_proposal_detects_conflicting_plan_for_both_targets(self):
        self.add_plan("conflict", "approved")
        self.expect("INCOMPLETE", "Direct Proposal must not have an active Plan")
        self.graph([self.node()])
        for target in (self.proposal_path, ID):
            with self.subTest(target=target):
                self.expect("INCOMPLETE", "Direct Proposal must not have an active Plan", target)

    def test_approved_plan_is_not_hidden_by_draft(self):
        self.set_proposal(mode="plan")
        self.add_plan("draft", "proposed")
        self.add_plan("approved", "approved", save=False)
        for target in (self.proposal_path,):
            self.expect("INCOMPLETE", "Commit the approved Plan", target)
            self.expect("INCOMPLETE", "Register the authorized delivery", target)
        self.commit(self.root)
        self.expect("INCOMPLETE", "Register the authorized delivery")
        self.expect("WAIT", "explicitly deferred", deferred=True)
        self.graph([self.node(mode="plan", planIds=["approved"])])
        self.expect("OK", "Prepare the authorized workspace")

    def test_historical_plan_does_not_hide_current_plan(self):
        self.set_proposal(mode="plan")
        self.add_plan("old", "done", completed=True)
        self.expect("WAIT", "historical Plans")
        self.add_plan("new", "approved")
        self.expect("INCOMPLETE", "Register the authorized delivery")
        self.graph([self.node(mode="plan", planIds=["new"])])
        self.expect("OK", "Prepare the authorized workspace")

    def test_issue_direct_and_plan_authorization(self):
        self.expect("WAIT", "authorization", ISSUE)
        self.issue_closed = True
        self.expect("WAIT", "authorization", ISSUE)
        self.expect("INCOMPLETE", "Register the authorized delivery", ISSUE, authorized_direct=True)
        self.graph([self.node(source=ISSUE)])
        self.expect("OK", "Prepare the authorized workspace", ISSUE, authorized_direct=True)
        self.graph([self.node(source=ISSUE, mode="plan", planIds=["ip"])])
        self.add_plan("ip", "approved", source=ISSUE)
        self.expect("OK", "Prepare the authorized workspace", ISSUE)
        self.expect("INCOMPLETE", "Direct authorization conflicts", ISSUE, authorized_direct=True)

    def test_issue_direct_implementation_handoff(self):
        n = self.node("implementing", source=ISSUE)
        self.graph([n])
        self.expect("OK", "Continue implementation", ISSUE, authorized_direct=True)
        n.update(status="validating", reviewCommit=self.base)
        self.graph([n])
        self.expect("WAIT", "Confirm independent implementation review", ISSUE)
        n["reviewResult"] = {"status": "passed"}
        self.graph([n])
        self.expect("INCOMPLETE", "retrievable Issue Direct review evidence", ISSUE)
        n["reviewResult"]["note"] = "Independent report and disposition at review record 1"
        self.graph([n])
        self.expect("WAIT", "Request user acceptance", ISSUE)
        n.update(userAcceptance={"status": "passed"}, status="done",
                 delivery={"outcome": "merged", "landedCommit": self.base})
        self.graph([n])
        self.expect("OK", "preserve done snapshot", ISSUE)
        self.graph([])
        self.issue_closed = True
        self.expect("WAIT", "Closed Issue does not establish delivery", ISSUE)
        self.expect("UNKNOWN", "Node not found", ID)

    def test_retained_done_node_does_not_hide_current_unlinked_plan(self):
        self.set_proposal(mode="plan")
        self.add_plan("old", "done", completed=True)
        self.graph([self.node("done", mode="plan", planIds=["old"],
                              reviewResult={"status": "passed"}, userAcceptance={"status": "passed"},
                              delivery={"outcome": "merged", "landedCommit": self.base})])
        current = self.add_plan("current", "proposed")
        self.expect("WAIT", "pre-work review")
        write(current, plan("approved", SOURCE))
        self.commit(self.root)
        self.expect("INCOMPLETE", "Register the authorized delivery")
        self.expect("WAIT", "explicitly deferred", deferred=True)
        # The old done node must not bypass saving the current approval.
        write(self.proposal_path, proposal(mode="plan").replace("Check the record.", "Check current record."))
        self.expect("INCOMPLETE", "Save the current registered Proposal", deferred=True)
        self.commit(self.repo)
        self.expect("WAIT", "explicitly deferred", deferred=True)

    def test_multiple_linked_plans_and_explicit_dependency(self):
        self.set_proposal(mode="plan")
        self.add_plan("one", "approved", completed=True)
        self.add_plan("two", "approved", completed=True)
        self.graph([self.node(mode="plan", planIds=["one", "two"])])
        self.expect("OK", "Prepare the authorized workspace")
        self.expect("UNKNOWN", "prerequisite is absent", requires=[OTHER])

    def test_issue_project_identity(self):
        self.issue_projects = [PROJECT, "projects/lib"]
        self.expect("UNKNOWN", "specify --project", ISSUE)
        self.expect("WAIT", "authorization", ISSUE, project=PROJECT)
        self.expect("UNKNOWN", "not associated", ISSUE, project="projects/other")

    def test_same_proposal_name_and_issue_number_in_different_repositories(self):
        lib = self.root / "projects/lib"
        lib.mkdir()
        self.git(lib, "init", "-q", "-b", "main")
        p = write(lib / "docs/proposals/proposed/process" / (NAME + ".md"), proposal())
        self.commit(lib)
        self.proposal_paths["projects/lib"] = p
        self.issue_project_map["github.com/org/lib"] = ["projects/lib"]
        self.graph([self.node()])
        self.expect("OK", "Prepare the authorized workspace")
        self.expect("INCOMPLETE", "Register the authorized delivery", p)
        self.graph([self.node(source=ISSUE)])
        self.expect("OK", "Prepare the authorized workspace", ISSUE, authorized_direct=True)
        self.expect("INCOMPLETE", "Register the authorized delivery",
                    "issue:github.com/org/lib#1", authorized_direct=True)

    def test_issue_plan_approval_without_registration(self):
        p = self.add_plan("issue-plan", "proposed", source=ISSUE)
        self.expect("WAIT", "pre-work review", ISSUE)
        self.expect("INCOMPLETE", "Direct authorization conflicts", ISSUE, authorized_direct=True)
        write(p, plan("approved", ISSUE))
        self.commit(self.root)
        self.add_plan("issue-draft", "proposed", source=ISSUE)
        self.expect("INCOMPLETE", "Register the authorized delivery", ISSUE)
        self.graph([self.node(source=ISSUE, mode="plan", planIds=["issue-plan"])])
        self.expect("OK", "Prepare the authorized workspace", ISSUE)

    def test_plan_source_and_duplicate_delivery_conflicts(self):
        self.set_proposal(mode="plan")
        self.add_plan("wrong", "approved", source=ISSUE)
        self.graph([self.node(mode="plan", planIds=["wrong"])])
        self.expect("INCOMPLETE", "another source")
        self.graph([self.node(mode="plan"), self.node(mode="plan", id=OTHER)])
        self.expect("UNKNOWN", "node UUID")
        self.expect("INCOMPLETE", "no authorized linked Plan", ID)

    def test_dependency_not_inferred_from_pr_or_other_state(self):
        predecessor = self.node(id=OTHER, source=ISSUE)
        self.graph([self.node(), predecessor])
        self.expect("INCOMPLETE", "Record agreed prerequisite", requires=[OTHER])
        edge = {"from": OTHER, "to": ID, "reason": "Test dependency"}
        self.graph([self.node(), predecessor], [edge])
        self.expect("WAIT", "Wait for actual prerequisite delivery")
        predecessor.update(status="done", targetBranch="main",
                           reviewResult={"status": "passed"}, userAcceptance={"status": "passed"},
                           delivery={"outcome": "pr"})
        self.graph([self.node(), predecessor], [edge])
        self.expect("WAIT", "Wait for actual prerequisite delivery")
        predecessor["delivery"] = {"outcome": "merged", "landedCommit": self.base}
        self.graph([self.node(), predecessor], [edge])
        self.expect("OK", "Prepare the authorized workspace")
        self.graph([self.node()])
        self.expect("OK", "Prepare the authorized workspace")

    def test_implementing_nonisolated_and_dirty_code(self):
        self.graph([self.node("implementing")])
        write(self.repo / "uncommitted.py", "x = 1\n")
        self.expect("OK", "Continue implementation")
        self.assertTrue((self.repo / "uncommitted.py").exists())

    def test_unmounted_ref_and_mounted_branch_identity(self):
        work = self.root / ".worktrees/app-delivery"
        self.git(self.repo, "worktree", "add", "-qb", "delivery", str(work))
        # The branch content differs: a valid current proposal, not the main copy.
        current = work / self.proposal_path.relative_to(self.repo)
        write(current, proposal().replace("Check the record.", "Check candidate record."))
        self.commit(work)
        wt = {"relativePath": str(work.relative_to(self.root)),
              "branch": "delivery", "baseCommit": self.base}
        self.graph([self.node("implementing", worktree=wt)])
        self.expect("OK", "Continue implementation", current)
        self.git(self.repo, "worktree", "remove", str(work))
        self.expect("INCOMPLETE", "Restore the recorded delivery worktree")
        self.git(self.repo, "worktree", "add", "-qb", "wrong-branch", str(work))
        self.expect("INCOMPLETE", "branch does not match HEAD")

    def test_validation_and_acceptance_transitions(self):
        n = self.node("validating")
        self.graph([n])
        self.expect("INCOMPLETE", "Record the actual review candidate")
        n["reviewCommit"] = self.base
        self.graph([n])
        self.expect("WAIT", "Confirm independent implementation review")
        n["reviewResult"] = {"status": "failed"}
        self.graph([n])
        self.expect("WAIT", "Resolve review findings")
        n["reviewResult"] = {"status": "passed"}
        self.graph([n])
        self.expect("INCOMPLETE", "source lacks a review verdict")
        write(self.proposal_path, proposal().replace("Verification**: PENDING", "Verification**: PASS — 2026-12-19")
              + "\n## Review and Verification\n\n- **Verdict**: PASS\n")
        self.commit(self.repo)
        self.expect("WAIT", "Request user acceptance")
        n["userAcceptance"] = {"status": "failed"}
        self.graph([n])
        self.expect("WAIT", "Resolve user acceptance")
        n["userAcceptance"] = {"status": "passed"}
        self.graph([n])
        self.expect("OK", "actual integration")
        write(self.repo / "followup.txt", "Change\n")
        self.commit(self.repo)
        self.expect("OK", "Candidate changed")
        n.update(status="done", delivery={"outcome": "merged", "landedCommit": self.base})
        self.graph([n])
        self.expect("OK", "preserve done snapshot")

    def test_partial_review_is_not_whole_proposal_verification(self):
        n = self.node("validating", reviewCommit=self.base)
        write(self.proposal_path, proposal() + "\n## Review and Verification\n\n- **Verdict**: PASS\n- **Scope**: partial — First delivery\n")
        self.commit(self.repo)
        n["reviewResult"] = {"status": "passed"}
        self.graph([n])
        self.expect("WAIT", "Review scope is partial")
        self.expect("WAIT", "Request user acceptance")
        self.assertIn("Verification**: PENDING", self.proposal_path.read_text())

    def test_plan_tasks_before_validation(self):
        self.set_proposal(mode="plan")
        self.add_plan("current", "approved")
        self.graph([self.node("validating", mode="plan", planIds=["current"],
                              reviewCommit=self.base)])
        self.expect("INCOMPLETE", "Complete 1 linked Plan tasks")

    def test_product_proposal_has_no_delivery_node(self):
        write(self.product_path, proposal())
        self.commit(self.root)
        self.expect("OK", "no parent delivery node", self.product_path)

    def test_pagination_and_query_failures_are_unknown(self):
        self.set_proposal(mode="plan")
        self.add_plan("old", "done", completed=True)
        self.add_plan("new", "approved")
        self.partial_page = True
        self.expect("UNKNOWN", "incomplete pagination")
        self.partial_page = False
        self.cli_error = True
        self.expect("UNKNOWN", "CLI failure")

    @unittest.skipUnless(os.environ.get("WOPAL_FLOW_TEST_CLI"), "explicit real CLI compatibility check")
    def test_real_cli_queries_and_saved_graph(self):
        cli = Path(os.environ["WOPAL_FLOW_TEST_CLI"]).resolve()
        self.assertEqual(cli.name, "wopal")
        home = Path(os.environ["WOPAL_HOME"])
        settings = write(home / "config/settings.jsonc", json.dumps({
            "spaces": {"test": {"path": str(self.root), "type": "coding", "branch": "space/test"}},
            "ontologies": {}, "ellamaka": {"default_agent": "wopal", "plugin": [], "permission": {}},
        }))
        for name in ("agents", "skills", "rules", "commands"):
            (home / name).mkdir()
        with patch.dict(os.environ, {"WOPAL_SETTINGS_PATH": str(settings),
                                    "PATH": str(cli.parent) + os.pathsep + os.environ["PATH"]}):
            def actual(target, exit_code, phrase):
                result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(target)],
                                        cwd=self.root, capture_output=True, text=True, timeout=40)
                self.assertEqual(result.returncode, exit_code, result.stdout + result.stderr)
                self.assertIn(phrase, result.stdout)
                self.assertEqual(len(result.stdout.splitlines()[0].split(" | ")), 3)
            actual(self.proposal_path, 1, "Register the authorized delivery")
            result = subprocess.run(
                [str(cli), "space", "df", "create", "--input-json", "-", "--confirm", "--json"],
                input=json.dumps({"id": ID, "projectId": PROJECT, "title": "Fixture",
                                  "workflowMode": "direct", "source": {"kind": "proposal", "locator": SOURCE},
                                  "expectedRevision": None}), cwd=self.root, capture_output=True,
                text=True, timeout=40)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            actual(self.proposal_path, 1, "Commit the current Flow Graph")
            self.commit(self.root)
            actual(self.proposal_path, 0, "Prepare the authorized workspace")
            name = "2026-12-19-plan-fixture"
            p = write(self.proposal_path.with_name(name + ".md"), proposal(mode="plan"))
            self.commit(self.repo)
            plan_path = self.add_plan("real-plan", "approved", source=f"proposal:{PROJECT}:{name}")
            actual(p, 1, "Register the authorized delivery")
            actual(plan_path, 1, "Register the authorized delivery")
            done_path = self.add_plan("real-done", "done", source=f"proposal:{PROJECT}:{name}", completed=True)
            actual(done_path, 0, "Plan completed")
            self.add_plan("real-conflict", "approved", source=SOURCE)
            actual(self.proposal_path, 1, "Direct Proposal must not have an active Plan")
            actual(ID, 1, "Direct Proposal must not have an active Plan")
            self.graph_path.write_text("{invalid")
            actual(p, 2, "UNKNOWN")

    def test_public_exit_code_when_cli_is_missing_and_bad_arguments(self):
        missing = self.root.parent / "empty-path"
        missing.mkdir()
        env = {**os.environ, "PATH": str(missing)}
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.proposal_path)],
                                cwd=self.root, capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("UNKNOWN", result.stdout)
        self.assertIn("wopal unavailable", result.stdout)
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.proposal_path),
                                 "--requires", "not-a-uuid"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Invalid prerequisite node UUID", result.stdout)

    def test_graph_change_and_read_only_git_index(self):
        self.graph([self.node()])
        before = [(repo, self.git(repo, "status", "--porcelain"),
                   (repo / ".git/index").read_bytes()) for repo in (self.root, self.repo)]
        content = self.graph_path.read_bytes()
        self.expect("OK", "Prepare the authorized workspace")
        self.assertEqual(content, self.graph_path.read_bytes())
        for repo, status, index in before:
            self.assertEqual(status, self.git(repo, "status", "--porcelain"))
            self.assertEqual(index, (repo / ".git/index").read_bytes())
        self.change_graph = True
        self.expect("UNKNOWN", "Flow Graph changed")


if __name__ == "__main__":
    unittest.main()
