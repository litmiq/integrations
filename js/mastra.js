// Mastra tool: new Agent({ tools: { litmiqGrade } })
import { createTool } from "@mastra/core/tools";
import { z } from "zod";
import { gradeSummary, TOOL_DESCRIPTION, TOOL_NAME } from "./index.js";
export const litmiqGrade = createTool({ id: TOOL_NAME, description: TOOL_DESCRIPTION, inputSchema: z.object({ repo: z.string().describe("Public GitHub repository as owner/repo") }), outputSchema: z.object({ summary: z.string() }), execute: async ({ repo }) => ({ summary: await gradeSummary(repo) }) });
