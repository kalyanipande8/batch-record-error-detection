"""
Generates a synthetic batch record dataset: each record has the fields a
simple manufacturing batch record would carry (operator, dates, lot
number, target/actual quantity, signature). A known subset of records
have a documentation error deliberately injected, drawn from 6 classes.
Ground truth (which records/fields have errors) is kept in
`ground_truth.csv` so the detector's actual catch rate can be measured
honestly rather than asserted.
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

rng = np.random.default_rng(21)

N_RECORDS = 520
OPERATORS = [f"OP{n:03d}" for n in range(1, 41)]
ERROR_CLASSES = [
    "Missing Signature",
    "Date Out of Sequence",
    "Quantity Out of Tolerance",
    "Missing Field",
    "Duplicate Lot Number",
    "Unauthorized Operator Initials",
]

AUTHORIZED_OPERATORS = set(OPERATORS[:32])  # last 8 are "not yet trained" / unauthorized

records = []
lot_numbers_used = set()
start_date = datetime(2025, 1, 1)

for i in range(N_RECORDS):
    prep_date = start_date + timedelta(hours=int(rng.integers(0, 5000)))
    review_date = prep_date + timedelta(hours=int(rng.integers(1, 48)))

    lot_number = f"LOT-{rng.integers(100000, 999999)}"
    operator = rng.choice(list(AUTHORIZED_OPERATORS))  # normal records only use trained/authorized staff
    target_qty = round(float(rng.uniform(50, 500)), 2)
    actual_qty = round(target_qty * rng.normal(1.0, 0.01), 2)  # normally within ~1%
    signed = True

    record = {
        "record_id": f"BR-{i:05d}",
        "lot_number": lot_number,
        "operator": operator,
        "prep_date": prep_date,
        "review_date": review_date,
        "target_qty": target_qty,
        "actual_qty": actual_qty,
        "signed": signed,
    }
    records.append(record)

# Inject errors into a random subset (~18% of records), one error class each
n_errors = int(N_RECORDS * 0.18)
error_indices = rng.choice(N_RECORDS, size=n_errors, replace=False)
ground_truth = []

for idx in error_indices:
    cls = rng.choice(ERROR_CLASSES)
    rec = records[idx]

    if cls == "Missing Signature":
        rec["signed"] = False
    elif cls == "Date Out of Sequence":
        rec["review_date"] = rec["prep_date"] - timedelta(hours=int(rng.integers(1, 24)))
    elif cls == "Quantity Out of Tolerance":
        direction = rng.choice([-1, 1])
        rec["actual_qty"] = round(rec["target_qty"] * (1 + direction * rng.uniform(0.05, 0.15)), 2)
    elif cls == "Missing Field":
        field = rng.choice(["operator", "lot_number"])
        rec[field] = None
    elif cls == "Duplicate Lot Number":
        # reuse a lot number from an earlier record
        earlier = rng.integers(0, max(idx, 1))
        rec["lot_number"] = records[earlier]["lot_number"]
    elif cls == "Unauthorized Operator Initials":
        rec["operator"] = rng.choice([o for o in OPERATORS if o not in AUTHORIZED_OPERATORS])

    ground_truth.append({"record_id": rec["record_id"], "true_error_class": cls})

df = pd.DataFrame(records)
df.to_csv("batch_records.csv", index=False)

gt = pd.DataFrame(ground_truth)
gt.to_csv("ground_truth.csv", index=False)

print(f"Wrote {len(df)} batch records; {len(gt)} have an injected documentation error "
      f"across {len(ERROR_CLASSES)} classes")
