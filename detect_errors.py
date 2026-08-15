"""
Rule-based automated review of batch records against 6 documentation
error classes. Scored against the ground truth written by
generate_data.py so the reported catch rate is measured, not asserted.

Rules (each independent, a record can trigger more than one):
  - Missing Signature: `signed` is False
  - Date Out of Sequence: review_date before prep_date
  - Quantity Out of Tolerance: |actual - target| / target > 3%
  - Missing Field: operator or lot_number is null
  - Duplicate Lot Number: lot_number appears on >1 record
  - Unauthorized Operator Initials: operator not in the authorized roster
"""
import pandas as pd

AUTHORIZED_OPERATORS = {f"OP{n:03d}" for n in range(1, 33)}
QTY_TOLERANCE = 0.03


def detect(df):
    df = df.copy()
    df["prep_date"] = pd.to_datetime(df["prep_date"])
    df["review_date"] = pd.to_datetime(df["review_date"])

    flags = {cls: pd.Series(False, index=df.index) for cls in [
        "Missing Signature", "Date Out of Sequence", "Quantity Out of Tolerance",
        "Missing Field", "Duplicate Lot Number", "Unauthorized Operator Initials",
    ]}

    flags["Missing Signature"] = df["signed"] == False  # noqa: E712
    flags["Date Out of Sequence"] = df["review_date"] < df["prep_date"]

    rel_dev = (df["actual_qty"] - df["target_qty"]).abs() / df["target_qty"]
    flags["Quantity Out of Tolerance"] = rel_dev > QTY_TOLERANCE

    flags["Missing Field"] = df["operator"].isna() | df["lot_number"].isna()

    dup_counts = df["lot_number"].value_counts()
    dup_lots = set(dup_counts[dup_counts > 1].index) - {None}
    flags["Duplicate Lot Number"] = df["lot_number"].isin(dup_lots)

    flags["Unauthorized Operator Initials"] = ~df["operator"].isin(AUTHORIZED_OPERATORS) & df["operator"].notna()

    return flags


def main():
    df = pd.read_csv("batch_records.csv")
    gt = pd.read_csv("ground_truth.csv")

    flags = detect(df)

    flagged_any = pd.Series(False, index=df.index)
    per_record_classes = {rid: [] for rid in df["record_id"]}
    for cls, flag in flags.items():
        flagged_any |= flag
        for rid in df.loc[flag, "record_id"]:
            per_record_classes[rid].append(cls)

    detected_df = pd.DataFrame({
        "record_id": df["record_id"],
        "flagged": flagged_any.values,
        "flagged_classes": [";".join(per_record_classes[r]) for r in df["record_id"]],
    })
    detected_df.to_csv("detection_report.csv", index=False)

    # --- Score against ground truth ---
    gt_ids = set(gt["record_id"])
    detected_ids = set(detected_df.loc[detected_df["flagged"], "record_id"])

    true_positive = len(gt_ids & detected_ids)
    false_negative = len(gt_ids - detected_ids)
    false_positive = len(detected_ids - gt_ids)

    recall = true_positive / len(gt_ids) if gt_ids else float("nan")
    precision = true_positive / len(detected_ids) if detected_ids else float("nan")

    print(f"Records with an injected error (ground truth): {len(gt_ids)}")
    print(f"Records flagged by the detector: {len(detected_ids)}")
    print(f"True positives: {true_positive}, False negatives (missed): {false_negative}, "
          f"False positives (flagged clean records): {false_positive}")
    print(f"Recall (catch rate): {recall:.1%}")
    print(f"Precision: {precision:.1%}")

    # per-class recall
    print("\nPer-class recall:")
    per_class_rows = []
    for cls in gt["true_error_class"].unique():
        ids = set(gt.loc[gt["true_error_class"] == cls, "record_id"])
        caught = len(ids & detected_ids)
        rec = caught / len(ids)
        per_class_rows.append({"error_class": cls, "n_records": len(ids), "n_caught": caught, "recall": round(rec, 3)})
        print(f"  {cls}: {caught}/{len(ids)} caught ({rec:.1%})")

    pd.DataFrame(per_class_rows).to_csv("per_class_recall.csv", index=False)

    missed = sorted(gt_ids - detected_ids)
    if missed:
        gt.set_index("record_id").loc[missed].to_csv("missed_errors.csv")

    with open("detection_summary.txt", "w") as f:
        f.write(f"Ground truth error records: {len(gt_ids)}\n")
        f.write(f"Flagged records: {len(detected_ids)}\n")
        f.write(f"True positives: {true_positive}\n")
        f.write(f"False negatives: {false_negative}\n")
        f.write(f"False positives: {false_positive}\n")
        f.write(f"Recall: {recall:.3f}\n")
        f.write(f"Precision: {precision:.3f}\n")


if __name__ == "__main__":
    main()
