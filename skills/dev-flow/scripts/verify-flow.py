#!/usr/bin/env python3
"""Read-only check of one formal delivery, using existing CLI and document gates."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plan_document import PlanDocumentError, plan_project_candidates, validate_plan_file

spec = importlib.util.spec_from_file_location(
    "proposal_validator", HERE.parents[1] / "df-proposal/scripts/verify-proposals.py")
proposal_validator = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = proposal_validator
spec.loader.exec_module(proposal_validator)

ISSUE = re.compile(r"issue:([^/\s]+/[^/\s]+/[^/#\s]+)#([1-9][0-9]*)\Z")
PROJECT = re.compile(r"(?:\.wopal|projects/[a-zA-Z0-9._-]+)\Z")
NAME = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*\Z")
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z", re.I)
SHA = re.compile(r"[0-9a-f]{40}\Z", re.I)


class Unknown(Exception):
    """A required fact could not be reliably established."""


class Incomplete(Exception):
    """A concrete record conflict prevents further checking."""


class Arguments(argparse.ArgumentParser):
    def error(self, message):
        raise Unknown("Invalid arguments: " + message)


def space_root(cwd: Path) -> Path:
    for path in (cwd, *cwd.parents):
        if (path / ".wopal-space/STRUCTURE.md").is_file():
            return path.resolve()
    raise Unknown("Run inside a registered space")


class Check:
    def __init__(self, root: Path, args):
        self.root = root
        self.args = args
        self.label = args.target
        self.stage = "unknown"
        self.issues = []
        self.notes = []
        self.files = {}
        self.refs = {}
        self.graph_path = root / ".wopal-space/flow-graph.json"

    def run(self, argv, cwd=None, *, allowed=(0,)):
        try:
            result = subprocess.run(
                argv, cwd=cwd or self.root, capture_output=True, text=True,
                encoding="utf-8", timeout=30,
                env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"},
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Unknown(f"{argv[0]} unavailable or timed out ({type(exc).__name__})") from exc
        if result.returncode not in allowed:
            # Do not echo arbitrary CLI stderr, documents or credentials.
            codes = re.findall(r"\b(?:DF|PLAN|PROPOSAL|ISSUE|SPACE)_[A-Z_]+\b", result.stderr)
            detail = f": {codes[0]}" if codes else ""
            raise Unknown(f"{argv[0]} {argv[2] if argv[0] == 'wopal' else argv[3]} failed "
                          f"(exit {result.returncode}){detail}")
        return result

    def cli(self, *args):
        result = self.run(["wopal", "space", *args, "--json"])
        try:
            value = json.loads(result.stdout)
        except ValueError as exc:
            raise Unknown(f"Invalid JSON from wopal space {' '.join(args[:2])}") from exc
        if not isinstance(value, dict):
            raise Unknown("CLI result is not an object")
        if value.get("graphStatus") not in (None, "ok", "missing"):
            raise Unknown("CLI reports an unavailable or corrupted Flow Graph")
        return value

    def git(self, repo, *args, allowed=(0,)):
        return self.run(["git", "-C", str(repo), *args], allowed=allowed)

    def inside(self, path):
        path = Path(path).resolve()
        if not path.is_relative_to(self.root):
            raise Unknown("Path escapes the space")
        return path

    def read(self, path, *, missing=False):
        path = self.inside(path)
        try:
            value = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            if not missing:
                raise Unknown(f"Document missing: {path.relative_to(self.root)}")
            value = None
        if path in self.files and self.files[path] != value:
            kind = "Flow Graph" if path == self.graph_path else "Document"
            raise Unknown(f"{kind} changed during check; reread")
        self.files[path] = value
        return value

    def ref(self, repo, ref):
        value = self.git(repo, "rev-parse", "--verify", ref + "^{commit}").stdout.strip()
        if not SHA.fullmatch(value):
            raise Unknown("Invalid Git commit identity")
        key = (repo, ref)
        if key in self.refs and self.refs[key] != value:
            raise Unknown("Git reference changed during check; reread")
        self.refs[key] = value
        return value

    def committed(self, repo, sha, relative):
        name = relative.as_posix()
        found = self.git(repo, "ls-tree", "--name-only", sha, "--", name).stdout.splitlines()
        if name not in found:
            return None
        return self.git(repo, "show", f"{sha}:{name}").stdout

    def saved(self, repo, path):
        text = self.read(path, missing=True)
        return text == self.committed(repo, self.ref(repo, "HEAD"), path.relative_to(repo))

    def repository(self, project):
        if not PROJECT.fullmatch(project) or project.endswith(("/.", "/..")):
            raise Unknown("Invalid project identity")
        repo = self.inside(self.root / project)
        if Path(self.git(repo, "rev-parse", "--show-toplevel").stdout.strip()).resolve() != repo:
            raise Unknown("Registered project repository is unavailable")
        return repo

    def common_dir(self, repo):
        path = Path(self.git(repo, "rev-parse", "--git-common-dir").stdout.strip())
        return (repo / path).resolve()

    def workspace(self, node):
        repo = self.repository(node["projectId"])
        wt = node.get("worktree")
        if not wt:
            return repo, None, False
        relative = wt["relativePath"]
        path = self.inside(self.root / relative)
        if relative != node["projectId"] and (
            Path(relative).parent != Path(".worktrees") or path.parent != self.root / ".worktrees"
        ):
            raise Unknown("Invalid recorded worktree path")
        branch = wt["branch"]
        ref = "refs/heads/" + branch
        if path.exists():
            if Path(self.git(path, "rev-parse", "--show-toplevel").stdout.strip()).resolve() != path:
                raise Incomplete("Recorded worktree is not a repository root")
            if self.common_dir(path) != self.common_dir(repo):
                raise Incomplete("Recorded worktree belongs to another repository")
            actual = self.git(path, "symbolic-ref", "--short", "HEAD", allowed=(0, 1))
            if actual.returncode or actual.stdout.strip() != branch:
                raise Incomplete("Recorded worktree branch does not match HEAD")
            tip = self.ref(path, "HEAD")
            mounted = True
        else:
            if node["status"] == "done":
                # The completed branch may already have been cleaned up.
                return repo, None, False
            tip = self.ref(repo, ref)
            mounted = False
        base = wt["baseCommit"]
        if not SHA.fullmatch(base):
            raise Unknown("Invalid worktree baseline")
        if self.git(repo, "merge-base", "--is-ancestor", base, tip, allowed=(0, 1)).returncode:
            raise Incomplete("Recorded baseline is not in the delivery history")
        return path if mounted else repo, tip, mounted

    def graph(self):
        original = self.read(self.graph_path, missing=True)
        answer = self.cli("df", "status")
        graph = answer["graph"]
        if graph["revision"] != answer["revision"]:
            raise Unknown("Graph revision mismatch")
        if original is None:
            if graph["revision"] is not None or graph["nodes"] or graph["edges"]:
                raise Unknown("Graph changed during check; reread")
        elif json.loads(original) != graph:
            raise Unknown("Graph changed during check; reread")
        self.nodes = {n["id"]: n for n in graph["nodes"]}
        self.edges = graph["edges"]

    def proposal_path(self, repo, name, tip=None, *, missing=False):
        if tip:
            names = self.git(repo, "ls-tree", "-r", "--name-only", tip, "--",
                             "docs/proposals").stdout.splitlines()
            paths = [repo / p for p in names if Path(p).name == name + ".md"]
        else:
            paths = list((repo / "docs/proposals").glob(f"*/*/{name}.md"))
        if not paths and missing:
            return None
        if len(paths) != 1:
            raise Unknown("Proposal missing or ambiguous in its owning snapshot")
        return self.inside(paths[0])

    def proposal(self, project, name, node, target_path):
        repo = self.repository(project)
        summary = self.cli("proposal", "view", name, "--project", project)
        if summary["projectId"] != project or summary["proposalName"] != name:
            raise Unknown("Proposal identity mismatch")
        registered_path = self.inside(self.root / summary["path"])
        if not registered_path.is_relative_to(repo / "docs/proposals"):
            raise Unknown("Proposal path does not belong to its project")
        if target_path and target_path.is_relative_to(repo) and target_path != registered_path:
            raise Unknown("Proposal target is not its canonical registered document")
        if target_path and not target_path.is_relative_to(repo):
            if not node or not node.get("worktree") or not target_path.is_relative_to(
                    self.inside(self.root / node["worktree"]["relativePath"])):
                raise Unknown("Proposal is not in the registered delivery worktree")
        if node and node["status"] == "done":
            # Closeout belongs to the landed/registered document; the retained
            # delivery branch may still contain the approved pre-closeout copy.
            self.workspace(node)
            self.read(registered_path)
            facts = proposal_validator.validate_proposal_file(registered_path)
            if not self.saved(repo, registered_path):
                self.issues.append("Save the current registered Proposal after delivery")
            return facts
        if node and node.get("worktree"):
            work, tip, mounted = self.workspace(node)
            if mounted:
                path = self.proposal_path(work, name)
                document = self.read(path)
                if target_path and target_path.is_relative_to(work) and target_path != path:
                    raise Unknown("Proposal target differs from the delivery document")
                facts = proposal_validator.validate_proposal_file(path)
                if node["status"] in ("validating", "done") and not self.saved(work, path):
                    self.issues.append("Save the current delivery Proposal in Git")
            elif tip:
                path = self.proposal_path(repo, name, tip)
                document = self.committed(repo, tip, path.relative_to(repo))
                if document is None:
                    raise Unknown("Proposal is missing from the recorded Git snapshot")
                facts = proposal_validator.validate_proposal_file(path, document=document)
                self.issues.append("Restore the recorded delivery worktree before continuing")
            else:
                path = registered_path
                document = self.read(path)
                facts = proposal_validator.validate_proposal_file(path)
        else:
            path = registered_path
            document = self.read(path)
            facts = proposal_validator.validate_proposal_file(path)
        if facts["status"] == "approved":
            if facts["review"] is None or facts["verification"] is None:
                raise Unknown("Approved Proposal review metadata is unavailable; verify the record")
            # Approval must exist on the owning integration branch. The
            # candidate may have later authorized adjustments of its own.
            target = (node or {}).get("targetBranch")
            ref = "refs/heads/" + target if target else "HEAD"
            base = self.ref(repo, ref)
            committed = self.committed(repo, base, registered_path.relative_to(repo))
            if committed is None:
                self.issues.append("Commit the current Proposal record on its integration branch")
            else:
                original = proposal_validator.validate_proposal_file(registered_path, document=committed)
                if original["status"] == "implemented" and node and node["status"] == "validating":
                    if ((node.get("reviewResult") or {}).get("status") != "passed"
                            or (node.get("userAcceptance") or {}).get("status") != "passed"):
                        self.issues.append("Reconcile Proposal closeout with review and acceptance records")
                    else:
                        self.notes.append("Registered Proposal is implemented; check full scope and closeout evidence")
                elif original["status"] != "approved" or original["delivery"] != facts["delivery"]:
                    self.issues.append("Save the approved Proposal and delivery mode on its integration branch")
            if node and node.get("worktree"):
                worktree_base = node["worktree"]["baseCommit"]
                if self.git(repo, "merge-base", "--is-ancestor", worktree_base, base,
                            allowed=(0, 1)).returncode:
                    self.issues.append("Recorded delivery baseline is not in the integration branch history")
                # Lifecycle migration changes the path, not the Proposal identity.
                approval_path = self.proposal_path(repo, name, worktree_base, missing=True)
                approval = (self.committed(repo, worktree_base, approval_path.relative_to(repo))
                            if approval_path else None)
                if approval is None:
                    self.issues.append("Recorded delivery baseline lacks the approved Proposal")
                else:
                    approval_facts = proposal_validator.validate_proposal_file(approval_path, document=approval)
                    if approval_facts["status"] != "approved" or approval_facts["delivery"] != facts["delivery"]:
                        self.issues.append("Recorded delivery baseline lacks the approved delivery mode")
            if self.read(registered_path) != summary["document"]:
                raise Unknown("Registered Proposal changed during check; reread")
            if not self.saved(repo, registered_path):
                self.issues.append("Save the current registered Proposal in its owning repository")
        if facts["status"] == "implemented" and not self.saved(repo, registered_path):
            self.issues.append("Save the implemented Proposal in its owning repository")
        return facts

    def plan_owner(self, path):
        candidates = plan_project_candidates(path)
        if len(candidates) == 1:
            return candidates[0]
        # A directory named done can be a project or its parent's archive.
        # Resolve the lexical ambiguity against the actual project registry,
        # never against the document's own Project ID assertion.
        registry = self.cli("projects", "list")
        items = registry["items"]
        if not isinstance(items, list) or registry["total"] != len(items):
            raise Unknown("Project registry query returned incomplete results")
        registered = {item["id"] for item in items}
        owners = registered.intersection(candidates)
        if len(owners) != 1:
            raise Unknown("Plan path has no unique registered project owner")
        return owners.pop()

    def plans(self, project, source):
        results = {}
        offset = 0
        total = None
        while True:
            page = self.cli("plan", "list", "--project", project, "--source", source,
                            "--offset", str(offset), "--limit", "100")
            if page["failures"] or page["offset"] != offset:
                raise Unknown("Plan query failed or returned incomplete results")
            if total is not None and total != page["total"]:
                raise Unknown("Plan pagination changed; reread")
            total = page["total"]
            for item in page["items"]:
                name = item["planName"]
                if name in results or item["projectId"] != project or item["source"] != source:
                    raise Unknown("Plan query identity is ambiguous or inconsistent")
                path = self.inside(self.root / item["path"])
                self.read(path)
                parsed = validate_plan_file(path, project, flow_fields=True)
                if parsed["source"] != source or parsed["taskSummary"] != item["taskSummary"]:
                    raise Unknown("Plan changed during query; reread")
                if any(parsed["flow"][field] is None for field in ("status", "review", "verification")):
                    raise Unknown("Plan lifecycle or review metadata is unavailable; verify the record")
                results[name] = (path, parsed)
            offset += len(page["items"])
            if not page["hasMore"]:
                if offset != total:
                    raise Unknown("Plan query returned incomplete pagination")
                return results
            if not page["items"] or offset >= total:
                raise Unknown("Plan query returned inconsistent pagination")

    def stable(self):
        for path, old in list(self.files.items()):
            self.read(path, missing=old is None)
        for repo, ref in list(self.refs):
            self.ref(repo, ref)

    def finish(self, status, message):
        self.stable()
        if self.issues:
            return "INCOMPLETE", list(dict.fromkeys(self.issues + self.notes + [message]))
        return status, list(dict.fromkeys(self.notes + [message]))

    def decide(self):
        self.graph()
        args = self.args
        target = args.target
        node = None
        path = None
        plan_name = None
        if UUID.fullmatch(target):
            node = self.nodes.get(target)
            if not node:
                raise Unknown("Node not found; check its source or saved Git evidence")
            project, source = node["projectId"], node["source"]["locator"]
        elif ISSUE.fullmatch(target):
            source, project = target, args.project
        else:
            path = self.inside(Path(target) if Path(target).is_absolute() else self.root / target)
            if not path.is_file() or path.suffix != ".md":
                raise Unknown("Target is not a Proposal/Plan document or canonical Issue/node identity")
            relative = path.relative_to(self.root)
            parts = relative.parts
            if parts[:2] == (".wopal-space", "plans"):
                self.read(path)
                parsed = validate_plan_file(path, self.plan_owner(path), flow_fields=True)
                project, source = parsed["projectId"], parsed["source"]
                plan_name = path.stem
            elif parts[:2] == ("docs", "products") and len(parts) == 7 and parts[3] == "proposals":
                product = parts[2]
                summary = self.cli("proposal", "view", path.stem, "--product", product)
                if self.inside(self.root / summary["path"]) != path:
                    raise Unknown("Product Proposal identity mismatch")
                if self.read(path) != summary["document"]:
                    raise Unknown("Product Proposal changed during query; reread")
                facts = proposal_validator.validate_proposal_file(path)
                self.stage = facts["status"]
                if args.project or args.authorized_direct or args.requires:
                    raise Unknown("Invalid options for product Proposal")
                if self.stage == "approved":
                    if not self.saved(self.root, path):
                        self.issues.append("Commit the approved product Proposal")
                    return self.finish("OK", "Organize and check authorized child Proposals; no parent delivery node")
                return self.draft(facts)
            elif len(parts) >= 6 and parts[0] in ("projects", ".worktrees", ".wopal"):
                if parts[0] == ".worktrees":
                    owners = [n for n in self.nodes.values() if n.get("worktree") and
                              n["worktree"]["relativePath"] == "/".join(parts[:2])]
                    if len(owners) != 1:
                        raise Unknown("Isolated Proposal worktree ownership is not uniquely registered")
                    node = owners[0]
                    project = node["projectId"]
                else:
                    project = ".wopal" if parts[0] == ".wopal" else "/".join(parts[:2])
                if not NAME.fullmatch(path.stem):
                    raise Unknown("Invalid Proposal filename")
                source = f"proposal:{project}:{path.stem}"
                if node and node["source"]["locator"] != source:
                    raise Unknown("Proposal does not match the registered worktree source")
            else:
                raise Unknown("Document is outside a supported Proposal/Plan directory")

        issue = ISSUE.fullmatch(source)
        if args.project and not (issue and ISSUE.fullmatch(target)):
            raise Unknown("--project is only for an Issue locator")
        if args.authorized_direct and not (issue and ISSUE.fullmatch(target)):
            raise Unknown("--authorized-direct is only for an Issue locator")
        if issue:
            repo, number = issue.groups()
            detail = self.cli("issue", "view", number, "--repository", repo)
            ids = detail["projectIds"]
            identity = detail["repository"]
            if (detail["number"] != int(number) or not isinstance(ids, list)
                    or "/".join(identity[key] for key in ("host", "owner", "repo")) != repo):
                raise Unknown("Issue identity mismatch")
            if project is None:
                if len(ids) != 1:
                    raise Unknown("Issue project is ambiguous; specify --project")
                project = ids[0]
            if project not in ids or project == ".wopal":
                raise Unknown("Issue is not associated with the selected ordinary project")
        elif not source.startswith(f"proposal:{project}:"):
            raise Unknown("Unsupported formal delivery source")
        self.repository(project)
        for required in args.requires:
            if required not in self.nodes:
                raise Unknown("Specified prerequisite is absent; verify its delivery evidence")
        self.label = source if not plan_name else f"{project}:{plan_name}"
        matches = [n for n in self.nodes.values()
                   if n["projectId"] == project and n["source"]["locator"] == source]
        if plan_name:
            matches = [n for n in matches if plan_name in n["planIds"]]
        explicit_node = node is not None
        ambiguous_history = False
        if node is None:
            active = [n for n in matches if n["status"] != "done"]
            choices = active or matches
            if len(choices) > 1:
                if active or plan_name:
                    raise Unknown("Multiple deliveries match; specify the node UUID")
                ambiguous_history = True
            else:
                node = choices[0] if choices else None
        elif node not in matches:
            raise Unknown("Node does not match the selected source")
        # Resolve the actual delivery before checking its authorization or
        # selecting the Proposal snapshot. Direct sources also need this query
        # to detect conflicting active Plans.
        plans = self.plans(project, source)
        if plan_name and (plan_name not in plans or plans[plan_name][0] != path):
            raise Unknown("Plan target does not match its canonical identity")
        active_plans = {k: v for k, v in plans.items() if v[1]["flow"]["status"] != "done"}
        relevant = ({plan_name: plans[plan_name]} if plan_name else active_plans)
        if not explicit_node and not plan_name:
            if active_plans and node and node["status"] == "done":
                # A current unlinked Plan takes priority over retained history.
                node = None
            elif ambiguous_history and not active_plans:
                raise Unknown("Multiple deliveries match; specify the node UUID")
        if args.deferred and node:
            self.issues.append("A delivery is already registered; reconcile the deferred arrangement")
        if args.authorized_direct and node and node["workflowMode"] != "direct":
            self.issues.append("Direct authorization conflicts with the registered Plan delivery")

        if node:
            self.stage = node["status"]
        facts = None
        if not issue:
            name = source.split(":", 2)[2]
            if not NAME.fullmatch(name):
                raise Unknown("Invalid Proposal identity")
            facts = self.proposal(project, name, node, path if plan_name is None else None)
        if facts and facts["status"] not in ("approved", "implemented"):
            if node:
                self.issues.append("Registered delivery source is not approved")
            return self.draft(facts)
        if facts and facts["status"] == "implemented" and not node:
            self.stage = "implemented"
            if not self.saved(self.root, self.graph_path):
                self.issues.append("Save the Flow Graph after completed node removal")
            return self.finish("OK", "Already delivered; no active delivery required")
        if facts and facts["delivery"] == "direct" and relevant:
            self.issues.append("A Direct Proposal must not have an active Plan arrangement")
        if node is None:
            if args.requires and args.deferred:
                raise Unknown("Deferred delivery has no dependency edges to inspect")
            if plan_name and plans[plan_name][1]["flow"]["status"] == "done":
                self.stage = "done"
                if not self.saved(self.root, path) or not self.saved(self.root, self.graph_path):
                    self.issues.append("Save completed Plan and Flow Graph after node removal")
                return self.finish("OK", "Plan completed; check any remaining authorized scope")
            if relevant:
                if args.authorized_direct:
                    self.issues.append("Direct authorization conflicts with an active Plan")
                approved = [p for p in relevant.values() if p[1]["flow"]["status"] == "approved"]
                if not approved:
                    return self.draft(next(iter(relevant.values()))[1]["flow"])
                for plan_path, _ in approved:
                    if not self.saved(self.root, plan_path):
                        self.issues.append("Commit the approved Plan in the space repository")
            elif facts and facts["delivery"] == "plan" or (issue and plans):
                self.stage = "approved" if facts else "issue"
                message = ("Check remaining authorized scope or closeout; historical Plans exist"
                           if plans else "Prepare the Plan and obtain approval")
                return self.finish("WAIT", message)
            elif issue and not args.authorized_direct:
                self.stage = "issue"
                if detail.get("state") == "closed":
                    self.notes.append("Closed Issue does not establish delivery; check actual closeout evidence and saved Graph")
                    if not self.saved(self.root, self.graph_path):
                        self.notes.append("Graph differs from space HEAD; reconcile the relevant record before reporting closeout")
                return self.finish("WAIT", "Confirm current implementation authorization and delivery mode")
            self.stage = "approved"
            if not self.saved(self.root, self.graph_path):
                self.issues.append("Save the current Flow Graph in the space repository")
            if args.deferred:
                return self.finish("WAIT", "Delivery explicitly deferred; no node required now")
            self.issues.append("Register the authorized delivery/Plan and agreed dependencies")
            return self.finish("INCOMPLETE", "Commit the Graph and run this check again")

        self.stage = node["status"]
        if facts and facts["status"] == "approved" and facts["delivery"] != node["workflowMode"]:
            self.issues.append("Proposal delivery mode differs from the registered node")
        if node["workflowMode"] == "direct" and (node["planIds"] or plan_name):
            self.issues.append("Direct delivery must not link Plans")
        linked = {}
        for name in node["planIds"]:
            if name not in plans:
                self.issues.append(f"Linked Plan missing or belongs to another source: {name}")
                continue
            linked[name] = plans[name]
            p, parsed = plans[name]
            if parsed["flow"]["status"] != ("done" if self.stage == "done" else "approved"):
                self.issues.append(f"Check approval/closeout of linked Plan: {name}")
            if not self.saved(self.root, p):
                self.issues.append(f"Save the current Plan: {name}")
        if node["workflowMode"] == "plan" and not linked:
            self.issues.append("Plan delivery has no authorized linked Plan")
        occupied = {p for n in self.nodes.values() if n["id"] != node["id"]
                    and n["projectId"] == project and n["status"] != "done" for p in n["planIds"]}
        if occupied.intersection(node["planIds"]):
            self.issues.append("Plan is occupied by another active delivery")
        if node["workflowMode"] == "direct" and any(
                name not in occupied for name in active_plans):
            self.issues.append("Check the active Plan arrangement against the Direct delivery")
        if node["workflowMode"] == "plan":
            for name, (_, parsed) in relevant.items():
                if parsed["flow"]["status"] == "approved" and name not in linked and name not in occupied:
                    self.issues.append(f"Register or associate approved Plan: {name}")
        if not self.saved(self.root, self.graph_path):
            self.issues.append("Commit the current Flow Graph in the space repository")
        predecessors = {e["from"] for e in self.edges if e["to"] == node["id"]}
        for required in args.requires:
            if required not in self.nodes:
                raise Unknown("Specified prerequisite is absent; verify its delivery evidence")
            if required not in predecessors:
                self.issues.append(f"Record agreed prerequisite edge: {required}")
        waiting = [p for p in predecessors if not self.delivered(self.nodes[p])]
        if waiting:
            return self.finish("WAIT", "Wait for actual prerequisite delivery: " + ", ".join(sorted(waiting)))

        if self.stage == "pending":
            if issue and node.get("worktree"):
                _, _, mounted = self.workspace(node)
                if not mounted:
                    self.issues.append("Restore the recorded delivery worktree before continuing")
            return self.finish("OK", "Prepare the authorized workspace and record implementing")
        if self.stage != "done":
            work, tip, mounted = self.workspace(node)
            if not mounted:
                self.issues.append("Restore the recorded delivery worktree before continuing")
            if not node.get("targetBranch"):
                self.issues.append("Record the target integration branch")
            else:
                self.ref(self.repository(project), "refs/heads/" + node["targetBranch"])
        else:
            work, tip, mounted = self.repository(project), None, False
        remaining = sum(p[1]["taskSummary"]["total"] - p[1]["taskSummary"]["completed"]
                        for p in linked.values())
        if self.stage == "implementing":
            message = "Continue implementation, agreed checks and milestone commits"
            if remaining:
                message += f"; {remaining} Plan tasks remain"
            return self.finish("OK", message)
        if self.stage == "validating":
            if remaining:
                self.issues.append(f"Complete {remaining} linked Plan tasks before validation")
            candidate = node.get("reviewCommit")
            if not candidate:
                self.issues.append("Record the actual review candidate commit")
            elif not SHA.fullmatch(candidate) or not tip:
                raise Unknown("Review candidate identity is unavailable")
            elif self.git(work, "merge-base", "--is-ancestor", candidate, tip,
                          allowed=(0, 1)).returncode:
                self.issues.append("Review candidate is not in the delivery history")
            elif candidate != tip:
                self.notes.append("Candidate changed; check review and verification evidence applicability")
            review = node.get("reviewResult") or {}
            acceptance = node.get("userAcceptance") or {}
            verdicts = self.review_evidence(node, facts, linked)
            if not review:
                if verdicts.intersection({"BLOCK", "REVISE"}):
                    return self.finish("WAIT", "Resolve review findings and record the actual disposition")
                if "PASS" in verdicts:
                    return self.finish("WAIT", "Check the recorded review and required verification; save the Graph outcome")
                return self.finish("WAIT", "Confirm independent implementation review arrangement")
            if review["status"] != "passed":
                return self.finish("WAIT", "Resolve review findings and verify the corrections")
            if acceptance.get("status") == "failed":
                return self.finish("WAIT", "Resolve user acceptance findings under the agreed arrangement")
            if not acceptance:
                return self.finish("WAIT", "Request user acceptance (honor any authorized integration-first exception)")
            return self.finish("OK", "Check actual integration, landed verification and closeout authorization")
        if self.stage == "done":
            self.review_evidence(node, facts, linked)
            if not self.delivered(node):
                return self.finish("WAIT", "Verify actual delivery; review, acceptance and integration evidence are required")
            if remaining:
                self.issues.append(f"Completed delivery has {remaining} unfinished Plan tasks")
            return self.finish("OK", "Check full versus partial scope and document closeout; preserve done snapshot, "
                               "then clean up and remove the node only as authorized")
        raise Unknown("Unsupported delivery stage")

    def review_evidence(self, node, facts, linked):
        """A reviewer verdict is not the coordinator's final disposition."""
        review = node.get("reviewResult") or {}
        if node["source"]["kind"] == "issue" and node["workflowMode"] == "direct":
            if review and not str(review.get("note") or "").strip():
                self.issues.append("Record retrievable Issue Direct review evidence in the Graph")
            return set()
        records = ([facts] if facts else []) + [p[1]["flow"] for p in linked.values()]
        verdicts = {r["verification_verdict"] for r in records if r.get("verification_verdict")}
        if review.get("status") == "passed":
            if not verdicts:
                self.issues.append("Graph records a passed review but the source lacks a review verdict; check the evidence")
            elif verdicts.intersection({"BLOCK", "REVISE"}):
                self.notes.append("Check disposition evidence for the retained reviewer verdict; preserve the original verdict")
        if any(r.get("verification_partial") for r in records):
            self.notes.append("Review scope is partial; do not treat it as whole-Proposal verification")
        return verdicts

    def delivered(self, node):
        if node["status"] != "done":
            return False
        if ((node.get("reviewResult") or {}).get("status") != "passed"
                or (node.get("userAcceptance") or {}).get("status") != "passed"):
            self.issues.append(f"Completed node lacks review or acceptance evidence: {node['id']}")
            return False
        delivery = node.get("delivery") or {}
        outcome = delivery.get("outcome")
        if outcome == "pr":
            return False
        if outcome == "no-change":
            return True
        landed = delivery.get("landedCommit")
        if outcome != "merged" or not landed or not SHA.fullmatch(landed):
            self.issues.append(f"Completed node lacks actual delivery evidence: {node['id']}")
            return False
        repo = self.repository(node["projectId"])
        target_tip = self.ref(repo, "refs/heads/" + node["targetBranch"])
        if self.git(repo, "merge-base", "--is-ancestor", landed, target_tip,
                    allowed=(0, 1)).returncode:
            self.issues.append(f"Landed commit is not in the integration branch: {node['id']}")
            return False
        return True

    def draft(self, facts):
        self.stage = facts["status"]
        if self.stage in ("implemented", "rejected", "done"):
            return self.finish("OK", "No new delivery required for this closed record")
        if self.stage != "proposed":
            raise Unknown("Unexpected document lifecycle")
        review = facts.get("review")
        if not review:
            raise Unknown("Document review state is not recorded")
        if review == "PENDING":
            message = "Finalize the document and confirm pre-work review arrangement"
        elif review.startswith(("BLOCK", "REVISE")):
            message = "Resolve pre-work review findings"
        else:
            message = "Wait for explicit user approval"
        return self.finish("WAIT", message)


def main(argv=None):
    parser = Arguments(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--project")
    parser.add_argument("--authorized-direct", action="store_true")
    parser.add_argument("--deferred", action="store_true")
    parser.add_argument("--requires", action="append", default=[])
    check = None
    try:
        args = parser.parse_args(argv)
        if any(not UUID.fullmatch(value) for value in args.requires):
            raise Unknown("Invalid prerequisite node UUID")
        check = Check(space_root(Path.cwd()), args)
        result, messages = check.decide()
    except Incomplete as exc:
        result = "INCOMPLETE"
        messages = (check.issues if check else []) + [str(exc)]
    except (Unknown, PlanDocumentError, ValueError, OSError, KeyError, TypeError, AttributeError, IndexError) as exc:
        result = "UNKNOWN"
        # Validator messages may include multiline contents; keep only a short reason.
        messages = [str(exc).splitlines()[0][:300] if str(exc) else type(exc).__name__]
        if check:
            messages = list(dict.fromkeys(check.issues + messages))
    label = check.label if check else "target"
    stage = check.stage if check else "unknown"
    print(f"{str(label).replace(chr(10), chr(32))[:300]} | {stage} | {result}")
    for message in messages:
        print(f"- {message}")
    return {"OK": 0, "WAIT": 0, "INCOMPLETE": 1, "UNKNOWN": 2}[result]


if __name__ == "__main__":
    raise SystemExit(main())
