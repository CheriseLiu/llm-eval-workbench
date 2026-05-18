from math import isnan
from typing import Any

import pandas as pd
from scipy.stats import pearsonr, spearmanr
from sklearn.metrics import (
    accuracy_score,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def analyze_predictions(records: list[dict[str, Any]], rubric_ids: set[str] | None = None) -> dict[str, Any]:
    rows = _flatten_records(records, rubric_ids=rubric_ids)
    if not rows:
        return {"error": "No comparable prediction/label pairs found."}

    df = pd.DataFrame(rows)
    per_rubric = {}
    for rubric_id, group in df.groupby("rubric_id"):
        per_rubric[rubric_id] = _metric_for_series(group["label"].tolist(), group["prediction"].tolist())

    overall = _metric_for_series(df["label"].tolist(), df["prediction"].tolist())
    disagreements = _disagreement_rows(df)
    borderline = _borderline_rows(df)
    return {
        "rubric_filter": sorted(rubric_ids) if rubric_ids else None,
        "overall": overall,
        "per_rubric": per_rubric,
        "disagreement_count": len(disagreements),
        "disagreements": disagreements[:100],
        "borderline_count": len(borderline),
        "borderline_cases": borderline[:100],
    }


def compare_prediction_files(
    left_records: list[dict[str, Any]],
    right_records: list[dict[str, Any]],
    rubric_ids: set[str] | None = None,
) -> dict[str, Any]:
    left = _prediction_frame(left_records, "left", rubric_ids=rubric_ids)
    right = _prediction_frame(right_records, "right", rubric_ids=rubric_ids)
    merged = left.merge(right, on=["case_id", "rubric_id"], how="inner")
    if merged.empty:
        return {"error": "No overlapping case/rubric predictions found."}

    per_rubric = {}
    for rubric_id, group in merged.groupby("rubric_id"):
        per_rubric[rubric_id] = _metric_for_series(group["left"].tolist(), group["right"].tolist())
    return {
        "rubric_filter": sorted(rubric_ids) if rubric_ids else None,
        "overall": _metric_for_series(merged["left"].tolist(), merged["right"].tolist()),
        "per_rubric": per_rubric,
        "disagreement_count": int((merged["left"] != merged["right"]).sum()),
        "disagreements": merged[merged["left"] != merged["right"]].head(100).to_dict(orient="records"),
    }


def _flatten_records(records: list[dict[str, Any]], rubric_ids: set[str] | None = None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for record in records:
        labels = record.get("labels") or {}
        predictions = record.get("prediction") or {}
        for rubric_id, label in labels.items():
            if rubric_ids is not None and rubric_id not in rubric_ids:
                continue
            if rubric_id not in predictions:
                continue
            rows.append(
                {
                    "case_id": record.get("case_id"),
                    "rubric_id": rubric_id,
                    "label": _normalize_value(label),
                    "prediction": _normalize_value(predictions[rubric_id]),
                    "judge_model": record.get("judge_model"),
                    "prompt_version": record.get("prompt_version"),
                    "rubric_version": record.get("rubric_version"),
                }
            )
    return rows


def _prediction_frame(records: list[dict[str, Any]], column_name: str, rubric_ids: set[str] | None = None) -> pd.DataFrame:
    rows = []
    for record in records:
        for rubric_id, value in (record.get("prediction") or {}).items():
            if rubric_ids is not None and rubric_id not in rubric_ids:
                continue
            rows.append(
                {
                    "case_id": record.get("case_id"),
                    "rubric_id": rubric_id,
                    column_name: _normalize_value(value),
                }
            )
    return pd.DataFrame(rows, columns=["case_id", "rubric_id", column_name])


def _metric_for_series(labels: list[Any], predictions: list[Any]) -> dict[str, Any]:
    labels_num = [_as_number(value) for value in labels]
    preds_num = [_as_number(value) for value in predictions]
    unique_values = _sorted_unique(labels_num + preds_num)
    is_binary = set(unique_values).issubset({0, 1})
    has_two_classes = len(unique_values) >= 2
    is_numeric = all(isinstance(value, int | float) for value in unique_values)
    metric_labels = _metric_labels(unique_values, is_binary)

    result: dict[str, Any] = {
        "support": len(labels_num),
        "accuracy": _round(accuracy_score(labels_num, preds_num)),
        "cohen_kappa": _round(cohen_kappa_score(labels_num, preds_num)) if has_two_classes else None,
        "confusion_matrix": confusion_matrix(labels_num, preds_num, labels=metric_labels).tolist(),
        "labels": metric_labels,
    }
    if is_numeric and len(unique_values) > 2:
        result["weighted_kappa"] = _round(cohen_kappa_score(labels_num, preds_num, weights="quadratic"))
        result["pearson"] = _safe_corr(pearsonr, labels_num, preds_num)
        result["spearman"] = _safe_corr(spearmanr, labels_num, preds_num)
    if is_binary:
        result.update(
            {
                "precision": _round(precision_score(labels_num, preds_num, zero_division=0)),
                "recall": _round(recall_score(labels_num, preds_num, zero_division=0)),
                "f1": _round(f1_score(labels_num, preds_num, zero_division=0)),
            }
        )
    else:
        result.update(
            {
                "precision_macro": _round(precision_score(labels_num, preds_num, average="macro", zero_division=0)),
                "recall_macro": _round(recall_score(labels_num, preds_num, average="macro", zero_division=0)),
                "f1_macro": _round(f1_score(labels_num, preds_num, average="macro", zero_division=0)),
            }
        )
    return result


def _disagreement_rows(df: pd.DataFrame) -> list[dict[str, Any]]:
    diff = df[df["label"] != df["prediction"]].copy()
    return diff.to_dict(orient="records")


def _borderline_rows(df: pd.DataFrame) -> list[dict[str, Any]]:
    numeric = df.copy()
    numeric["label_num"] = numeric["label"].map(_as_number)
    numeric["pred_num"] = numeric["prediction"].map(_as_number)
    numeric = numeric[
        numeric["label_num"].map(_is_number)
        & numeric["pred_num"].map(_is_number)
    ]
    if numeric.empty:
        return []
    numeric["abs_diff"] = (numeric["label_num"] - numeric["pred_num"]).abs()
    borderline = numeric[(numeric["abs_diff"] == 1) & (numeric["label_num"].between(1, 2))]
    return borderline.drop(columns=["label_num", "pred_num"]).to_dict(orient="records")


def _normalize_value(value: Any) -> Any:
    if isinstance(value, bool):
        return int(value)
    return value


def _as_number(value: Any) -> int | float:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int | float):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return value


def _is_number(value: Any) -> bool:
    return isinstance(value, int | float)


def _safe_corr(func, labels: list[int | float], predictions: list[int | float]) -> float | None:
    if len(set(labels)) < 2 or len(set(predictions)) < 2:
        return None
    value = func(labels, predictions).statistic
    if isnan(value):
        return None
    return _round(value)


def _sorted_unique(values: list[Any]) -> list[Any]:
    return sorted(set(values), key=lambda value: (type(value).__name__, str(value)))


def _metric_labels(unique_values: list[Any], is_binary: bool) -> list[Any]:
    if is_binary:
        return [0, 1]
    if set(unique_values).issubset({0, 1, 2, 3}):
        return [0, 1, 2, 3]
    return unique_values


def _round(value: float) -> float:
    return round(float(value), 6)
