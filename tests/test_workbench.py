import asyncio
from pathlib import Path

import pytest

from calibration.analyzer import analyze_predictions, compare_prediction_files
from experiments.runner import run_experiment
from workbench.io import read_jsonl


def test_experiment_and_calibration(tmp_path: Path) -> None:
    experiment_dir = asyncio.run(
        run_experiment(
            dataset_path="datasets/sample_collection_cases.jsonl",
            rubric_path="rubrics/stage2_mixed_demo_v1.yaml",
            prompt_path="prompts/compliance_v1.txt",
            judge_model="mock-v1",
            experiment_name="test_run",
            output_dir=str(tmp_path),
        )
    )
    predictions = read_jsonl(experiment_dir / "predictions.jsonl")
    assert len(predictions) == 4
    assert predictions[0]["prompt_version"] == "compliance_v1"

    report = analyze_predictions(predictions)
    assert "overall" in report
    assert "per_rubric" in report
    assert "threatening_language" in report["per_rubric"]


def test_calibration_filters_by_rubric_ids() -> None:
    records = [
        {
            "case_id": "case_001",
            "prediction": {
                "cancel_overdue_record": 1,
                "extra_field": 1,
            },
            "labels": {
                "cancel_overdue_record": 1,
                "extra_field": 0,
            },
        }
    ]
    report = analyze_predictions(records, rubric_ids={"cancel_overdue_record"})
    assert report["overall"]["support"] == 1
    assert report["overall"]["accuracy"] == 1.0
    assert "cancel_overdue_record" in report["per_rubric"]
    assert "extra_field" not in report["per_rubric"]


def test_compare_predictions_handles_empty_side() -> None:
    report = compare_prediction_files(
        [{"case_id": "case_001", "prediction": {"policy_fit": 1}}],
        [],
    )
    assert report == {"error": "No overlapping case/rubric predictions found."}


def test_calibration_handles_string_categories() -> None:
    report = analyze_predictions(
        [
            {
                "case_id": "case_001",
                "prediction": {"tone": "safe"},
                "labels": {"tone": "safe"},
            },
            {
                "case_id": "case_002",
                "prediction": {"tone": "risky"},
                "labels": {"tone": "safe"},
            },
            {
                "case_id": "case_003",
                "prediction": {"tone": "unsafe"},
                "labels": {"tone": "risky"},
            },
        ]
    )
    assert report["overall"]["support"] == 3
    assert report["overall"]["accuracy"] == pytest.approx(1 / 3)
    assert "f1_macro" in report["overall"]


def test_run_experiment_rejects_invalid_concurrency(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="concurrency"):
        asyncio.run(
            run_experiment(
                dataset_path="datasets/sample_collection_cases.jsonl",
                rubric_path="rubrics/stage2_mixed_demo_v1.yaml",
                prompt_path="prompts/compliance_v1.txt",
                judge_model="mock-v1",
                experiment_name="invalid_concurrency",
                output_dir=str(tmp_path),
                concurrency=0,
            )
        )


def test_package_config_includes_experiments_package() -> None:
    pyproject = Path("pyproject.toml").read_text(encoding="utf-8")
    assert '"experiments*"' in pyproject
