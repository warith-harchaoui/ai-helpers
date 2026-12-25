# ai-helpers-gateway (optional)

One optional **Code Mode** gateway for the whole AI Helpers suite, instead of embedding 18 separate sandboxes inside individual helpers.

Each helper keeps its own direct FastMCP endpoint at `/mcp` (2–19 operational tools per helper). When an agent connects *many* helpers at once (~156 routes combined), this gateway collapses their catalogs behind `FastMCP` + `CodeMode(MontySandboxProvider)` (Rust sandbox with explicit duration and memory limits).

## Install

Requires Python 3.11+ (because `mcp` 2.x and `pydantic-monty` target 3.11+).

```bash
pip install -e .
```

## Run

```bash
# Aggregate selected running helpers
ai-helpers-gateway --target audio-helper=http://127.0.0.1:8001/mcp \
                   --target youtube-helper=http://127.0.0.1:8004/mcp \
                   --target vocal-helper=http://127.0.0.1:8000/mcp

# Or use bare helper names with default local URLs
ai-helpers-gateway --target audio-helper --target video-helper --port 8100
```

Binds to `127.0.0.1:8100/mcp` by default.
