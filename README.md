# Batch Record Error Detection Tool

Rule-based automated review of simulated batch records against 6
documentation error classes, scored against a known ground truth so the
catch rate is measured, not asserted.

**Data is synthetic.** `generate_data.py` creates 520 simulated batch
records (operator, lot number, prep/review dates, target/actual quantity,
signature flag), with documentation errors deliberately injected into
~18% of records across 6 classes: Missing Signature, Date Out of
Sequence, Quantity Out of Tolerance, Missing Field, Duplicate Lot Number,
and Unauthorized Operator Initials. Which records have which injected
error is written to `ground_truth.csv`. This is not real batch record
data from any employer.

## What it does

1. `generate_data.py` — writes `batch_records.csv` and `ground_truth.csv`.
2. `detect_errors.py` — applies one independent rule per error class
   (e.g. `signed == False`, `review_date < prep_date`, `|actual - target|
   / target > 3%`, duplicate lot numbers, operator not on the authorized
   roster), then scores the flagged records against `ground_truth.csv`
   to compute recall and precision honestly.

## Results (from an actual run of this code)

- 520 records, 93 with an injected error (17.9%).
- **Recall (catch rate): 100%** — every injected error was flagged
  (rule-based checks are deterministic and exactly match how the errors
  were injected, so 100% recall here mainly reflects that the rules and
  the injection logic are testing the same conditions, not that the tool
  would catch 100% of real-world documentation errors, which are messier
  than these 6 clean-cut classes).
- **Precision: 89.4%** (93 true positives, 11 false positives out of 104
  flagged records) — the false positives are legitimate near-threshold
  cases (e.g. a record whose actual quantity happened to deviate from
  target by just over 3% through ordinary process noise, not an injected
  error), which is realistic rule-based-QC behavior.
- Per-class recall: 100% for all 6 classes (20/20, 15/15, 10/10, 16/16,
  18/18, 14/14 — see `per_class_recall.csv`).

An earlier version of the data generator assigned operators uniformly
across the full 40-person roster for *every* record, which meant ~20% of
clean records coincidentally used an unauthorized-operator ID by chance —
inflating false positives to 72/165 and precision down to 56%. That was a
bug in the synthetic data (clean records should only use trained staff),
not a real finding; fixing it is what produced the 89.4% figure above.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python generate_data.py
python detect_errors.py
```
