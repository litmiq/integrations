"""LlamaIndex tool. pip install "litmiq-guard[llamaindex]" """
from llama_index.core.tools import FunctionTool

from ._text import DESCRIPTION, NAME
from .core import grade_summary


def litmiq_grade_tool() -> FunctionTool:
    def lookup(repo: str) -> str:
        return grade_summary(repo)

    return FunctionTool.from_defaults(fn=lookup, name=NAME, description=DESCRIPTION)
