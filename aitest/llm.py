"""Client LLM multi-fournisseur avec cache déterministe et journal de prompts.

Fournisseurs pris en charge (sans SDK, simple HTTP) :
  anthropic, openai, gemini, ollama, openai_compat (Groq, Mistral, OpenRouter, LM Studio...)
et ``replay`` qui ne fait que relire le cache (démo hors ligne / CI).

Chaque appel est consigné dans le journal de prompts (JSONL) : étape, parcours,
version du prompt, tokens, latence, coût estimé, extrait de la réponse.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from . import ROOT

CACHE_DIR = ROOT / "cache" / "llm"

DEFAULT_KEYS = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY",
                "gemini": "GEMINI_API_KEY", "openai_compat": "LLM_API_KEY"}


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResponse:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_s: float = 0.0
    cached: bool = False
    cache_key: str = ""


@dataclass
class LLMClient:
    cfg: dict
    journal_path: Path | None = None
    stats: list = field(default_factory=list)

    # ------------------------------------------------------------------ public
    def complete(self, system: str, user: str, *, step: str, journey: str = "",
                 prompt_id: str = "", attempt: int = 0) -> LLMResponse:
        c = self.cfg["llm"]
        key = self._cache_key(c["model"], c["temperature"], system, user)
        mode = "replay" if c["provider"] == "replay" else c.get("cache_mode", "cached")
        resp = self._from_cache(key) if mode in ("cached", "replay") else None
        if resp is None:
            if mode == "replay":
                raise LLMError(
                    f"Réponse absente du cache ({key[:12]}…) pour {step}/{journey}. "
                    "Le mode replay ne rejoue que les prompts déjà enregistrés : configurez un "
                    "vrai fournisseur (llm.provider) pour générer de nouvelles réponses.")
            t0 = time.perf_counter()
            if c["provider"] == "manual":
                text = self._manual(key, system, user, step, journey)
                tin, tout = estimate_tokens(system + user), estimate_tokens(text)
            else:
                text, tin, tout = self._call(system, user)
            resp = LLMResponse(text, tin, tout, time.perf_counter() - t0, False, key)
            self._to_cache(key, system, user, resp)
        self._journal(step, journey, prompt_id, attempt, system, user, resp)
        return resp

    # ------------------------------------------------------------------ mode manuel
    def _manual(self, key, system, user, step, journey) -> str:
        """Mode sans clé API : le prompt est écrit dans cache/pending/, la réponse y est déposée à la main
        (copier-coller depuis n'importe quelle interface de chat), puis on relance la commande."""
        pend = CACHE_DIR.parent / "pending"
        resp_file = pend / f"{key[:16]}.response.txt"
        if resp_file.exists():
            text = resp_file.read_text(encoding="utf-8")
            resp_file.unlink()
            (pend / f"{key[:16]}.prompt.md").unlink(missing_ok=True)
            return text
        pend.mkdir(parents=True, exist_ok=True)
        (pend / f"{key[:16]}.prompt.md").write_text(
            f"<!-- {step} {journey} -->\n# SYSTEM\n\n{system}\n\n# USER\n\n{user}\n", encoding="utf-8")
        raise LLMError(f"Prompt en attente : cache/pending/{key[:16]}.prompt.md -> déposez la réponse dans "
                       f"cache/pending/{key[:16]}.response.txt puis relancez.")

    # ------------------------------------------------------------------ cache
    @staticmethod
    def _cache_key(model, temperature, system, user) -> str:
        h = hashlib.sha256()
        for part in (model, str(temperature), system, user):
            h.update(part.encode("utf-8"))
            h.update(b"\x00")
        return h.hexdigest()

    def _from_cache(self, key: str) -> LLMResponse | None:
        f = CACHE_DIR / f"{key}.json"
        if not f.exists():
            return None
        d = json.loads(f.read_text(encoding="utf-8"))
        return LLMResponse(d["response"], d.get("input_tokens", 0), d.get("output_tokens", 0),
                           d.get("latency_s", 0.0), True, key)

    def _to_cache(self, key, system, user, resp: LLMResponse) -> None:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        (CACHE_DIR / f"{key}.json").write_text(json.dumps({
            "model": self.cfg["llm"]["model"], "provider": self.cfg["llm"]["provider"],
            "system": system, "user": user, "response": resp.text,
            "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
            "latency_s": round(resp.latency_s, 3),
        }, ensure_ascii=False, indent=1), encoding="utf-8")

    # ------------------------------------------------------------------ journal
    def _journal(self, step, journey, prompt_id, attempt, system, user, resp: LLMResponse):
        price = self.cfg.get("pricing", {}).get(self.cfg["llm"]["model"]) \
            or self.cfg.get("pricing", {}).get("default", {"input": 0, "output": 0})
        cost = resp.input_tokens / 1e6 * price["input"] + resp.output_tokens / 1e6 * price["output"]
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "step": step, "journey": journey,
            "prompt_id": prompt_id, "attempt": attempt, "provider": self.cfg["llm"]["provider"],
            "model": self.cfg["llm"]["model"], "cached": resp.cached, "cache_key": resp.cache_key,
            "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
            "latency_s": round(resp.latency_s, 2), "cost_usd": round(cost, 5),
            "system_prompt": system, "user_prompt": user, "response": resp.text,
        }
        self.stats.append(entry)
        if self.journal_path:
            self.journal_path.parent.mkdir(parents=True, exist_ok=True)
            with self.journal_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # ------------------------------------------------------------------ providers
    def _api_key(self, provider: str) -> str:
        env = self.cfg["llm"].get("api_key_env") or DEFAULT_KEYS.get(provider, "")
        key = os.environ.get(env, "") if env else ""
        if not key and provider not in ("ollama",):
            raise LLMError(f"Clé API introuvable : définissez la variable d'environnement {env}.")
        return key

    def _post(self, url: str, payload: dict, headers: dict, max_retries: int = 12) -> dict:
        """POST JSON. Sur 429/503 (limite de débit), attend le délai indiqué puis réessaie."""
        data = json.dumps(payload).encode()
        hdrs = {"Content-Type": "application/json", "Accept": "application/json",
                "User-Agent": "lumen-e2e/1.0", **headers}
        for attempt in range(max_retries + 1):
            req = urllib.request.Request(url, data, method="POST", headers=hdrs)
            try:
                with urllib.request.urlopen(req, timeout=self.cfg["llm"].get("timeout_s", 180)) as r:
                    body = r.read()
                break
            except urllib.error.HTTPError as e:
                text = e.read().decode(errors="replace")
                if e.code in (429, 503) and attempt < max_retries:
                    wait = _retry_delay(text, e.headers.get("Retry-After"))
                    if wait <= 180:  # au-delà (ex. quota journalier), on abandonne proprement
                        print(f"    ⏳ limite de débit atteinte : nouvelle tentative dans {wait:.0f} s", flush=True)
                        time.sleep(wait)
                        continue
                raise LLMError(f"HTTP {e.code} : {text[:500]}") from e
            except urllib.error.URLError as e:
                raise LLMError(f"Connexion impossible à {url} : {e.reason}") from e
        try:
            return json.loads(body)
        except json.JSONDecodeError as e:
            raise LLMError(f"Réponse non JSON de {url} : {body[:300]!r}") from e

    def _call(self, system: str, user: str) -> tuple[str, int, int]:
        c = self.cfg["llm"]
        p, model, temp, mx = c["provider"], c["model"], c["temperature"], c["max_tokens"]
        if p == "anthropic":
            base = c.get("base_url") or "https://api.anthropic.com"
            d = self._post(f"{base}/v1/messages",
                           {"model": model, "max_tokens": mx, "temperature": temp, "system": system,
                            "messages": [{"role": "user", "content": user}]},
                           {"x-api-key": self._api_key(p), "anthropic-version": "2023-06-01"})
            text = "".join(b.get("text", "") for b in d.get("content", []))
            u = d.get("usage", {})
            return text, u.get("input_tokens", 0), u.get("output_tokens", 0)
        if p in ("openai", "openai_compat", "ollama"):
            base = c.get("base_url") or {"openai": "https://api.openai.com/v1",
                                          "ollama": "http://localhost:11434/v1"}.get(p)
            if not base:
                raise LLMError("llm.base_url est requis pour openai_compat.")
            key = self._api_key(p) if p != "ollama" else "ollama"
            d = self._post(f"{base}/chat/completions",
                           {"model": model, "temperature": temp, "max_tokens": mx,
                            "messages": [{"role": "system", "content": system},
                                         {"role": "user", "content": user}]},
                           {"Authorization": f"Bearer {key}"})
            u = d.get("usage", {}) or {}
            return d["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
        if p == "gemini":
            base = c.get("base_url") or "https://generativelanguage.googleapis.com/v1beta"
            d = self._post(f"{base}/models/{model}:generateContent?key={self._api_key(p)}",
                           {"systemInstruction": {"parts": [{"text": system}]},
                            "contents": [{"role": "user", "parts": [{"text": user}]}],
                            "generationConfig": {"temperature": temp, "maxOutputTokens": mx}}, {})
            text = "".join(pt.get("text", "") for pt in d["candidates"][0]["content"]["parts"])
            u = d.get("usageMetadata", {})
            return text, u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0)
        raise LLMError(f"Fournisseur inconnu : {p}")


def _retry_delay(body: str, retry_after: str | None) -> float:
    """Délai d'attente conseillé par le fournisseur (« try again in 9.6s », « 1m30s », Retry-After)."""
    m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", body)
    if m:
        return int(m.group(1) or 0) * 60 + float(m.group(2)) + 1
    m = re.search(r"try again in (\d+)m", body)
    if m:
        return int(m.group(1)) * 60 + 1
    try:
        return float(retry_after) + 1
    except (TypeError, ValueError):
        return 20.0


def estimate_tokens(text: str) -> int:
    """Estimation grossière (≈ 4 caractères / token) utilisée quand l'API ne renvoie rien."""
    return max(1, len(text) // 4)
