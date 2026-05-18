from pathlib import Path

from judge.base import JudgeClient
from workbench.schemas import EvaluationCase, EvaluationRecord, JudgeRequest, RubricSpec


class Evaluator:
    def __init__(
        self,
        *,
        experiment_name: str,
        judge_model: str,
        judge_client: JudgeClient,
        prompt_path: str,
        prompt_text: str,
        prompt_version: str,
        rubric_path: str,
        rubric: RubricSpec,
    ) -> None:
        self.experiment_name = experiment_name
        self.judge_model = judge_model
        self.judge_client = judge_client
        self.prompt_path = prompt_path
        self.prompt_text = prompt_text
        self.prompt_version = prompt_version
        self.rubric_path = rubric_path
        self.rubric = rubric

    async def evaluate_case(self, case: EvaluationCase) -> EvaluationRecord:
        rendered_prompt = self._render_prompt(case)
        response = await self.judge_client.complete(
            JudgeRequest(
                case=case,
                prompt_text=rendered_prompt,
                rubric=self.rubric,
                judge_model=self.judge_model,
            )
        )
        return EvaluationRecord(
            experiment_name=self.experiment_name,
            case_id=case.case_id,
            judge_model=self.judge_model,
            prompt_path=str(Path(self.prompt_path)),
            prompt_version=self.prompt_version,
            rubric_path=str(Path(self.rubric_path)),
            rubric_id=self.rubric.rubric_id,
            rubric_version=self.rubric.version,
            prediction=response.parsed,
            labels=case.labels,
            raw_response=response.raw_response,
            metadata={**case.metadata, "usage": response.usage},
        )

    def _render_prompt(self, case: EvaluationCase) -> str:
        dialogue_text = "\n".join(f"{turn.role}: {turn.text}" for turn in case.dialogue)
        rubric_text = self.rubric.model_dump_json(indent=2)
        return (
            self.prompt_text
            .replace("{{dialogue}}", dialogue_text)
            .replace("{{target_response}}", case.target_response)
            .replace("{{rubric}}", rubric_text)
        )

