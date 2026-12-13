# Local review worker

Run from the knowledge module directory with a validated ledger and the
complete current journal window for the claims under review.

```python
from academy_review_queue import ReviewQueue
from academy_evidence_reasoning import source

queue = ReviewQueue(private_path, ledger, journals)
with queue.background() as worker:
    # In the host event loop, call submit for each incoming source.
    item = source("note", "page-12", "Er kunnskap nødvendig for dannelse?")
    queue.submit(item)
    # Read later in the event loop. Pending work survives context exit.
    state, result = queue.read(item["id"])
```

Keep the context open for the host lifetime. Check worker.done() and call
worker.result() to surface unexpected failures. To process synchronously,
call process_one() until it returns None. A SQLite write transaction
serializes workers. A crash may repeat computation but cannot commit two
results for a source ID. Invalid records are marked rejected.

Priority compares controlled observations to the supplied journal snapshot.
Opposing observations precede other matching observations, then other text.
Every ninth dequeue takes the oldest pending item. Results are independent
previews against the same snapshot. Never apply several previews blindly.
After an accepted change, open a fresh database with updated journals and
resubmit relevant sources. No automatic acceptance, training or startup hook.

Use a dedicated file in a private directory. SQLite holds unencrypted source
text and full review results, including prior evidence. Retain only as long
as needed. Close workers before removing the database and its sidecars.
