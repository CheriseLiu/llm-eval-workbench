import asyncio
from datetime import datetime, timezone
from pathlib import Path

from evaluators.evaluator import Evaluator
from judge.registry import build_judge
from workbench.io import load_jsonl_dataset, load_prompt, load_rubric, write_json, write_jsonl
from workbench.schemas import EvaluationRecord


async def run_experiment(
    *,
    dataset_path: str,
    rubric_path: str,
    prompt_path: str,
    judge_model: str,
    experiment_name: str,
    output_dir: str = "results",
    concurrency: int = 5,
) -> Path:
    if concurrency < 1:
        raise ValueError("concurrency must be greater than or equal to 1")

    cases = load_jsonl_dataset(dataset_path)
    rubric = load_rubric(rubric_path)
    prompt_text, prompt_version = load_prompt(prompt_path)
    judge_client = build_judge(judge_model)
    evaluator = Evaluator(
        experiment_name=experiment_name,
        judge_model=judge_model,
        judge_client=judge_client,
        prompt_path=prompt_path,
        prompt_text=prompt_text,
        prompt_version=prompt_version,
        rubric_path=rubric_path,
        rubric=rubric,
    )

    semaphore = asyncio.Semaphore(concurrency)

    async def run_one(case) -> EvaluationRecord:
        async with semaphore:
            return await evaluator.evaluate_case(case)

    records = await asyncio.gather(*(run_one(case) for case in cases))

    experiment_dir = Path(output_dir) / experiment_name
    write_jsonl(experiment_dir / "predictions.jsonl", [record.model_dump() for record in records])
    write_json(
        experiment_dir / "experiment.json",
        {
            "experiment_name": experiment_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "dataset_path": dataset_path,
            "rubric_path": rubric_path,
            "rubric_id": rubric.rubric_id,
            "rubric_version": rubric.version,
            "prompt_path": prompt_path,
            "prompt_version": prompt_version,
            "judge_model": judge_model,
            "case_count": len(cases),
            "concurrency": concurrency,
        },
    )
    return experiment_dir
