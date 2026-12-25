"""CrewAI tool. pip install "litmiq-guard[crewai]" """
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from ._text import DESCRIPTION, NAME
from .core import grade_summary


class GradeInput(BaseModel):
    repo: str = Field(..., description="Public GitHub repository as owner/repo")


class LitmiqGradeTool(BaseTool):
    name: str = NAME
    description: str = DESCRIPTION
    args_schema: type[BaseModel] = GradeInput

    def _run(self, repo: str) -> str:
        return grade_summary(repo)
