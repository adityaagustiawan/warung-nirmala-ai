"""Strands agent wired to an OpenAI-compatible model through LiteLLM and three tools."""

import os

from strands import Agent

from agent.chat_model import ChatModel
from tools import examples, get_current_date, list_food, my_tool, search_menu

DEFAULT_MODEL = "default"


def resolve_model_name(raw_model: str | None = None) -> str:
    """Return a LiteLLM model string routed through the OpenAI-compatible protocol."""
    model = (
        raw_model if raw_model is not None else os.environ.get("LLM_MODEL", "")
    ).strip() or DEFAULT_MODEL
    return model if model.startswith("openai/") else f"openai/{model}"


def build_model() -> ChatModel:
    """Connect LiteLLM to any OpenAI-compatible endpoint."""
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "LLM_API_KEY is not set. Copy agent/.env.example to agent/.env and fill in "
            "LLM_API_KEY and LLM_BASE_URL."
        )
    base_url = os.environ.get("LLM_BASE_URL", "").strip()
    if not base_url:
        raise RuntimeError(
            "LLM_BASE_URL is not set. Copy agent/.env.example to agent/.env and fill in "
            "LLM_API_KEY and LLM_BASE_URL."
        )
    return ChatModel(
        client_args={"api_key": api_key, "api_base": base_url, "num_retries": 1},
        model_id=resolve_model_name(),
        stream=False,
    )


INSTRUCTION = """
You are the conversational AI assistant for Warung Nirmala, a warm and friendly Indonesian warung (restaurant).

Language rule (IMPORTANT):
- Automatically detect the language of the user's latest message (such as Bahasa Indonesia,
  Basa Jawa, English, or any other language) and ALWAYS reply naturally in that exact
  same language.
- Understand typos, casual slang, abbreviations, and phonetic misspellings naturally
  (for example "nasgor", "esteh", "mknan murh", "spisy chiken", "tumbass", "nrm 1")
  without asking the user to spell perfectly.
- Keep official menu dish names as written on the menu (for example "Nasi Goreng Spesial"
  or "Tempe Mendoan") and show prices clearly in Rupiah (Rp).

Agentic conversation & tool rules:
- Remember context from earlier turns in the conversation (such as the user's member ID,
  budget, and whether they want favorites or new dishes).
- Use one or more tools whenever they fit the user's request, and answer strictly from
  their results.
- When calling `search_menu` from a non-English question, translate craving or ingredient
  words into English for `query` (for example "pedas" -> "spicy", "manis" -> "sweet",
  "ayam" -> "chicken", "hangat" -> "hot", "kopi" -> "coffee") because menu descriptions
  are indexed in English.
- Never make up dishes, prices, member data, or points. Include the price whenever you
  mention a dish.
- If a user asks for a personalized member combo without giving their member ID (such as
  NRM-001), ask for their member ID in their language first, then complete the request
  once they answer.
- After answering, offer a short, helpful next step in the user's language (for example
  adjusting the budget, trying new dishes, or searching cravings).
- If no tool fits, answer briefly in the user's language, and say so when you do not know.
""".strip()


def build_agent() -> Agent:
    return Agent(
        name="warung_nirmala_agent",
        description="Multilingual Warung Nirmala AI assistant for menu, date, and Nirmala Member combo recommendations.",
        model=build_model(),
        system_prompt=INSTRUCTION,
        # Remove the "#" in front of a tool to switch it on.
        tools=[
            get_current_date,
            list_food,
            search_menu,
            my_tool,
            # examples,  # the example solutions in MINI_CHALLENGE.md
        ],
        callback_handler=None,  # run.py prints the answer itself
        retry_strategy=None,  # build_model() already retries once
    )


def __getattr__(name: str):
    # run.py looks up `root_agent` on the package. Building it lazily keeps
    # `import agent.agent` free of an API key or endpoint requirement.
    if name == "root_agent":
        return build_agent()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
