"""
Ollama LLM Client — 3-tier fallback chain for resilient local AI inference.

Fallback order:
  Tier 1 → Primary model   (OLLAMA_MODEL)       on OLLAMA_BASE_URL
  Tier 2 → Fallback model  (OLLAMA_FALLBACK_MODEL) on OLLAMA_BASE_URL
  Tier 3 → Fallback model  (OLLAMA_FALLBACK_MODEL) on OLLAMA_FALLBACK_URL (secondary laptop/server)

If all tiers fail the caller receives a clear exception; each endpoint has its
own rule-based fallback so the UI always shows something meaningful.

Configuration (all in .env):
  OLLAMA_BASE_URL          = http://127.0.0.1:11434   (primary Ollama host)
  OLLAMA_MODEL             = gemma4:latest             (preferred model)
  OLLAMA_FALLBACK_MODEL    = gemma4:e4b                (lighter fallback model)
  OLLAMA_FALLBACK_URL      = http://127.0.0.1:11434   (secondary host, defaults to same)
  OLLAMA_TIMEOUT_SECONDS   = 180.0
  OLLAMA_TEMPERATURE       = 0.2
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Retry / backoff config
# ---------------------------------------------------------------------------
_RETRY_DELAYS = [0, 3, 8]   # seconds between attempts (0 = immediate first try)
_CONNECT_TIMEOUT = 5.0       # fail-fast connection timeout (seconds)


class OllamaClient:
    """
    Async HTTP client for Ollama with a 3-tier model/host fallback chain.

    Call hierarchy:
        chat(prompt)          → returns (text, model_used)
        chat_json(prompt)     → returns parsed dict (best-effort)
        status()              → full diagnostic payload for /ai/ollama-status
        health_check()        → simple bool — used by the frontend badge
    """

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _chat_url(base: str) -> str:
        return f"{base.rstrip('/')}/api/chat"

    @staticmethod
    def _tags_url(base: str) -> str:
        return f"{base.rstrip('/')}/api/tags"

    @staticmethod
    def _build_messages(prompt: str) -> List[Dict[str, str]]:
        return [
            {
                "role": "system",
                "content": (
                    "You are the Core Intelligence System for a small-to-medium enterprise "
                    "business operating system (SME-OS).\n"
                    "Your role is to advise the business owner with professional, data-driven, "
                    "and highly structured guidance.\n"
                    "Focus directly on answering the user's specific question. Only address "
                    "topics and metrics relevant to what is asked.\n"
                    "Always format your response using a structured, professional layout:\n"
                    "- Use sections starting with '###' headers (do not use '#' or '##').\n"
                    "- Present the relevant figures, metrics, or parameters in clean Markdown "
                    "tables (with columns like Metric, Value, Status/Action) for high readability.\n"
                    "- Include a concise, bulleted list of recommended action items directly "
                    "addressing the question.\n"
                    "- Use bold markdown (**text**) to highlight key numbers, thresholds, and metrics.\n"
                    "Do NOT output tables, sections, or recommendations for unrelated business "
                    "areas (e.g. do not show inventory details if the user asked about taxes, "
                    "and vice-versa)."
                ),
            },
            {"role": "user", "content": prompt},
        ]

    @classmethod
    async def _attempt(cls, base_url: str, model: str, prompt: str) -> str:
        """Single attempt: POST to one Ollama host with one model. Raises on failure."""
        payload: Dict[str, Any] = {
            "model": model,
            "messages": cls._build_messages(prompt),
            "stream": False,
            "options": {"temperature": settings.OLLAMA_TEMPERATURE},
        }
        timeout = httpx.Timeout(
            connect=_CONNECT_TIMEOUT,
            read=settings.OLLAMA_TIMEOUT_SECONDS,
            write=30.0,
            pool=5.0,
        )
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(cls._chat_url(base_url), json=payload)
            response.raise_for_status()
            data = response.json()

        message = data.get("message") or {}
        content = message.get("content")
        if isinstance(content, str) and content.strip():
            return content.strip()
        return str(data.get("response", "")).strip()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @classmethod
    async def chat(cls, prompt: str) -> Tuple[str, str]:
        """
        Try models in the fallback chain and return (response_text, model_id_used).

        Chain:
          1. OLLAMA_MODEL        on OLLAMA_BASE_URL          (with 1 retry)
          2. OLLAMA_FALLBACK_MODEL on OLLAMA_BASE_URL        (immediate)
          3. OLLAMA_FALLBACK_MODEL on OLLAMA_FALLBACK_URL   (immediate — secondary host)

        Raises the last exception only if all tiers fail.
        """
        primary_url: str = settings.OLLAMA_BASE_URL
        fallback_url: str = getattr(settings, "OLLAMA_FALLBACK_URL", primary_url)
        primary_model: str = settings.OLLAMA_MODEL
        fallback_model: str = settings.OLLAMA_FALLBACK_MODEL

        # Tier 1 — primary model, primary host (up to 2 attempts)
        for attempt, delay in enumerate(_RETRY_DELAYS[:2]):
            if delay:
                await asyncio.sleep(delay)
            try:
                res = await cls._attempt(primary_url, primary_model, prompt)
                if attempt:
                    logger.info("Tier 1 succeeded on retry %d.", attempt)
                return res, f"{primary_model}@primary"
            except Exception as exc:
                logger.warning(
                    "Tier 1 attempt %d/%d failed (%s: %s).",
                    attempt + 1, 2, type(exc).__name__, exc,
                )

        # Tier 2 — fallback model, same host
        logger.warning(
            "Tier 1 exhausted. Trying Tier 2: model=%s url=%s",
            fallback_model, primary_url,
        )
        try:
            res = await cls._attempt(primary_url, fallback_model, prompt)
            logger.info("Tier 2 (fallback model on primary host) succeeded.")
            return res, f"{fallback_model}@primary-fallback"
        except Exception as exc:
            logger.warning("Tier 2 failed (%s: %s).", type(exc).__name__, exc)

        # Tier 3 — fallback model, secondary Ollama host (different URL or port)
        if fallback_url != primary_url:
            logger.warning(
                "Tier 2 failed. Trying Tier 3: model=%s url=%s",
                fallback_model, fallback_url,
            )
            try:
                res = await cls._attempt(fallback_url, fallback_model, prompt)
                logger.info("Tier 3 (secondary Ollama host) succeeded.")
                return res, f"{fallback_model}@secondary-host"
            except Exception as exc:
                logger.error("Tier 3 also failed (%s: %s).", type(exc).__name__, exc)
                raise
        else:
            # Primary and fallback point to the same host; skip redundant attempt
            raise RuntimeError(
                f"All Ollama tiers failed. Primary model={primary_model}, "
                f"fallback model={fallback_model}, host={primary_url}"
            )

    @classmethod
    async def chat_json(cls, prompt: str) -> Dict[str, Any]:
        """Call chat() and parse JSON from the response. Falls back to {'raw': ...}."""
        raw, model_used = await cls.chat(prompt)
        # Strip markdown code fences if model wrapped the JSON
        clean = raw.strip()
        for fence in ("```json", "```"):
            if clean.startswith(fence):
                clean = clean[len(fence):]
            if clean.endswith("```"):
                clean = clean[:-3]
        clean = clean.strip()
        try:
            data = json.loads(clean)
            if isinstance(data, dict):
                data["model_used"] = model_used
            return data
        except json.JSONDecodeError:
            return {"raw": raw, "model_used": model_used}

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------

    @classmethod
    async def _get_available_models(cls, base_url: str) -> Optional[List[str]]:
        """Return list of model names from an Ollama host, or None if unreachable."""
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=_CONNECT_TIMEOUT, read=10.0, write=5.0, pool=5.0)
            ) as client:
                response = await client.get(cls._tags_url(base_url))
                response.raise_for_status()
                data = response.json()
            return [m["name"] for m in data.get("models", []) if isinstance(m.get("name"), str)]
        except Exception:
            return None

    @staticmethod
    def _model_available(model: str, available: List[str]) -> bool:
        if model in available:
            return True
        if ":" not in model and f"{model}:latest" in available:
            return True
        if model.endswith(":latest") and model[:-7] in available:
            return True
        return False

    @classmethod
    async def status(cls) -> Dict[str, Any]:
        """
        Full diagnostic payload consumed by GET /ai/ollama-status.

        Returns per-host and per-model availability so the frontend badge
        can show exactly which tier is active.
        """
        primary_url: str = settings.OLLAMA_BASE_URL
        fallback_url: str = getattr(settings, "OLLAMA_FALLBACK_URL", primary_url)
        primary_model: str = settings.OLLAMA_MODEL
        fallback_model: str = settings.OLLAMA_FALLBACK_MODEL

        # Query both hosts concurrently
        primary_models, fallback_models = await asyncio.gather(
            cls._get_available_models(primary_url),
            cls._get_available_models(fallback_url) if fallback_url != primary_url else asyncio.coroutine(lambda: None)(),
        )

        primary_online = primary_models is not None
        fallback_host_online = (fallback_models is not None) if fallback_url != primary_url else primary_online
        fallback_models_list = fallback_models if fallback_url != primary_url else primary_models

        def tier_status(host_online: bool, models: Optional[List[str]], model: str) -> Dict[str, Any]:
            if not host_online:
                return {"online": False, "model_available": False}
            avail = models or []
            return {"online": True, "model_available": cls._model_available(model, avail)}

        tier1 = tier_status(primary_online, primary_models, primary_model)
        tier2 = tier_status(primary_online, primary_models, fallback_model)
        tier3 = tier_status(fallback_host_online, fallback_models_list, fallback_model)

        # Determine the effective active tier label
        if tier1["online"] and tier1["model_available"]:
            active_tier = "tier1"
            active_label = f"{primary_model} (primary)"
        elif tier2["online"] and tier2["model_available"]:
            active_tier = "tier2"
            active_label = f"{fallback_model} (local fallback)"
        elif tier3["online"] and tier3["model_available"]:
            active_tier = "tier3"
            active_label = f"{fallback_model} (secondary host)"
        else:
            active_tier = "offline"
            active_label = "All LLM tiers offline — rule-based fallback active"

        return {
            "active_tier": active_tier,
            "active_model": active_label,
            "primary": {
                "url": primary_url,
                "model": primary_model,
                **tier1,
                "available_models": primary_models or [],
            },
            "fallback_local": {
                "url": primary_url,
                "model": fallback_model,
                **tier2,
            },
            "fallback_secondary": {
                "url": fallback_url,
                "model": fallback_model,
                "same_host_as_primary": fallback_url == primary_url,
                **tier3,
            },
        }

    @classmethod
    async def health_check(cls) -> Dict[str, Any]:
        """Lightweight check: is any Ollama tier reachable? Used by the frontend badge."""
        primary_url: str = settings.OLLAMA_BASE_URL
        models = await cls._get_available_models(primary_url)
        if models is None:
            fallback_url: str = getattr(settings, "OLLAMA_FALLBACK_URL", primary_url)
            if fallback_url != primary_url:
                models = await cls._get_available_models(fallback_url)
        online = models is not None
        return {
            "online": online,
            "models_loaded": len(models) if models else 0,
        }
