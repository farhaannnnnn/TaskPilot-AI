from typing import Optional
import httpx

from app.config import Settings, get_settings


class OllamaConnectionError(Exception):
    """Raised when the local Ollama service cannot be reached or times out."""


class OllamaModelError(Exception):
    """Raised when Ollama returns an error response or unusable payload."""


class OllamaService:
    """Thin HTTP client wrapper for interacting with the local Ollama server."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.base_url = self.settings.ollama_base_url.rstrip("/")
        self.model = self.settings.ollama_model
        self.timeout = self.settings.ollama_timeout_seconds

    def check_health(self) -> tuple[bool, bool, Optional[str]]:
        """Check whether Ollama is reachable and the configured model is installed."""
        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            return False, False, f"Cannot reach Ollama at {self.base_url}: {exc}"
        except ValueError as exc:
            return False, False, f"Invalid JSON from Ollama /api/tags: {exc}"

        models = data.get("models", [])
        target = self.model.lower()
        model_names = [
            str(entry.get("name", "")).lower()
            for entry in models
            if isinstance(entry, dict)
        ]
        # Accept exact tag match (e.g. "qwen2.5:3b") or implicit ":latest"
        is_available = any(
            name == target or name == f"{target}:latest"
            for name in model_names
        )
        detail = (
            None
            if is_available
            else f"Model '{self.model}' was not found in local Ollama models."
        )
        return True, is_available, detail

    def chat_json(self, system_prompt: str, user_prompt: str) -> str:
        """Send a chat completion request to Ollama requesting JSON output."""
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "keep_alive": "10m",
            "options": {
                "temperature": 0.1,
                "num_predict": 1024,
            },
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            raise OllamaConnectionError(
                f"Ollama request timed out after {self.timeout}s."
            ) from exc
        except httpx.ConnectError as exc:
            raise OllamaConnectionError(
                f"Unable to connect to Ollama at {self.base_url}. Ensure Ollama is running."
            ) from exc
        except httpx.HTTPStatusError as exc:
            body_preview = exc.response.text[:300]
            raise OllamaModelError(
                f"Ollama returned HTTP {exc.response.status_code}: {body_preview}"
            ) from exc
        except httpx.HTTPError as exc:
            raise OllamaConnectionError(
                f"HTTP error while communicating with Ollama: {exc}"
            ) from exc
        except ValueError as exc:
            raise OllamaModelError(
                f"Ollama returned non-JSON HTTP payload: {exc}"
            ) from exc

        message_obj = data.get("message")
        if not isinstance(message_obj, dict) or not message_obj.get("content"):
            raise OllamaModelError("Ollama response did not include message content.")

        return str(message_obj["content"])
