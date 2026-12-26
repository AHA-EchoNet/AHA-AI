# Local review detection

Call academy_revision_detection.detect(ledger, source, journals) for one
validated source from academy_evidence_reasoning.source. Supply up to eight
current 10.5 journals. The caller chooses this window and must include all
competing bindings for the claims being evaluated. No background listener
or persistent writes are installed.

Free text such as “Er kunnskap nødvendig for dannelse?” returns candidates
from whole concept labels and aliases. Ambiguous terms are listed separately.
Candidates are retrieval hints only. A malformed controlled source falls back
to this mode as a whole.

For “Observasjonen i kurs viser at knowledge ikke er nyttig.” only a current
journal for (kurs, knowledge, nyttig) can produce a preview. Controlled input
uses exact concept IDs. New origins or a new polarity may warrant review even
when the overall status stays unchanged. Multiple active bindings are deferred.
A preview contains local source text. Keep it private. Recheck the ledger and
journal heads and rerun detection against current snapshots before accepting
any proposal. Origin labels are declared, not authenticated.
