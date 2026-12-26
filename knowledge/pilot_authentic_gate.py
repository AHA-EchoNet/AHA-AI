"""Replay authentic pilot evidence before handing data to a private CPU runner.

This checks recorded attestations and immutable inputs; it cannot establish
legal truth, reviewer identity or actual consent. No holdout text is returned
to the trainer. This module itself never trains.
"""
from datetime import date
import json

from pilot_corpus_package import verify_package, build_package
from pilot_training_plan import plan_from_verified_files
from pilot_holdout import prepare_holdout
from pilot_holdout_review import verify_review
from pilot_rights_registry import fingerprint, load_pilot, archive_revisions
from speech_priority import load_metadata, prioritize


def prepare_handoff(package, items, revisions, registry, reviewed,
                    holdout, holdout_candidates, holdout_review, settings, *, today=None):
    today = today or date.today()
    items = list(items)
    # Rebuild the independent candidate set instead of trusting an editable receipt.
    expected = prepare_holdout(items, holdout_candidates, revisions, **holdout["quotas"])
    if expected != holdout:
        raise ValueError("Independent holdout evidence mismatch")
    manifest = verify_package(package, items, revisions, registry, reviewed, today=today)
    reviewers = [r["reviewer"] for r in reviewed if r["decision"] == "accept"]
    reviewers += [s["reviewer"] for s in registry["scopes"]
                  if all(v == "granted" for v in s["permissions"].values())]
    receipt = verify_review(holdout, holdout_review, today=today, training_reviewers=reviewers)
    # A blocked independent evaluation must not trigger tokenizer fitting.
    if not receipt["recorded_review_thresholds_met"]:
        raise ValueError("Independent evaluation thresholds not met")
    _, files = build_package(items, revisions, registry, reviewed,
                             confirm_public_content=True,
                             today=date.fromisoformat(manifest["evaluated_on"]))
    plan, tokenizer = plan_from_verified_files(manifest, files, settings)
    if not plan["pilot_data_thresholds_met"] or tokenizer is None:
        raise ValueError("Training package thresholds not met")
    binding = dict(format="aha-authentic-pilot-handoff-v1",
                   archive_revisions=dict(revisions),
                   package_manifest_sha256=plan["package_manifest_sha256"],
                   holdout_plan_sha256=receipt["plan_sha256"],
                   holdout_review_sha256=receipt["review_sha256"],
                   holdout_receipt_sha256=fingerprint(receipt),
                   evaluation_records=len(receipt["accepted"]),
                   evaluation_groups=receipt["groups"],
                   recorded_attestations_checked=True,
                   independent_verification=False,
                   production_ready=False)
    # No evaluation passage, locator, reviewer name or rights evidence goes to trainer.
    trainer_files = {k: files[k] for k in ("train.jsonl", "validation.jsonl")}
    return plan, tokenizer, trainer_files, binding


def _replay_archives(folder, package, registry_path, review_path, holdout_path,
                     holdout_review_path, settings):
    from pilot_holdout import collect_candidates
    items, revisions = load_pilot(folder)
    metadata = load_metadata(folder / "speech")
    # Validate provenance and speaker isolation for the entire original pilot.
    prioritize(items, metadata)
    registry, reviewed, holdout, holdout_review = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in (registry_path, review_path, holdout_path, holdout_review_path)]
    result = prepare_handoff(package, items, revisions, registry, reviewed,
                             holdout, collect_candidates(folder), holdout_review, settings)
    if archive_revisions(folder) != revisions:
        raise ValueError("Archive revisions changed during authentic handoff")
    return result, holdout, holdout_review


def from_archives(folder, package, registry_path, review_path, holdout_path,
                  holdout_review_path, settings):
    """Training entry point: never returns evaluation text."""
    result, _, _ = _replay_archives(folder, package, registry_path, review_path,
                                   holdout_path, holdout_review_path, settings)
    return result


def evaluation_from_archives(folder, package, registry_path, review_path, holdout_path,
                             holdout_review_path, settings):
    """Separate evaluation entry point, only after full evidence replay."""
    result, holdout, review = _replay_archives(folder, package, registry_path, review_path,
                                             holdout_path, holdout_review_path, settings)
    accepted = {r["id"] for r in review["rows"] if r["decision"] == "accept"}
    rows = [dict(id=r["id"], text=r["item"]["text"], source=r["item"]["source"],
                 group=r["item"]["group"]) for r in holdout["rows"] if r["id"] in accepted]
    if len(rows) != result[3]["evaluation_records"]:
        raise ValueError("Evaluation count mismatch")
    return result, rows
