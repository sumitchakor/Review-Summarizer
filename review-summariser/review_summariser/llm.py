"""Optional LLM drafting. Uses only the Python standard library.

Works with any OpenAI-compatible chat completions endpoint (Gemini, Groq, OpenAI,
or Ollama running locally), configured with environment variables:

    LLM_BASE_URL   e.g. https://generativelanguage.googleapis.com/v1beta/openai
    LLM_API_KEY    your key (any text for Ollama). Never commit it.
    LLM_MODEL      a chat model your provider lists

The prompt is in prompts/reply_prompt.md. Every LLM draft goes through the same
checks as a template draft (guardrails.py); a draft that fails is replaced by the
template draft and flagged, and every draft still needs human approval.
"""

import json
import os
import urllib.error
import urllib.request

from .themes import label

PROMPT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prompts", "reply_prompt.md")


class LLMError(Exception):
    pass


def build_prompt(review_text, rating, praise, complaints, signature):
    with open(PROMPT_FILE, encoding="utf-8") as fh:
        template = fh.read()
    return (template
            .replace("{rating}", str(rating))
            .replace("{praise}", ", ".join(label(t) for t in praise) or "none")
            .replace("{complaints}", ", ".join(label(t) for t in complaints) or "none")
            .replace("{signature}", signature)
            .replace("{review}", review_text))


class OpenAICompatibleLLM:
    def __init__(self, base_url=None, api_key=None, model=None, timeout=60):
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.environ.get("LLM_API_KEY", "")
        self.model = model or os.environ.get("LLM_MODEL", "")
        self.timeout = timeout
        missing = [n for n, v in (("LLM_BASE_URL", self.base_url), ("LLM_API_KEY", self.api_key),
                                  ("LLM_MODEL", self.model)) if not v]
        if missing:
            raise LLMError("missing environment variable(s): " + ", ".join(missing))

    def complete(self, prompt):
        body = json.dumps({"model": self.model, "temperature": 0.3,
                           "messages": [{"role": "user", "content": prompt}]}).encode("utf-8")
        req = urllib.request.Request(self.base_url + "/chat/completions", data=body, method="POST",
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer " + self.api_key})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as exc:
            raise LLMError(f"HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LLMError(f"connection failed: {exc}") from exc
        except (KeyError, IndexError, ValueError, AttributeError) as exc:
            raise LLMError("unexpected response format") from exc
