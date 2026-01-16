from pydantic import BaseModel, Field


class LLMAnalyzeRequest(BaseModel):
    name: str = Field(min_length=1)


class LLMAnalyzeResponse(BaseModel):
    name: str
    analysis_markdown: str
    sources: list[str]
    as_of: str

