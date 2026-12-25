"""LangChain and LangGraph tool. pip install "litmiq-guard[langchain]" """
from langchain_core.tools import StructuredTool

from ._text import DESCRIPTION, NAME
from .core import grade_summary


def litmiq_grade_tool() -> StructuredTool:
    def lookup(repo: str) -> str:
        return grade_summary(repo)

    return StructuredTool.from_function(func=lookup, name=NAME, description=DESCRIPTION)
