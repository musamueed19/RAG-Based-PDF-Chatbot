"""With OpenAI provider, Agno agent configuration. Use it you will."""

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.openai import OpenAIChat

from app.agent.knowledge import get_knowledge
from app.config import get_settings


# For session and memory, one database instance there shall be
_db: SqliteDb | None = None


def get_db() -> SqliteDb:
    """The database instance, get or create you must."""
    global _db
    if _db is None:
        _db = SqliteDb(db_file="agno.db")
    return _db


def create_agent() -> Agent:
    """An Agno agent with OpenAI, memory, and knowledge create you must."""
    settings = get_settings()
    db = get_db()
    knowledge = get_knowledge()

    # From settings, the API key use you must
    model = OpenAIChat(
        id="gpt-4.1-nano",
        api_key=settings.openai_api_key,
    )

    # Memory and knowledge enabled, the agent shall have
    agent = Agent(
        name="PDF Bot Agent",
        model=model,
        db=db,
        knowledge=knowledge,
        enable_user_memories=True,  # Agno's memory system, enable it we do
        search_knowledge=True,  # When relevant, search knowledge the agent will
        description="A helpful assistant that answers questions about uploaded PDF documents.",
    )

    return agent
