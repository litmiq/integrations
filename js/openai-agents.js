// OpenAI Agents SDK for JavaScript: new Agent({ tools: [litmiqGrade] })
import { tool } from "@openai/agents";
import { z } from "zod";
import { gradeSummary, TOOL_DESCRIPTION, TOOL_NAME } from "./index.js";
export const litmiqGrade = tool({ name: TOOL_NAME, description: TOOL_DESCRIPTION, parameters: z.object({ repo: z.string().describe("Public GitHub repository as owner/repo") }), execute: ({ repo }) => gradeSummary(repo) });
