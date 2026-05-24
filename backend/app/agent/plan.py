from pydantic import BaseModel, Field


class PlanStep(BaseModel):
    description: str = Field(description="一步要做什么,用动宾结构,中文,≤30 字")
    tool_hint: str | None = Field(
        default=None,
        description="可能调用的工具名,如 'predict_protein_structure'",
    )


class Plan(BaseModel):
    rationale: str = Field(description="为什么需要分步执行(1-2 句中文)")
    steps: list[PlanStep] = Field(
        default_factory=list,
        description="执行步骤,2-5 步;如果任务足够简单(单一工具调用或纯聊天),返回空列表",
    )
