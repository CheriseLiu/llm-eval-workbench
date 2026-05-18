from judge.base import JudgeClient
from judge.mock import MockJudgeClient


def build_judge(model_name: str) -> JudgeClient:
    if model_name == "mock-v1":
        return MockJudgeClient()
    if model_name in {"mock-v2", "mock-v2-strict"}:
        return MockJudgeClient(strict=True)
    raise ValueError(
        f"Unknown judge model '{model_name}'. Add an adapter in judge/registry.py "
        "or use mock-v1 for local experiments."
    )
