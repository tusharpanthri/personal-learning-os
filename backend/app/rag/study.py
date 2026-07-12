"""Generates study aids (summary, quiz) from a document's full text.

Unlike the chat RAG flow (rag/chain.py, rag/retrieval.py), study-aid
generation doesn't do similarity retrieval — it feeds the whole document
(truncated if needed) to the LLM and asks for structured JSON back, since
the goal is to cover the document as a whole rather than answer one question.
"""

import json
import re
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel

MAX_CONTEXT_CHARS = 12000  # keeps prompts within free-tier context/rate limits

SUMMARY_PROMPT = """You are a study assistant. Read the material below (titled "{title}") and \
produce a concise study summary.

Respond with ONLY valid JSON, no markdown fences, matching exactly:
{{"summary": "<3-6 sentence overview>", "key_points": ["<point 1>", "<point 2>", ...]}}

Material:
{content}
"""

QUIZ_PROMPT = """You are a study assistant. Read the material below (titled "{title}") and write \
{count} multiple-choice quiz questions that test understanding of it.

Respond with ONLY valid JSON, no markdown fences, matching exactly:
{{"questions": [{{"question": "...", "choices": ["...", "...", "...", "..."], \
"correct_index": 0, "explanation": "..."}}, ...]}}

Each question must have exactly 4 choices and correct_index must be a 0-based index into choices.

Material:
{content}
"""


def _parse_json_response(text: str) -> dict[str, Any]:
    """Extract and parse the JSON object embedded in an LLM response.

    Despite the prompts asking for "ONLY valid JSON, no markdown fences",
    models don't always comply (e.g. they may wrap the JSON in a ```json
    fence or add a leading sentence). Rather than requiring an exact match,
    this greedily grabs the outermost `{...}` span and parses that, which is
    tolerant of that kind of incidental wrapping.

    Raises:
        ValueError: If no `{...}` span is found in `text`.
        json.JSONDecodeError: If the extracted span isn't valid JSON.
    """
    match = re.search(r"\{.*\}", text.strip(), re.DOTALL)
    if not match:
        raise ValueError("Model did not return parseable JSON")
    return json.loads(match.group(0))


def _truncate(content: str) -> str:
    """Cap `content` at `MAX_CONTEXT_CHARS`, appending a marker if it was cut."""
    return content if len(content) <= MAX_CONTEXT_CHARS else content[:MAX_CONTEXT_CHARS] + "\n...[truncated]"


def generate_summary(chat_model: BaseChatModel, title: str, content: str) -> dict[str, Any]:
    """Ask the LLM for a study summary of `content` and parse its JSON reply.

    Args:
        chat_model: A LangChain chat model (see llm/factory.py).
        title: Document title, interpolated into the prompt for context.
        content: Full document text (truncated internally if too long).

    Returns:
        A dict shaped like `{"summary": str, "key_points": list[str]}` (not
        validated against a schema — see schemas.QuizQuestion's docstring
        for the analogous caveat on the quiz side).

    Raises:
        ValueError: If the model's response doesn't contain a JSON object.
        json.JSONDecodeError: If the extracted JSON is malformed.
    """
    prompt = SUMMARY_PROMPT.format(title=title, content=_truncate(content))
    response = chat_model.invoke(prompt)
    return _parse_json_response(response.content)


def generate_quiz(chat_model: BaseChatModel, title: str, content: str, question_count: int) -> dict[str, Any]:
    """Ask the LLM for a multiple-choice quiz on `content` and parse its JSON reply.

    Args:
        chat_model: A LangChain chat model (see llm/factory.py).
        title: Document title, interpolated into the prompt for context.
        content: Full document text (truncated internally if too long).
        question_count: Requested number of questions (the model is asked
            for exactly this many, but the count isn't enforced afterward).

    Returns:
        A dict shaped like `{"questions": [{"question": str, "choices":
        list[str], "correct_index": int, "explanation": str}, ...]}`.

    Raises:
        ValueError: If the model's response doesn't contain a JSON object.
        json.JSONDecodeError: If the extracted JSON is malformed.
    """
    prompt = QUIZ_PROMPT.format(title=title, content=_truncate(content), count=question_count)
    response = chat_model.invoke(prompt)
    return _parse_json_response(response.content)
