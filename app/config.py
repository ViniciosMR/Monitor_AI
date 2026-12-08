import os


DATABASE_URL = os.getenv("DATABASE_URL")
MONITOR_INTERVAL_SECONDS = int(os.getenv("MONITOR_INTERVAL_SECONDS", "60"))
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_API_URL = os.getenv(
    "LLM_API_URL", "https://api.openai.com/v1/chat/completions"
)
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

if MONITOR_INTERVAL_SECONDS < 5:
    raise ValueError("MONITOR_INTERVAL_SECONDS must be at least 5")
