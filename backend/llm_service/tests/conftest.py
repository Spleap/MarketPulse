import os

os.environ.setdefault("LLM_PROVIDER", "mock")
os.environ.setdefault("SEARCH_ENABLED", "false")

from app.core.config import get_settings

get_settings.cache_clear()
