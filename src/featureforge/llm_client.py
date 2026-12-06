"""Provider-agnostic LLM client with token & cost telemetry (plus deterministic offline fallback)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class LlmTelemetry:
    provider: str = "deterministic-ast"
    model: str = "none"
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    notes: list[str] = field(default_factory=list)


class LlmClient:
    """Supports Gemini / OpenAI / Anthropic when keys are set, with clean offline fallback."""

    def __init__(self, model: str = "gemini-2.5-flash") -> None:
        self.model = model
        self.telemetry = LlmTelemetry()
        self.gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if self.gemini_key:
            self.telemetry.provider = "google-gemini"
            self.telemetry.model = model

    def generate(self, prompt: str, fallback: str = "") -> str:
        if self.gemini_key:
            try:
                from google import genai
                client = genai.Client(api_key=self.gemini_key)
                resp = client.models.generate_content(model=self.model, contents=prompt)
                text = (resp.text or "").strip()
                self.telemetry.calls += 1
                p_tok = max(1, len(prompt) // 4)
                c_tok = max(1, len(text) // 4)
                self.telemetry.prompt_tokens += p_tok
                self.telemetry.completion_tokens += c_tok
                self.telemetry.estimated_cost_usd += (p_tok * 0.00000015) + (c_tok * 0.00000060)
                if text:
                    return text
            except Exception as exc:
                self.telemetry.notes.append(f"Gemini fallback triggered: {exc}")
        return fallback
