"""LLM calls made by the backend. The only module that knows which AI provider is used."""

import anthropic
from dataclasses import dataclass
from dotenv import load_dotenv

from backend.tools import TOOLS, ToolError, run_tool


class LLMError(Exception):
    """Raised when the AI provider fails, whatever provider it is."""


# Model settings
DEFAULT_MODEL = "claude-opus-5-5"
LANGUAGE_PROMPTS = {
    "es": "Always answer in Spanish.",
    "en": "Always answer in English."
}
# Added to the system prompt when the reply will be spoken
VOICE_PROMPT = (
    "Your reply will be read aloud by a text-to-speech engine, so write it to be heard, not read. "
    "Answer in 1 to 3 short sentences of plain conversational text: no markdown, lists, tables, "
    "code, URLs or emojis. If the question needs a longer answer, give the key point and offer "
    "to go into more detail."
)
MAX_TOKENS = 16000
MAX_TOOL_ROUNDS = 5  # Safety limit: AI calls in a row for one question

# Tools in the provider's format. Built once, the registry doesn't change at runtime
TOOL_DEFINITIONS = [
    {"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in TOOLS.values()
]


load_dotenv()  # Reads ANTHROPIC_API_KEY from .env
client = anthropic.Anthropic()


@dataclass
class LLMOptions:
    """What the LLM call needs from the user's settings."""
    language: str = "es"
    persona: str | None = None
    model: str | None = None


def generate_answer(history, question, voice=False, image=None, options: LLMOptions | None = None):
    """Send the history plus the new question to the AI and return the whole answer text."""
    return "".join(stream_answer(history, question, voice, image, options))


def stream_answer(history, question, voice=False, image=None, options: LLMOptions | None = None):
    """Yield the answer text as it is generated, running the tools the AI asks for in between."""
    options = options or LLMOptions()
    system_prompt = _system_prompt(voice, options.language, options.persona)
    messages = history + [_user_message(question, image)]  # New list: history is not modified

    try:
        for round_number in range(MAX_TOOL_ROUNDS):
            last_round = round_number == MAX_TOOL_ROUNDS - 1
            with client.messages.stream(
                model=options.model or DEFAULT_MODEL,
                max_tokens=MAX_TOKENS,
                system=system_prompt,
                tools=TOOL_DEFINITIONS,
                tool_choice={"type": "none"} if last_round else {"type": "auto"},
                messages=messages,
            ) as stream:
                yield from stream.text_stream
                response = stream.get_final_message()

            if response.stop_reason != "tool_use":
                return  # The AI finished its answer

            # Keep the AI's turn exactly as it came (tool calls and thinking), then answer each call
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": _run_tool_calls(response.content)})
    except anthropic.APIError as e:
        raise LLMError(str(e)) from e


def _system_prompt(voice, language, persona):
    """Build the system prompt, adding the spoken-answer rules when voice is True."""
    system_prompt = LANGUAGE_PROMPTS.get(language, LANGUAGE_PROMPTS["es"])
    if persona:
        system_prompt += "\n" + persona
    if voice:
        system_prompt += "\n" + VOICE_PROMPT
    return system_prompt


def _user_message(question, image=None):
    """Build the new user message, with the screenshot before the text if there is one."""
    content = [{"type": "text", "text": question}]
    if image: content.insert(0, {
        "type": "image",
        "source": {"type": "base64", "media_type": "image/png", "data": image},
    })
    return {"role": "user", "content": content}


def _run_tool_calls(content):
    """Run every tool the AI asked for and return the results, all in one list."""
    results = []
    for block in content:
        if block.type != "tool_use":
            continue
        try:
            output, is_error = run_tool(block.name, block.input), False
        except ToolError as e:
            output, is_error = str(e), True
        results.append({"type": "tool_result", "tool_use_id": block.id, "content": output, "is_error": is_error})
    return results
