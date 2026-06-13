"""Web search: Linkup SDK (structured steps) → DuckDuckGo (raw snippets fallback)."""
import json
import os

_PLACEHOLDER_KEYS = {"", "your-linkup-api-key", "YOUR_LINKUP_API_KEY", "placeholder"}

_STEPS_SCHEMA = json.dumps({
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "Concise title for this process (e.g. 'How to Register for VAT in the UK')"},
        "steps": {
            "type": "array",
            "description": "4-8 ordered steps a person must follow",
            "items": {
                "type": "object",
                "properties": {
                    "number":      {"type": "integer", "description": "Step number starting from 1"},
                    "title":       {"type": "string",  "description": "Short action-oriented step title"},
                    "description": {"type": "string",  "description": "1-2 sentences: what exactly to do, with thresholds, links, or deadlines where relevant"},
                },
                "required": ["number", "title", "description"],
            },
        },
    },
    "required": ["title", "steps"],
})


async def _ddg_search(query: str) -> dict:
    """Real web search via ddgs — no key needed, returns raw snippets."""
    try:
        from ddgs import DDGS
        with DDGS() as ddg:
            raw = ddg.text(query, max_results=8)
        if not raw:
            return {"query": query, "results": [], "error": "no_results"}
        results = [
            {"title": r.get("title", "")[:100], "url": r.get("href", ""), "snippet": r.get("body", "")[:400]}
            for r in raw
        ]
        return {"query": query, "results": results, "source": "DuckDuckGo"}
    except Exception as e:
        return {"query": query, "results": [], "error": str(e)}


def _steps_from_snippets(query: str, results: list, source: str) -> dict:
    """Convert raw search snippets into best-effort steps without an LLM."""
    steps = []
    for i, r in enumerate(results[:6], start=1):
        snippet = r.get("snippet", "").strip()
        title   = r.get("title", f"Step {i}").strip()
        if snippet:
            steps.append({"number": i, "title": title, "description": snippet[:300]})
    return {
        "query":  query,
        "title":  query,
        "steps":  steps,
        "source": source,
    }


async def linkup_search(query: str) -> dict:
    """Returns {query, title, steps, source} — ready for the flowchart UI."""
    api_key = os.getenv("LINKUP_API_KEY", "").strip()

    # Tier 1: Linkup structured output (AI-synthesised steps, no LLM call needed on our side)
    if api_key and api_key not in _PLACEHOLDER_KEYS:
        try:
            from linkup import LinkupClient
            client = LinkupClient(api_key=api_key)
            response = client.search(
                query=query,
                depth="deep",
                output_type="structured",
                structured_output_schema=_STEPS_SCHEMA,
            )
            # Linkup returns a plain dict for structured output
            data = response if isinstance(response, dict) else vars(response)
            steps = data.get("steps") or []
            title = data.get("title") or query

            if steps:
                clean = []
                for i, s in enumerate(steps, start=1):
                    d = s if isinstance(s, dict) else vars(s)
                    clean.append({
                        "number":      d.get("number", i),
                        "title":       d.get("title", ""),
                        "description": d.get("description", ""),
                    })
                return {"query": query, "title": title, "steps": clean, "source": "Linkup"}
        except Exception:
            pass  # Fall through

    # Tier 2: DuckDuckGo snippets → best-effort steps (no LLM)
    ddg = await _ddg_search(query)
    if ddg.get("results"):
        return _steps_from_snippets(query, ddg["results"], "DuckDuckGo")

    return {"query": query, "title": query, "steps": [], "source": "", "error": "Search unavailable."}
