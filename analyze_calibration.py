import argparse

from calibration.analyzer import analyze_predictions, compare_prediction_files
from workbench.io import load_rubric, read_jsonl, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze evaluator calibration.")
    parser.add_argument("--predictions", required=True, help="Predictions JSONL file.")
    parser.add_argument("--output", required=True, help="Output report JSON file.")
    parser.add_argument("--compare-to", help="Optional second predictions JSONL for evaluator-vs-evaluator comparison.")
    parser.add_argument("--rubric", help="Optional rubric YAML. When set, only this rubric's item ids are analyzed.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    left = read_jsonl(args.predictions)
    rubric_ids = set(load_rubric(args.rubric).item_ids) if args.rubric else None
    if args.compare_to:
        report = compare_prediction_files(left, read_jsonl(args.compare_to), rubric_ids=rubric_ids)
        mode = "Evaluator vs Evaluator"
    else:
        report = analyze_predictions(left, rubric_ids=rubric_ids)
        mode = "Evaluator vs Human"
    write_json(args.output, report)
    _print_report_summary(mode, args, report, rubric_count=len(rubric_ids) if rubric_ids else None)


def _print_report_summary(mode: str, args: argparse.Namespace, report: dict, rubric_count: int | None = None) -> None:
    print("\n=== Calibration Analysis Completed ===")
    print(f"Mode        : {mode}")
    print(f"Predictions : {args.predictions}")
    if args.compare_to:
        print(f"Compare to  : {args.compare_to}")
    if args.rubric:
        print(f"Rubric      : {args.rubric} ({rubric_count} items)")
    print(f"Report file : {args.output}")

    if "error" in report:
        print(f"\nError: {report['error']}")
        return

    overall = report.get("overall", {})
    print("\nOverall metrics:")
    for key in [
        "support",
        "accuracy",
        "precision",
        "recall",
        "f1",
        "precision_macro",
        "recall_macro",
        "f1_macro",
        "cohen_kappa",
        "weighted_kappa",
        "pearson",
        "spearman",
    ]:
        if key in overall:
            print(f"  - {key}: {overall[key]}")

    print("\nCase analysis:")
    print(f"  - disagreement_count: {report.get('disagreement_count', 0)}")
    if "borderline_count" in report:
        print(f"  - borderline_count: {report.get('borderline_count', 0)}")

    per_rubric = report.get("per_rubric") or {}
    if per_rubric:
        ranked = sorted(
            per_rubric.items(),
            key=lambda item: (
                item[1].get("f1", item[1].get("f1_macro", 0.0)) or 0.0,
                item[1].get("accuracy", 0.0) or 0.0,
            ),
        )
        print("\nLowest scoring rubrics:")
        for rubric_id, metrics in ranked[:5]:
            score = metrics.get("f1", metrics.get("f1_macro"))
            print(
                f"  - {rubric_id}: "
                f"accuracy={metrics.get('accuracy')}, "
                f"f1={score}, "
                f"kappa={metrics.get('cohen_kappa')}"
            )


if __name__ == "__main__":
    main()
