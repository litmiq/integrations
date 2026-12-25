"""Runs each adapter whose framework is installed. CI installs all of them. LITMIQ_FRAMEWORKS=langchain,crewai requires those."""
import asyncio
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]))
from litmiq_guard import core

NEED = [x for x in os.environ.get("LITMIQ_FRAMEWORKS", "").split(",") if x]
G = core.Grade("good/server", "A", 92, scorecard_url="https://litmiq.com/score/good/server/")


def adapter(name):
    try:
        return __import__("litmiq_guard." + name, fromlist=["x"])
    except ImportError:
        if name in NEED:
            raise
        raise unittest.SkipTest(name + " is not installed")


@mock.patch.object(core, "get_grade", return_value=G)
class T(unittest.TestCase):
    def test_langchain(self, _):
        t = adapter("langchain").litmiq_grade_tool()
        self.assertIn("grade A", t.invoke({"repo": "good/server"}))
        self.assertIn("repo", t.args)

    def test_llamaindex(self, _):
        self.assertIn("grade A", str(adapter("llamaindex").litmiq_grade_tool().call(repo="good/server")))

    def test_crewai(self, _):
        self.assertIn("grade A", adapter("crewai").LitmiqGradeTool().run(repo="good/server"))

    def test_openai_agents(self, _):
        m = adapter("openai_agents")
        from agents.tool_context import ToolContext
        args = json.dumps({"repo": "good/server"})
        ctx = ToolContext(context=None, tool_name="litmiq_grade", tool_call_id="1", tool_arguments=args)
        self.assertIn("grade A", asyncio.run(m.litmiq_grade.on_invoke_tool(ctx, args)))


if __name__ == "__main__":
    unittest.main()
