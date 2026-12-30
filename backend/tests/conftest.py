import os

# Must be set before the app is imported: no real database, keys or tracing in tests
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["GROQ_API_KEY"] = "test"
os.environ["SERPAPI_API_KEY"] = ""
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

import pytest
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.models import Company


@compiles(UUID, "sqlite")
def uuid_on_sqlite(element, compiler, **kwargs):
    return "CHAR(32)"


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


@pytest.fixture
def company(db):
    company = Company(name="Testco Limited", industry="textiles")
    db.add(company)
    db.commit()
    return company


class FakeLLM:
    """Stands in for Groq. Records each prompt and gives a fixed reply."""

    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def runnable(self):
        def respond(prompt):
            messages = prompt.to_messages() if hasattr(prompt, "to_messages") else prompt
            self.prompts.append("\n".join(m.content for m in messages))
            return AIMessage(content=self.reply)
        return RunnableLambda(respond)


@pytest.fixture
def fake_llm():
    return FakeLLM
