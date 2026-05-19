from langchain_core.language_models import BaseChatModel
from app.config.settings import get_settings


def _create(provider: str, model: str, api_key: str) -> BaseChatModel:
    if provider == "deepseek":
        from langchain_deepseek import ChatDeepSeek
        return ChatDeepSeek(model=model, api_key=api_key, temperature=0.2)
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=model, api_key=api_key, temperature=0.2)
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=model, api_key=api_key, temperature=0.2)
    raise ValueError(f"unknown LLM provider: {provider}")


def get_llm() -> BaseChatModel:
    s = get_settings()
    return _create(s.llm_provider, s.llm_model, s.llm_api_key)
