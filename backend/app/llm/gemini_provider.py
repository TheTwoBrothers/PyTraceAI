from langchain_google_genai import ChatGoogleGenerativeAI

from .base import LLMProvider
from .config import GeminiConfig
from ..schemas.analysis import DiagnosisResult


class GeminiLangChainProvider(LLMProvider):

    def __init__(self, config, structured_model=None):
        self.config = config

        if structured_model is not None:
            self.structured_model = structured_model
        else:
            llm = ChatGoogleGenerativeAI(
                model=config.model,
                api_key=config.api_key,
                timeout=config.timeout_seconds,
                max_retries=2
            )

            self.structured_model = llm.with_structured_output(
                DiagnosisResult,
                method="json_schema"
            )

    async def generate(self, system_prompt, user_prompt):
        result = await self.structured_model.ainvoke([
            ("system", system_prompt),
            ("human", user_prompt)
        ])

        if isinstance(result, DiagnosisResult):
            diagnosis = result
        else:
            diagnosis = DiagnosisResult.model_validate(result)

        return diagnosis.model_dump_json()