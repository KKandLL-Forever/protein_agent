import os

os.environ.setdefault("LLM_PROVIDER", "deepseek")
os.environ.setdefault("LLM_API_KEY", "test-key")
os.environ.setdefault("PROTEIN_BACKEND", "mock")
os.environ.setdefault("SQLITE_PATH", ":memory:")
