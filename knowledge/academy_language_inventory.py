"""Metadata-only inventory; never grants training approval."""
from collections import Counter
from norwegian_grammar import records as grammar
from norwegian_sentence_curriculum import records as sentences
from norwegian_meaning_curriculum import build as meaning
from academy_semantic_contrast import build as contrasts
from knowledge import split_for
from academy_writing_scale import assemble, FIXTURE, EXPANSION, NEW

def inventory(semantic_pairs):
    rows=[]
    for family, source in (("grammar",grammar),("sentence",sentences)):
        for r in source():
            rows.append(dict(id=r["id"],family=family,group=r["group_id"],
                split=split_for(r["group_id"]),training_authorized=False))
    for family, source, field in (("meaning",meaning,"cases"),("contrast",contrasts,"prompts")):
        for r in source()[field]:
            rows.append(dict(id=r["id"],family=family,group=None,
                split="unassigned",training_authorized=False))
    for split in ("train","validation","test"):
        for pair in semantic_pairs(split):
            for task in pair["tasks"]:
                rows.append(dict(id=task["id"],family="contextual",group="semantic:"+pair["word"],
                    split=split,training_authorized=False))
    for split, items in assemble(FIXTURE.read_bytes(),EXPANSION.read_bytes(),NEW.read_bytes()).items():
        for r in items:
            rows.append(dict(id=r["id"],family="writing",group="writing:"+r["group"],
                split=split,training_authorized=False))
    if len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Duplicate exercise identity")
    groups={}
    for r in rows:
        if r["group"] is not None and groups.setdefault(r["group"],r["split"])!=r["split"]:
            raise ValueError("Group crosses splits")
    return dict(format="aha-language-inventory-v1",records=rows,
        families=dict(Counter(r["family"] for r in rows)),
        splits=dict(Counter(r["split"] for r in rows)),
        total=len(rows),training_authorized=0,source_text_exported=False,
        independent_evaluation=False)
