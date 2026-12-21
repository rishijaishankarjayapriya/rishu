"""Zero-cost real LLM routing over free-tier providers.

Owner rule: selavu ₹0, revenue mattum. This router only ever calls
free-tier models on Gemini / Groq / OpenRouter when the owner has put
that provider's free API key in the backend environment. No key ->
honest local fallback (MockLLMProvider), never a fake "AI" claim and
never a paid call:

* Model allowlist contains only free-tier model ids; a model override
  outside the allowlist is refused, so a stray env var cannot turn
  this into a paid endpoint.
* Every call passes CostGuard.authorize() first (per-user hard cap,
  abuse rate limits, 10%-of-revenue budget kill-switch) with an
  estimated cost of ₹0, and settles at ₹0. Free-tier quota exhaustion
  (HTTP 429) puts that provider in cooldown and falls through to the
  next free provider, then to local -- it never retries into billing.
* Keys are read from env only, never logged, never returned by
  status(). The owner must use a free-tier key with no billing
  attached (see docs/FREE_LLM.md); the allowlist + ₹0 settle keep
  Rishu's own accounting at zero either way.
"""
from __future__ import annotations

import os
import time
import urllib.error
from dataclasses import dataclass, field
from typing import Any, Callable

from .cost_guard import CostGuard
from .models import Message
from .providers import LLMProvider, MockLLMProvider, OpenAICompatibleProvider, ProviderConfig
from .subscriptions import Plan


@dataclass(frozen=True)
class FreeProviderSpec:
    id: str
    label: str
    base_url: str
    default_model: str
    api_key_env: str
    model_env: str
    free_models: tuple[str, ...]  # allowlist: free-tier ids only
    signup_url: str


FREE_PROVIDERS: tuple[FreeProviderSpec, ...] = (
    FreeProviderSpec(
        id="gemini", label="Google Gemini (free tier)",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        default_model="gemini-2.5-flash-lite",
        api_key_env="GEMINI_API_KEY", model_env="RISHU_GEMINI_MODEL",
        free_models=("gemini-2.5-flash-lite", "gemini-2.5-flash",
                     "gemini-2.0-flash-lite", "gemini-2.0-flash"),
        signup_url="https://aistudio.google.com/apikey"),
    FreeProviderSpec(
        id="groq", label="Groq (free tier)",
        base_url="https://api.groq.com/openai/v1",
        default_model="llama-3.1-8b-instant",
        api_key_env="GROQ_API_KEY", model_env="RISHU_GROQ_MODEL",
        free_models=("llama-3.1-8b-instant", "llama-3.3-70b-versatile",
                     "gemma2-9b-it"),
        signup_url="https://console.groq.com/keys"),
    FreeProviderSpec(
        id="openrouter", label="OpenRouter (free models)",
        base_url="https://openrouter.ai/api/v1",
        default_model="meta-llama/llama-3.3-70b-instruct:free",
        api_key_env="OPENROUTER_API_KEY", model_env="RISHU_OPENROUTER_MODEL",
        free_models=("meta-llama/llama-3.3-70b-instruct:free",
                     "google/gemini-2.0-flash-exp:free",
                     "deepseek/deepseek-chat-v3-0324:free"),
        signup_url="https://openrouter.ai/keys"),
)


def spec_by_id(provider_id: str) -> FreeProviderSpec | None:
    return next((s for s in FREE_PROVIDERS if s.id == provider_id), None)


@dataclass
class FreeLLMRouter(LLMProvider):
    """Try configured free providers in order; local fallback always."""

    cost_guard: CostGuard = field(default_factory=CostGuard)
    fallback: LLMProvider = field(default_factory=MockLLMProvider)
    plan: Plan = Plan.FREE
    cooldown_seconds: float = 300.0
    # Injectable for tests: spec -> provider object with .generate().
    provider_factory: Callable[[FreeProviderSpec, str], Any] | None = None
    _cooldown_until: dict[str, float] = field(default_factory=dict)
    _used_this_month: dict[str, int] = field(default_factory=dict)
    last_source: str = "local"

    name = "free-llm-router"

    # -- configuration ------------------------------------------------- #
    def _model_for(self, spec: FreeProviderSpec) -> str | None:
        """Allowlisted model or None (override outside allowlist refused)."""
        override = (os.environ.get(spec.model_env) or "").strip()
        if not override:
            return spec.default_model
        return override if override in spec.free_models else None

    def _selected_specs(self) -> list[FreeProviderSpec]:
        choice = (os.environ.get("RISHU_LLM_PROVIDER") or "auto").strip().lower()
        if choice in ("local", "mock", "offline"):
            return []
        if choice != "auto":
            spec = spec_by_id(choice)
            return [spec] if spec else []
        return list(FREE_PROVIDERS)

    def configured(self) -> list[FreeProviderSpec]:
        return [s for s in self._selected_specs()
                if os.environ.get(s.api_key_env) and self._model_for(s)]

    def status(self) -> dict[str, Any]:
        """Honest state for UI/docs. Never includes keys."""
        rows = []
        for spec in FREE_PROVIDERS:
            has_key = bool(os.environ.get(spec.api_key_env))
            model = self._model_for(spec)
            rows.append({
                "id": spec.id, "label": spec.label,
                "configured": has_key and model is not None,
                "model": model,
                "model_refused": has_key and model is None,
                "cooling_down": time.time() < self._cooldown_until.get(spec.id, 0),
                "signup_url": spec.signup_url,
                "cost_inr": 0,
            })
        return {"router": self.name, "providers": rows,
                "any_configured": any(r["configured"] for r in rows),
                "fallback": "local rule-based replies (₹0)",
                "last_source": self.last_source}

    # -- generation ---------------------------------------------------- #
    def _make_provider(self, spec: FreeProviderSpec, model: str) -> Any:
        if self.provider_factory:
            return self.provider_factory(spec, model)
        return OpenAICompatibleProvider(ProviderConfig(
            base_url=spec.base_url, model=model,
            api_key_env=spec.api_key_env, max_tokens=700,
            timeout_seconds=25.0))

    def generate(self, messages: list[Message],
                 context: dict[str, Any] | None = None) -> str:
        ctx = context or {}
        user_id = str(ctx.get("user_id") or "default")
        plan = ctx.get("plan") if isinstance(ctx.get("plan"), Plan) else self.plan
        used = int(ctx.get("used_this_month",
                           self._used_this_month.get(user_id, 0)))
        specs = [s for s in self.configured()
                 if time.time() >= self._cooldown_until.get(s.id, 0)]
        if specs:
            # ₹0 estimate: free-tier only. Hard cap + rate limits still
            # gate; refusal -> local reply, no call, no charge.
            decision = self.cost_guard.authorize(plan, user_id, used, 0.0)
            if decision.allowed:
                try:
                    for spec in specs:
                        try:
                            text = self._make_provider(
                                spec, self._model_for(spec)).generate(messages, ctx)
                        except urllib.error.HTTPError as exc:
                            if exc.code == 429:  # free quota exhausted
                                self._cooldown_until[spec.id] = (
                                    time.time() + self.cooldown_seconds)
                            continue
                        except Exception:
                            continue
                        if text and text.strip():
                            self.last_source = spec.id
                            self._used_this_month[user_id] = used + 1
                            return text.strip()
                finally:
                    self.cost_guard.settle(0.0, 0.0, user_id)
        self.last_source = "local"
        return self.fallback.generate(messages, ctx)


def default_provider() -> LLMProvider:
    """Router when a free key exists, else plain local provider."""
    router = FreeLLMRouter()
    return router if router.configured() else MockLLMProvider()
