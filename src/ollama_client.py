"""Local model connection for UniCare AI. Uses only the Python standard library."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL = "http://127.0.0.1:11434/api/generate"
MODEL = "gemma3:1b"


def generate(prompt: str) -> str:
    """Send a prompt to the local Ollama server and return the completed answer."""
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,  # Receive the full answer in one JSON object.
        "options": {"num_ctx": 2048, "num_predict": 180, "temperature": 0.2},
    }
    request = Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=180) as reply:
            result = json.load(reply)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama HTTP {exc.code}: {detail}") from exc
    except TimeoutError as exc:
        raise RuntimeError("Ollama took over 180 seconds. Check available RAM and retry.") from exc
    except URLError as exc:
        raise RuntimeError("Cannot reach local Ollama. Open Ollama and run 'ollama list'.") from exc
    except ValueError as exc:
        raise RuntimeError("Ollama returned invalid JSON.") from exc

    if not isinstance(result, dict) or not result.get("done"):
        raise RuntimeError("Ollama did not finish the request.")
    answer = result.get("response")
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("Ollama returned an empty answer.")
    return answer.strip()


if __name__ == "__main__":
    # This checks Python-to-Ollama communication before adding document retrieval.
    question = "I have exams next week. Give me three short study planning tips."
    print("Model:", MODEL)
    print("Question:", question)
    print("Waiting for local Ollama...")
    try:
        answer = generate(question)
    except RuntimeError as error:
        raise SystemExit(f"Error: {error}") from error
    print("Answer:", answer)
