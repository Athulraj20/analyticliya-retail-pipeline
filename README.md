# Why 800 in sales becomes 300

A shop receives six messages about three orders. The dashboard says 800.
Taking only the last arrival per order gives 350. Both answers are wrong.

This [Analyticliya retail lab](https://analyticliya.in/labs/retail-orders) uses
Python and SQL to show what happens when a correction arrives before an older
copy of the same order. All amounts are synthetic whole currency units.

## Run locally

Use Python 3.10+ with SQLite 3.25+ and the standard library. No cloud account,
network access, package installation or credentials are needed after download.

```sh
python pipeline.py
python -m unittest -v
```

On Windows you can substitute `py` for `python`. Each run uses an empty
in-memory database. Within a run, the same batch can be loaded repeatedly.

## Trace the correction

| Step | Orders | Sales | What changed |
| --- | ---: | ---: | --- |
| Sum all messages | 6 messages | 800 | Includes repeat deliveries and an old price |
| Keep the last arrival per order | 3 | 350 | Arrival 6 brings back an old price |
| Keep the highest revision per order | 3 | 300 | Order 102 uses revision 2 at 150 |

The final profit is 45. The margin is 45 / 300 = **15%**. Averaging order
margins gives 16.67% because that treats small and large orders equally.

## How it works

1. [orders.csv](orders.csv) contains full snapshots. Arrival identifies a message.
   The pair of order ID and revision identifies a business version.
2. [pipeline.py](pipeline.py) skips exact retries and rejects conflicting copies.
   Any invalid row rolls back the whole batch.
3. [model.sql](model.sql) uses ROW_NUMBER to pick the highest revision.
   The customer view calculates a weighted margin and returns NULL for zero sales.
4. [test_pipeline.py](test_pipeline.py) checks retries, late events, invalid input,
   rollback and the numbers shown above.

## Try an experiment

In a local copy of the CSV, append `7,102,3,B,120,12`. Run the pipeline again.
Sales should be 270 and profit 42. Next append `8,102,3,B,130,12`.
The conflicting revision should fail the batch. Restore the original fixture
before running the tests.

This small teaching model assumes full snapshots and increasing revisions.
It does not model deletions, refunds, durable checkpoints or concurrent writers.
For more exercises, choose a [free practice test](https://analyticliya.in/free-practice-tests).
