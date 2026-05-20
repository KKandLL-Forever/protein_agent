from langchain_core.language_models import BaseChatModel
from app.config.settings import get_settings


def _create(provider: str, model: str, api_key: str, base_url: str | None = None) -> BaseChatModel:
    if provider == "deepseek":
        from langchain_deepseek import ChatDeepSeek
        kwargs = {"model": model, "api_key": api_key, "temperature": 0.2}
        if base_url:
            kwargs["api_base"] = base_url
        return ChatDeepSeek(**kwargs)
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        kwargs = {"model": model, "api_key": api_key, "temperature": 0.2}
        if base_url:
            kwargs["base_url"] = base_url
        return ChatOpenAI(**kwargs)
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        kwargs = {"model": model, "api_key": api_key, "temperature": 0.2}
        if base_url:
            kwargs["base_url"] = base_url
        return ChatAnthropic(**kwargs)
    raise ValueError(f"unknown LLM provider: {provider}")


def get_llm() -> BaseChatModel:
    s = get_settings()
    if s.llm_provider == "fake":
        from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
        from langchain_core.messages import AIMessage
        return FakeMessagesListChatModel(responses=[
            AIMessage(content="", tool_calls=[{
                "id": "c1", "name": "predict_protein_properties", "args": {"sequence": "MKLVTV"},
            }]),
            AIMessage(content="蛋白长度 6,分子量 ~702 Da。"),
        ])
    return _create(s.llm_provider, s.llm_model, s.llm_api_key, s.llm_base_url)
