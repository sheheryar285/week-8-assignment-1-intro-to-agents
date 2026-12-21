from dotenv import load_dotenv
from google import genai
from google.genai import types

from agent.prompt import SYSTEM_PROMPT

MODEL = "gemini-3.5-flash-lite"

load_dotenv(".env")  # puts GEMINI_API_KEY in the environment
client = genai.Client(  # reads the key from there
    http_options=types.HttpOptions(
        timeout=60_000,  # give up after 60 seconds (this is in milliseconds)
        retry_options=types.HttpRetryOptions(attempts=2),  # one try, one retry
    )
)


class ModelBusyError(Exception):
    """The model is overloaded, rate limited, or took too long to answer."""


def is_busy(error: Exception) -> bool:
    if not hasattr(error, "status_code"):
        return False  # not an error from the Gemini API
    status = error.status_code  # None means we got no answer at all
    return status is None or status == 429 or status >= 500


def run_agent(user_message: str) -> str:
    try:
        response = client.interactions.create(
            model=MODEL,
            system_instruction=SYSTEM_PROMPT,
            input=user_message,
            generation_config={"max_output_tokens": 16000},
            store=False,
        )
    except Exception as error:
        if is_busy(error):
            print(f"[model unavailable: {error}]", flush=True)
            raise ModelBusyError from error
        raise

    usage = response.usage
    print(
        f"[{response.status}, {usage.total_input_tokens} in, "
        f"{usage.total_thought_tokens} thinking, "
        f"{usage.total_output_tokens} out]",
        flush=True,
    )

    return response.output_text or ""
