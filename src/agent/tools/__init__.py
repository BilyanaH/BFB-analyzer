from src.agent.tools.list_companies import LIST_COMPANIES_TOOL, list_companies

TOOLS = [LIST_COMPANIES_TOOL]

TOOL_FUNCTIONS = {
    "list_companies": list_companies,
}
