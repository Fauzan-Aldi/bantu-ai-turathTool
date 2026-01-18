import os
from agno.team import Team
from ..agents.turath_query import create_turath_query_agent, TurathQueryAgent
from ..agents.turath_team_manager import TurathTeamManagerAgent
# from agno.tools.mcp import MCPTools # Removed
from ..config import settings
from typing import List, Any
from agno.models.openai.like import OpenAILike
from src.turath_skill.scripts.turath_tools import (
    search_library,
    get_book_details,
    get_page_content,
    get_author_bio,
    get_filter_ids,
    list_all_categories,
    list_all_authors,
)


def get_turath_query_agent_instance(
    turath_tools: List[Any] = None,
) -> TurathQueryAgent:
    """Gets an instance of the TurathQueryAgent using the factory method."""
    return create_turath_query_agent(
        turath_tools=turath_tools
    )


def get_turath_team_manager_agent_instance(tools: List[Any] = None):
    """Gets an instance of the TurathTeamManagerAgent."""
    return TurathTeamManagerAgent(
        tools=tools  # Pass tools to the agent
    )


async def get_turath_research_team() -> Team:
    # Define Turath Tools
    turath_tools = [
        search_library,
        get_book_details,
        get_page_content,
        get_author_bio,
        get_filter_ids,
        list_all_categories,
        list_all_authors,
    ]

    # Pass Turath Tools to the manager agent
    manager_agent_tools = turath_tools
    manager_agent = get_turath_team_manager_agent_instance(tools=manager_agent_tools)

    # TurathQueryAgent gets the Turath Tools
    turath_query_member_agent = get_turath_query_agent_instance(
        turath_tools=turath_tools
    )
    if hasattr(turath_query_member_agent, "initialize") and callable(
        getattr(turath_query_member_agent, "initialize")
    ):
        print(f"Initializing member agent: {turath_query_member_agent.name}...")
        await turath_query_member_agent.initialize()
        print(f"Member agent {turath_query_member_agent.name} initialized.")
    else:
        print(
            f"Member agent {turath_query_member_agent.name} does not have an initialize method."
        )

    # Explicitly configure the model for the Team
    team_llm = OpenAILike(
        id=settings.default_model_id,
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
    )

    turath_research_team = Team(
        name="Turath Research Team",
        members=[manager_agent, turath_query_member_agent],
        instructions=[
            "This team specializes in researching Islamic heritage (Turath) texts.",
            "The TurathQueryAgent is the primary expert for finding and detailing specific texts.",
            "The TurathTeamManagerAgent coordinates and delegates tasks.",
        ],
        model=team_llm,  # Pass the explicitly configured model
    )
    return turath_research_team
