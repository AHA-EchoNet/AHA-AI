# History Go text adapters — 0.5 candidate

Inspected source revision: af12403f0c73efc2d7f88f6467f8ec7776e3b9c7.

- PlaceCard: data/places/historie/oslo/places_historie/akershus_festning.json and aamot_bru.json. Both have plain-text desc and popupDesc (four selectable fields total).
- Fagverket: data/fagverk/historie/1814_statsdannelse/01-grunnlov-representasjon-og-embetsstat.json. Four sections, 12 paragraphs with aligned claim lists, five concepts.
- Only these source layouts are supported so far. Metadata, images, coordinates, profile notes and other unselected content are not exported.

From knowledge/:
```
python -m unittest -v
python historygo_text.py source.json review.json --out reviewed.jsonl
python knowledge.py build reviewed.jsonl --out run-003
```

Review JSON: sha256 of exact input bytes, pinned revision, path, layout (place or fagverk), records (object keyed by place_id:desc, place_id:popupDesc, section_id:p1 etc. or concept:concept_id). Each decision must contain training_approved, redistribution_approved, public_content (all true), rights, reviewer, group_id and nonempty canonical_fact_ids. Assign canonical facts across quiz and text sources consistently; source-specific claim IDs are hints, not cross-source fact IDs. Approval flags are not legal verification. The digest binds the reviewed bytes but the operator must verify their origin.

The adapter emits origin metadata; the current shared build retains URL/revision but not origin. No actual production text has been exported into this public repository. No model training or runtime tests are claimed yet. The Norwegian language tag is restricted to this Norwegian source pilot; other languages need explicit mapping and review.
