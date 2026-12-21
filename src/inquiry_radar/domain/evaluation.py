"""分级一致率评估：与人工标注对比，输出混淆矩阵与各等级 P/R。"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from .models import Inquiry


def evaluate(rows: list[Inquiry]) -> dict[str, Any]:
    total = 0
    agree = 0
    confusion: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    mismatches: list[dict[str, Any]] = []
    per_grade = {g: {"tp": 0, "fp": 0, "fn": 0} for g in "ABCD"}

    for row in rows:
        label = (row.labels or {}).get("grade")
        if not label:
            continue
        total += 1
        confusion[label][row.grade] += 1
        if label == row.grade:
            agree += 1
            per_grade[label]["tp"] += 1
        else:
            per_grade[label]["fn"] += 1
            per_grade[row.grade]["fp"] += 1
            mismatches.append(
                {
                    "id": row.id,
                    "company": row.company,
                    "subject": row.subject,
                    "label": label,
                    "predicted": row.grade,
                    "score": row.score,
                    "reasons": (row.reasons or [])[:3],
                }
            )

    metrics = {}
    for grade, counts in per_grade.items():
        precision = counts["tp"] / (counts["tp"] + counts["fp"]) if counts["tp"] + counts["fp"] else 0
        recall = counts["tp"] / (counts["tp"] + counts["fn"]) if counts["tp"] + counts["fn"] else 0
        metrics[grade] = {
            "precision": round(precision, 2),
            "recall": round(recall, 2),
            "support": counts["tp"] + counts["fn"],
        }

    return {
        "total": total,
        "agreement": round(agree / total, 3) if total else 0,
        "confusion": {k: dict(v) for k, v in confusion.items()},
        "per_grade": metrics,
        "mismatches": mismatches,
    }
