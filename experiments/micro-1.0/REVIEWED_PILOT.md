# AHA AI 2.6 — reviewed Norwegian training pilot

The local-only entrypoint reads only the checksum-verified train and
validation files of an explicitly pinned reviewed corpus. It rejects demos,
incomplete review metadata, non-Bokmal rows and cross-split overlap. It
reports counts and byte totals without printing text. It does not inspect the
final exam, grant rights, or independently establish source truth.

```
python experiments/micro-1.0/reviewed_pilot.py CORPUS CORPUS_SHA256
python experiments/micro-1.0/reviewed_pilot.py CORPUS CORPUS_SHA256 --run --out /PRIVATE/PARENT/aha-run-1
```

The first command is a dry preflight; the second requires explicit opt-in and
an existing private parent outside Git worktrees. The chosen pilot thresholds
are 100 train records and 10 groups, 20 validation records and 3 groups,
at most 2 MB and 0.5 MB of respective UTF-8 text. These are conservative
engineering limits for this small CPU implementation, not quality guarantees.
The initial configuration uses 512 requested BPE tokens, four layers,
width 128 and context 128, 300 steps, batch 8, seed 42. Training initializes
new weights; it does not reuse the synthetic model. It keeps best and final
checkpoints and tokenizer verification metrics. The run directory is requested
with owner-only POSIX permissions; the caller is responsible for a private
machine, parent permissions and keeping all files private. No real-data job
is added to public CI. Final exam and release decisions remain separate.

No approved real corpus is available in this repository. Tests use mocked
synthetic trainer metadata and do not establish rights or train on actual
AHA material. The existing public workflows continue using synthetic demos.
