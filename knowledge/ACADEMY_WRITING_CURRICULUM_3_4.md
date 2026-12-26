# AHA Skrivemotor 3.4 – større, kildeforankret revisjonspensum

3.3 (run 50962157510): 15/15 workflows, 11 writing tests. Actual model outputs remain incoherent; mean reference word overlap 0.0043103 versus unchanged-copy control 0.6046087, anchors 0/16 versus 8/16. Do not promote this model.

Add 40 development-authored synthetic examples: 32 train candidates and 8 fresh development probes. Total 88: 64 train, 16 previously examined holdout, 8 new development probes. Each of eight quality categories has eight train examples. Existing two files remain unchanged and are pinned by their Git blobs. No earlier holdout used for training. Exact text, group and ID overlap checked; semantic similarity still possible. All references require independent editorial review.

    python knowledge/academy_writing_scale.py --allow-demo
    cd knowledge && python -m unittest test_academy_writing_scale -v

This phase expands data, not model weights. Next experiment should compare equal architecture/budget against the original train subset and assess on the new probes, not optimize against the previously examined holdout. Larger corpus and broad language pretraining are necessary; these 64 examples cannot provide general Norwegian competence. No authentic data, production training, private raw texts or deployment.
