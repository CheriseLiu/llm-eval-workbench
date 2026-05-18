import argparse
import asyncio
from collections import Counter

from experiments.runner import run_experiment
from workbench.io import load_rubric, read_jsonl


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run batch evaluator experiment.")
    parser.add_argument("--dataset", required=True, help="Path to JSONL dataset.")
    parser.add_argument("--rubric", required=True, help="Path to rubric YAML.")
    parser.add_argument("--prompt", required=True, help="Path to evaluator prompt template.")
    parser.add_argument("--judge-model", required=True, help="Judge model name, e.g. mock-v1.")
    parser.add_argument("--experiment-name", required=True, help="Experiment output folder name.")
    parser.add_argument("--output-dir", default="results", help="Base output directory.")
    parser.add_argument("--concurrency", type=int, default=5, help="Async concurrency.")
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    output = await run_experiment(
        dataset_path=args.dataset,
        rubric_path=args.rubric,
        prompt_path=args.prompt,
        judge_model=args.judge_model,
        experiment_name=args.experiment_name,
        output_dir=args.output_dir,
        concurrency=args.concurrency,
    )
    predictions_path = output / "predictions.jsonl"
    records = read_jsonl(predictions_path)
    rubric = load_rubric(args.rubric)
    _print_experiment_summary(args, output, records, rubric.item_ids)


def _print_experiment_summary(args: argparse.Namespace, output, records: list[dict], rubric_ids: list[str]) -> None:
    print("\n=== Experiment Completed ===")
    print(f"Experiment name : {args.experiment_name}")
    print(f"Dataset         : {args.dataset}")
    print(f"Judge model     : {args.judge_model}")
    print(f"Prompt          : {args.prompt}")
    print(f"Rubric          : {args.rubric}")
    print(f"Cases evaluated : {len(records)}")
    print(f"Rubric items    : {len(rubric_ids)}")

    missing = 0
    value_counter: Counter[str] = Counter()
    positive_binary_counter: Counter[str] = Counter()
    for record in records:
        prediction = record.get("prediction") or {}
        missing += len([rubric_id for rubric_id in rubric_ids if rubric_id not in prediction])
        for rubric_id, value in prediction.items():
            value_counter[f"{rubric_id}={value}"] += 1
            if value == 1:
                positive_binary_counter[rubric_id] += 1

    print("\nPrediction quick stats:")
    print(f"Missing rubric outputs: {missing}")
    if positive_binary_counter:
        print("Top positive/level-1 outputs:")
        for rubric_id, count in positive_binary_counter.most_common(8):
            print(f"  - {rubric_id}: {count}")
    else:
        print("Top positive/level-1 outputs: none")

    print("\nOutput files:")
    print(f"  - Predictions : {output / 'predictions.jsonl'}")
    print(f"  - Metadata    : {output / 'experiment.json'}")


if __name__ == "__main__":
    asyncio.run(main())
