// Vercel AI SDK tool: tools: { litmiqGrade }
import { tool } from "ai";
import { z } from "zod";
import { gradeSummary, TOOL_DESCRIPTION } from "./index.js";
export const litmiqGrade = tool({ description: TOOL_DESCRIPTION, inputSchema: z.object({ repo: z.string().describe("Public GitHub repository as owner/repo") }), execute: ({ repo }) => gradeSummary(repo) });
