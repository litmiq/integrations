"""OpenAI Agents SDK tool. pip install "litmiq-guard[openai-agents]" """
import asyncio

from agents import function_tool

from ._text import DESCRIPTION, NAME
from .core import grade_summary


@function_tool(name_override=NAME, description_override=DESCRIPTION)
async def litmiq_grade(repo: str) -> str:
    return await asyncio.to_thread(grade_summary, repo)
