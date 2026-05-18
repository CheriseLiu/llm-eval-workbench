import json
from pathlib import Path
from typing import Iterable

import yaml

from workbench.schemas import EvaluationCase, RubricSpec


def load_jsonl_dataset(path: str | Path) -> list[EvaluationCase]:
    cases: list[EvaluationCase] = []
    with Path(path).open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                cases.append(EvaluationCase.model_validate_json(line))
            except Exception as exc:
                raise ValueError(f"Failed to parse dataset line {line_number}: {exc}") from exc
    return cases


def load_rubric(path: str | Path) -> RubricSpec:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return RubricSpec.model_validate(data)


def load_prompt(path: str | Path) -> tuple[str, str]:
    text = Path(path).read_text(encoding="utf-8")
    version = "unknown"
    for line in text.splitlines()[:5]:
        if line.lower().startswith("# version:"):
            version = line.split(":", 1)[1].strip()
    return text, version


def write_json(path: str | Path, data: object) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: str | Path, rows: Iterable[dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

def read_jsonl(path: str | Path) -> list[dict]:
    rows: list[dict] = []
    with Path(path).open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                rows.append(json.loads(line))
    return rows

