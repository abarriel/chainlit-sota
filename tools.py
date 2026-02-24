"""Custom tools for the deep agent."""

from config import TAVILY_API_KEY


def get_custom_tools() -> list:
    """Return a list of custom tools based on available API keys."""
    tools = []

    if TAVILY_API_KEY:
        from langchain_community.tools.tavily_search import TavilySearchResults

        tools.append(
            TavilySearchResults(
                max_results=5,
                search_depth="advanced",
                name="web_search",
                description="Search the web for current information. Use this for questions about recent events, facts, or any topic that benefits from up-to-date data.",
            )
        )

    return tools
