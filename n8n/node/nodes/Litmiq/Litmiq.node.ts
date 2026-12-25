import { NodeConnectionTypes, type INodeType, type INodeTypeDescription } from 'n8n-workflow';

export class Litmiq implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'Litmiq',
		name: 'litmiq',
		icon: { light: 'file:litmiq.svg', dark: 'file:litmiq.dark.svg' },
		group: ['input'],
		version: 1,
		subtitle: 'Get security grade',
		description: 'Get the security grade of an MCP server or AI agent repository',
		defaults: { name: 'Litmiq' },
		usableAsTool: true,
		inputs: [NodeConnectionTypes.Main],
		outputs: [NodeConnectionTypes.Main],
		requestDefaults: { baseURL: 'https://litmiq.com', headers: { Accept: 'application/json' } },
		properties: [
			{
				displayName: 'Resource',
				name: 'resource',
				type: 'options',
				noDataExpression: true,
				options: [{ name: 'Repository', value: 'repository' }],
				default: 'repository',
			},
			{
				displayName: 'Operation',
				name: 'operation',
				type: 'options',
				noDataExpression: true,
				displayOptions: { show: { resource: ['repository'] } },
				options: [
					{
						name: 'Get Grade',
						value: 'getGrade',
						action: 'Get the grade of a repository',
						description: 'Read the published grade, or scan a public repository that is not in the index',
						routing: { request: { method: 'GET', url: '/api/scan' } },
					},
				],
				default: 'getGrade',
			},
			{
				displayName: 'Repository',
				name: 'repo',
				type: 'string',
				required: true,
				default: '',
				placeholder: 'e.g. github/github-mcp-server',
				description: 'Public GitHub repository as owner/repo',
				displayOptions: { show: { resource: ['repository'], operation: ['getGrade'] } },
				routing: { request: { qs: { repo: '={{ $value }}' } } },
			},
		],
	};
}
