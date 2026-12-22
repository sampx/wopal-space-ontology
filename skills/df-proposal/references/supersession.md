# Maintaining and superseding implemented Proposals

Use this guide when an implemented Proposal needs factual maintenance or its decision is partly or wholly superseded.

## 1. Separate "changing facts" from "changing the decision"

| | Changing facts | Changing the decision |
|---|---|---|
| Typical move | A file moved, a package was renamed, a config key changed, a default moved elsewhere in code but kept its value | A default changed, a boundary narrowed or widened, failure semantics changed, a different path was chosen |
| Test | "Would a reader who trusts the old document misread the current code?" | "If the original author re-decided today, would they choose the same thing?" |
| Action | Update `implemented/<class>/` in place | Create a `proposed/` proposal |

Both answers being "yes" is rare; as soon as the second is "no", a new proposal is mandatory and in-place rewriting is not an option.

**"Optimization", "enhancement", and "just tidying" are not classification criteria.** They describe how the author feels about the change, not whether the decision moved. If a core default, boundary, or external contract changes, it is a design adjustment.

## 2. Three cases

### 2.1 Fact-only drift — sync in place

Code moved a path, renamed a package, or relocated a structure, and **the decision itself is untouched**.

Action:

1. Update the facts in `implemented/<class>/` in the same delivery (paths, symbol names, config keys, module ownership).
2. Leave `Status` alone; add no change log, no `## History`, no "this update changed…".
3. Repair any inbound link that broke.

Why in place: `implemented/` owns "what this decision looks like now". It follows the code, or the reader gets a stale map.

Why no change log: present-state documents describe the present, not the editing process. The process is in Git.

### 2.2 Design adjustment / optimization / partial overturn — create a proposal

Whenever the decision, a core default, or a boundary changes, or the user must re-decide, create a new proposal.

Action:

1. Create `proposed/<class>/yyyy-mm-dd-<slug>.md`; the coordinator confirms with the user whether to review and who reviews, then after review passes or the user explicitly skips it, the user approves it.
2. Explain why the change is needed in `## Problem`. In `## Design Basis`, link each earlier Proposal relatively and identify the specific clauses to replace or retire and those that still apply. Describe the intended change, not an accomplished one.
3. **Do not modify the old `implemented/` proposal before the new scope is fully delivered.** The old proposal still represents an in-force historical decision; editing it early makes readers believe the change already shipped.
4. When the new proposal is fully delivered and moves into `implemented/<class>/`, **cross-link both ways in the same delivery**:
   - The new one states which decisions of the old one it partly supersedes and which remain valid;
   - The old one marks the superseded clauses and links to the new one, without rewriting the original decision into its opposite.
5. Leave the non-superseded parts of the old proposal intact — they are still in force.

**Two things are forbidden:**

- Moving an `implemented/` proposal back to `proposed/` for re-approval. The transaction record disappears, and no reader can tell which decision actually closed.
- Rewriting an `implemented/` proposal in place into a different decision. Same filename, same status, different claim — the most invisible form of record rot, because nothing appears to have changed.

### 2.3 Full replacement / capability removal — complete supersession

A record retires only when every current clause has been replaced or retired. If any clause still applies or its retirement cannot be verified, keep the record in `implemented/`.

Create a Proposal as in 2.2. **During document closeout, after full delivery, verification, and user acceptance of the replacement and before recording Flow `done`**, check each earlier Proposal named in `## Design Basis` against what landed, including which clauses were replaced and where the current rules now live. Keep and cross-link partial supersessions as in 2.2. When all current clauses in an earlier Proposal have been replaced or retired, identify the record and explain why it no longer governs, then recommend archiving it to the user. Proceed according to authorization:

**A. Absorb, then delete**

Precondition: the new proposal already preserves everything still unique in the old one:

- The original problem statement and motivation;
- The alternatives and why each failed;
- Known costs and remaining gaps;
- The verification method and any observation conditions it needs.

After obtaining separate authorization to delete, repair every inbound link and delete the old file.

**B. Move to `archived/<class>/` and freeze**

Precondition: the earlier Proposal has historical value but no longer governs any current design contract, and the user explicitly authorizes archiving that specific record. Closeout, consolidation, approval of the replacement, and an archive instruction in the Proposal text do not authorize archiving.

Then add `Archived: YYYY-MM-DD` per the archive flow, freeze the body, and repair or delete inbound links from active documents.

Without authorization to archive or delete, leave the record in `implemented/`, mark it superseded or retired, link to current authority, and report the archive recommendation as not executed. Once those document updates are complete, waiting for an archive decision alone does not block Flow `done`. Repair current references so readers do not mistake the old decision for current authority.

### Consolidation into an active record after acceptance

The default is a separate new `implemented/` record with accurate supersession and survival links. After full implementation, independent implementation review and user acceptance, the controller may propose absorbing it into an active record; the user must explicitly confirm the target and retained content. Apply the final closeout check in `lifecycle.md` to preserve decisions, rationale, residual risks and costs, version evidence, and inbound links. Confirm archiving or deletion separately under the rules above; do not infer either from consolidation approval.

## 3. After archiving

`archived/` is **permanently read-only**:

| Forbidden | Note |
|---|---|
| Unfreezing to edit | Including "just updating a path" — fact drift does not apply to archive records |
| Changing status | `Status: implemented` is terminal; archiving introduces no new state |
| Adding metadata beyond the archive date | Only the `Archived: YYYY-MM-DD` line |
| Translating / reordering / renaming | Frozen means byte-stable |
| Checking its outbound links | A broken link is a normal property of a historical snapshot |

Later evolution only creates active proposals. When history matters, the new proposal can link relatively into the archive.

## 4. Decision flow

```text
Found an implemented/ proposal covering the same topic
        │
        ├─ Decision, defaults, boundary unchanged?
        │      └─ yes → sync facts in place, stop
        │
        ├─ Only part of the decision changes, the rest stays valid?
        │      └─ yes → create proposed/ proposal ──full delivery──▶ cross-link both ways
        │
        └─ The whole decision fails, a new one replaces it?
               └─ yes → create proposed/ proposal ──delivered and accepted──▶ recommend archive; execute only if authorized
```

## 5. Common misjudgements

| Claim | Why it is wrong | Correct action |
|---|---|---|
| "It is only a small optimization, I will edit the implemented file directly" | An optimization that moves a default or boundary is a design adjustment | Create a proposal |
| "The new proposal is not finished, but I will make the old one consistent first" | The old proposal still represents the in-force decision; undelivered work must not rewrite history early | Cross-link both ways when the new scope is fully delivered |
| "I will move the old proposal back to proposed and re-approve it" | The historical decision leaves the closed record | Create a new proposal; keep or archive the old one |
| "It is archived, but I will fix the stale path while I am here" | Frozen records accept no content change | Leave it; the new proposal carries the current state |
| "The old proposal is useless, just delete it" | Deletion requires separate authorization and preservation of unique rationale | Preserve unique content, repair links, then delete only if authorized |
| "Both proposals are in implemented, readers can work it out" | Readers have no basis for choosing | Mark superseded and surviving clauses and link to current authority |
