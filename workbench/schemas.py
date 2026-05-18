from typing import Any, Literal

from pydantic import BaseModel, Field


Role = Literal["collector", "customer"]
RubricType = Literal["binary", "ordinal"]


class DialogueTurn(BaseModel):
    role: Role
    text: str


class EvaluationCase(BaseModel):
    case_id: str
    dialogue: list[DialogueTurn]
    target_response: str
    labels: dict[str, int | float | str] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RubricItem(BaseModel):
    id: str
    name: str
    type: RubricType
    description: str
    levels: dict[int, str] | None = None
    fail_fast: bool = False


class RubricGroup(BaseModel):
    id: str
    name: str
    description: str = ""
    items: list[RubricItem]


class RubricSpec(BaseModel):
    rubric_id: str
    version: str
    task: str
    groups: list[RubricGroup]

    @property
    def item_ids(self) -> list[str]:
        return [item.id for group in self.groups for item in group.items]


class JudgeRequest(BaseModel):
    case: EvaluationCase
    prompt_text: str
    rubric: RubricSpec
    judge_model: str


class JudgeResponse(BaseModel):
    parsed: dict[str, int | float | str | bool | None]
    raw_response: str
    usage: dict[str, Any] = Field(default_factory=dict)


class EvaluationRecord(BaseModel):
    experiment_name: str
    case_id: str
    judge_model: str
    prompt_path: str
    prompt_version: str
    rubric_path: str
    rubric_id: str
    rubric_version: str
    prediction: dict[str, int | float | str | bool | None]
    labels: dict[str, int | float | str]
    raw_response: str
    metadata: dict[str, Any] = Field(default_factory=dict)

