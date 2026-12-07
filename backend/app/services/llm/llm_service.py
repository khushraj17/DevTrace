
import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from app.schemas.llm import RAGAnswer, LLMResult, LLMUsage


class LLMServiceError(Exception):
    """Raised when an LLM request fails or returns invalid data."""


class LLMService:

    def __init__(
        self,
        model: str | None = None,
        timeout: float = 30.0,
        max_retries: int = 2,
    ):
        load_dotenv()

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY is missing.")

        self.model = model or os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-120b",
        )

        self.llm = ChatGroq(
            model=self.model,
            api_key=api_key,
            temperature=0,
            timeout=timeout,
            max_retries=max_retries,
        )

        self.structured_llm = self.llm.with_structured_output(
            RAGAnswer,
            method="json_schema",
            include_raw=True,
        )

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """
                Format your answers using Markdown.

                    Rules:
                    - Use clear headings and subheadings.
                    - Use bullet points for explanations.
                    - Use numbered lists for sequential workflows.
                    - Use tables when comparing multiple components.
                    - Use inline code for filenames, functions, classes and variables.
                    - Use fenced code blocks for code examples.
                    - Keep paragraphs short and readable.
                    - Include source references such as [SRC-1] inline
                    next to the claims they support.
                    - End with a Sources section listing the referenced
                    source IDs and their file paths and line ranges.
                    - Do not invent source references.
                """
            ),
            (
                "human",
                """
                User question:
                {question}

                Available source IDs:
                {source_ids}

                Repository context:
                <repository_context>
                {context}
                </repository_context>
                """
            ),
        ])

        self.chain = self.prompt | self.structured_llm

    def generate(
        self,
        question: str,
        context: str,
        allowed_source_ids: list[str],
    ) -> LLMResult:

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty.")

        if not isinstance(context, str) or not context.strip():
            raise ValueError("Context cannot be empty.")

        if not allowed_source_ids:
            raise ValueError("At least one source ID is required.")

        if len(set(allowed_source_ids)) != len(allowed_source_ids):
            raise ValueError("Source IDs must be unique.")

        try:
            result = self.chain.invoke({
                "question": question.strip(),
                "context": context,
                "source_ids": ", ".join(allowed_source_ids),
            })

            raw = result.get("raw")
            answer = result.get("parsed")
            parsing_error = result.get("parsing_error")

            if parsing_error is not None:
                raise LLMServiceError(
                    "The model returned invalid structured output."
                )

            if not isinstance(answer, RAGAnswer):
                raise LLMServiceError(
                    "The model did not return a valid RAGAnswer."
                )

            unknown_sources = (
                set(answer.citations) - set(allowed_source_ids)
            )

            if unknown_sources:
                raise LLMServiceError(
                    f"Model returned unknown source IDs: {unknown_sources}"
                )

            if answer.insufficient_evidence and answer.citations:
                raise LLMServiceError(
                    "An insufficient-evidence answer must not contain citations."
                )

            usage_data = raw.usage_metadata if raw else {}

            usage = LLMUsage(
                prompt_tokens=usage_data.get("input_tokens", 0),
                completion_tokens=usage_data.get("output_tokens", 0),
                total_tokens=usage_data.get("total_tokens", 0),
            )

            model_name = (
                raw.response_metadata.get("model_name", self.model)
                if raw else self.model
            )

            return LLMResult(
                answer=answer,
                model=model_name,
                usage=usage,
            )

        except LLMServiceError:
            raise

        except Exception as exc:
            raise LLMServiceError(
                "LangChain LLM request failed."
            ) from exc
