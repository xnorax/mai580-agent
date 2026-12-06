"""The model, created once (M01 S01)."""
import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

# M01 S01: read OPENAI_API_KEY / OPENAI_MODEL from .env (never commit .env)
load_dotenv()

# M01 S01: one chat model for the whole app; temperature 0 for repeatable experiments
MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
model = init_chat_model(
    MODEL_NAME,
    model_provider="openai",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
)
