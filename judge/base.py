from abc import ABC, abstractmethod

from workbench.schemas import JudgeRequest, JudgeResponse


class JudgeClient(ABC):
    @abstractmethod
    async def complete(self, request: JudgeRequest) -> JudgeResponse:
        raise NotImplementedError

