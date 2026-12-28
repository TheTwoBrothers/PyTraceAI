import asyncio

from app.llm import GeminiConfig, GeminiLangChainProvider
from app.schemas.analysis import DiagnosisResult
from app.services.prompt_builder import (
    SYSTEM_PROMPT,
    build_user_prompt
)


report = {
    "execution_environment": "main_thread",
    "error": {
        "error_type": "ZeroDivisionError",
        "error_message": "division by zero",
        "stack_frames": [],
        "full_traceback": "ZeroDivisionError: division by zero"
    }
}


async def main():
    config = GeminiConfig.from_env()
    provider = GeminiLangChainProvider(config)

    try:
        print("Sending request to Gemini...")

        response = await provider.generate(
            SYSTEM_PROMPT,
            build_user_prompt(report)
        )

        diagnosis = DiagnosisResult.model_validate_json(response)

        print("\nGemini diagnosis successful!")
        print("Root cause:", diagnosis.root_cause)
        print("Explanation:", diagnosis.explanation)
        print("Suggested fix:", diagnosis.suggested_fix)
        print("Confidence:", diagnosis.confidence)

    finally:
        await provider.aclose()


asyncio.run(main())