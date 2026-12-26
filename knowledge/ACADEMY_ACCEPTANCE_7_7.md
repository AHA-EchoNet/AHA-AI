# Academy 7.7 — acceptance and first authentic training

Two separate acceptance tracks remain. A working synthetic chat does not
prove model learning; completed training does not authorize remote access.

## Private synthetic beta

Use the procedures in experiments/micro-1.0/PRIVATE_BETA_7_3.md and
PRIVATE_BETA_BROWSER_7_6.md. Both browser engines must pass the current
native and form login scenarios; previous Basic-only test runs do not
verify the new form. Require a real dedicated private host, trusted HTTPS,
independently checked restricted network, operator-side preflight and
physical iPad acceptance. The form page uses same-origin Referrer-Policy
to preserve its real Origin on POST; other responses keep no-referrer.
Do not accept a null or foreign Origin. No deployment is implied by CI.

## First authentic writing pilot

1. Obtain the exact pinned archives; see PILOT_AUTHENTIC_RUN_6_1.md.
2. Create the private review queue and index (PILOT_REVIEW_ROOM.md), and
   the rights register (pilot_rights_registry.py prepare). Complete human
   evidence review and individual decisions. No automatic approval.
3. Freeze the private training/validation package (PILOT_CORPUS_PACKAGE.md).
4. Prepare and independently review the holdout with the literary-language
   reserve enabled (PILOT_AUTHENTIC_5_9.md and PILOT_AUTHENTIC_RUN_6_1.md).
5. Run the new aggregate-only readiness command on the original inputs:

```sh
python knowledge/academy_training_preflight.py ARKIV PRIVAT/pakke PRIVAT/rettigheter.json PRIVAT/vurdert.json PRIVAT/holdout.json PRIVAT/holdout-review.json --confirm-local-evidence-check
```

It reuses the exact authentic training gate, including original archive
replay, current permissions, split checks and independent evaluation
attestations. It fits the train-only tokenizer in memory but never runs
model optimization, writes files or exposes text, hashes or reviewer names.
Its report is a structural check, not an approval or proof of legal rights.
Default settings match the intended first 300-step wide-long CPU pilot.
Engineering minima: 100 train records / 10 groups; 20 validation records /
3 groups; 20 independent evaluation records / 3 groups / 2 sources.
No authentic approval has been made by this code.

6. Only after real human authorization, run the authentic private training
   command in PILOT_AUTHENTIC_RUN_6_1.md, then use the separate predictive
   exam and six-dimension language diagnostic (PILOT_FINAL_EXAM_6_3.md,
   PILOT_LANGUAGE_EXAM_6_4.md). Do not tune on the final exam.

The measured candidate counts (120 priority, 107 holdout) are not approved
records. The 2,000 internal curriculum candidates are a separate review
track and not part of the writing pilot. All actual texts, credentials,
evidence, training artifacts and reviewer information stay outside Git.
