# AHA AI 4.9.3 — private source review staging

Current inventory: source-inventory-4.9.3.json. Actual Git trees and
library status metadata inspected at pinned revisions. 875 language
candidates and 441 idiom candidates (all idioms still drafts).
Seven adapters supported by the staging tool; initial plan deliberately
covers only two libraries and one academy Markdown file. History-Go
counts are files, not validated records; select valid non-archive
files and review duplicate facts before extending the plan.

From private local checkouts containing the exact commits (no need to
change current branch or working tree), run:

    python knowledge/private_review_stage.py knowledge/private-review-plan-4.9.3.json --checkout EchoNetAHA/AHA-EchoNet /private/aha --checkout Paradispartiet/Skrivekunstakademiet /private/academy --out /private/aha-review

Git verifies the exact commit, path, blob ID and raw bytes. The batch
writes metadata-only pending queues outside Git worktrees, not raw
source copies or training data. Limits 128 files, 8 MB per file and
32 MB total. Validation precedes creation. It does not prove reviewer
authority or rights. Review individually and use source_review.py
approved import and reviewed_pilot.py preflight only after authorization.
Source bytes for approved import must match the staged digest exactly.
No private or proprietary corpus imported into the public AHA-AI repo.

4.9.2 integrated chat run 48243650544 passed six browser combinations.
Seven of eight runs succeeded; static run 48243650532 cancelled.
4.9.1 run 48243315897: both seeds always answered unknown, 96/192
overall, 0/96 answerable, 0/48 contrast pairs, 48/48 missing-person,
48/48 missing-attribute, 192/192 no-source abstention. Targets failed.
Do not promote or tune on that examined test set. Next model experiment
should explicitly distinguish answerability from answer extraction and
use fresh test groups. Production beta remains blocked. No real training
until review and independent evaluation. Three new staging tests pending.
