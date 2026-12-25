"""Optional suite-level Code Mode gateway for AI Helpers.

Why a single gateway instead of 18 sandboxes?
Across the 18 AI Helpers libraries there are ~156 operational routes, an
average of 8-9 tools per helper. Individual bricks keep direct FastMCP tools
at ``/mcp``; Code Mode only pays off when an agent attaches *many* helpers at
once. This module mounts the running helper MCP endpoints you select behind
one ``FastMCP`` server using ``CodeMode`` + ``MontySandboxProvider`` (Rust
sandbox with explicit memory, duration, and tool-call caps).
"""

from __future__ import annotations

import os
from collections.abc import Mapping

import click

# Explicit helper -> default local MCP URL mapping. Override any entry with
# ``--target name=http://host:port/mcp`` or ``AI_HELPERS_GATEWAY_TARGETS``.
DEFAULT_TARGETS: dict[str, str] = {
    "os-helper": "http://127.0.0.1:8010/mcp",
    "audio-helper": "http://127.0.0.1:8001/mcp",
    "vocal-helper": "http://127.0.0.1:8000/mcp",
    "speaker-helper": "http://127.0.0.1:8080/mcp",
    "discussion-helper": "http://127.0.0.1:8090/mcp",
    "video-helper": "http://127.0.0.1:8002/mcp",
    "capture-helper": "http://127.0.0.1:8003/mcp",
    "youtube-helper": "http://127.0.0.1:8004/mcp",
    "podcast-helper": "http://127.0.0.1:8005/mcp",
    "bucket-helper": "http://127.0.0.1:8006/mcp",
    "sftp-helper": "http://127.0.0.1:8007/mcp",
    "md2star": "http://127.0.0.1:8008/mcp",
    "wallet-helper": "http://127.0.0.1:8009/mcp",
    "standpoint": "http://127.0.0.1:8011/mcp",
    "best-engine-ai-helper": "http://127.0.0.1:8012/mcp",
    "ann-router": "http://127.0.0.1:8019/mcp",
    "web-search-helper": "http://127.0.0.1:8020/mcp",
    "elbow-helper": "http://127.0.0.1:8021/mcp",
}


def parse_targets(specs: tuple[str, ...]) -> dict[str, str]:
    """Parse ``name=url`` entries (or bare helper names using defaults)."""
    targets: dict[str, str] = {}
    for raw in specs:
        item = raw.strip()
        if not item:
            continue
        if "=" in item:
            name, url = item.split("=", 1)
            targets[name.strip()] = url.strip()
        elif item in DEFAULT_TARGETS:
            targets[item] = DEFAULT_TARGETS[item]
        else:
            raise click.BadParameter(
                f"Unknown helper {item!r}; pass name=http://host:port/mcp or one of: "
                + ", ".join(sorted(DEFAULT_TARGETS))
            )
    return targets


def build_gateway(
    targets: Mapping[str, str],
    *,
    max_duration_secs: float = 15.0,
    max_memory_bytes: int = 64 * 1024 * 1024,
):
    """Build a single FastMCP Code Mode server proxying ``targets``."""
    from fastmcp import FastMCP
    from fastmcp.experimental.transforms.code_mode import CodeMode, MontySandboxProvider
    from fastmcp.server import create_proxy

    sandbox = MontySandboxProvider(
        limits={
            "max_duration_secs": max_duration_secs,
            "max_memory": max_memory_bytes,
        }
    )
    gateway = FastMCP(
        name="ai-helpers-gateway",
        instructions=(
            "Single Code Mode gateway over the configured AI Helpers MCP servers. "
            "Use the search and schema tools to discover available operations, then "
            "execute a short Python snippet to chain or filter calls."
        ),
        transforms=[
            CodeMode(
                sandbox_provider=sandbox,
                max_tool_calls=50,
                wall_clock_timeout_secs=max(max_duration_secs * 2, 30.0),
            )
        ],
    )
    for name, url in targets.items():
        proxy = create_proxy(url, name=name)
        gateway.mount(proxy, namespace=name.replace("-", "_"))
    return gateway


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option(
    "--target",
    "target_specs",
    multiple=True,
    help="Helper to aggregate as name=http://host:port/mcp (or a bare helper name). Repeatable.",
)
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", default=8100, type=int, show_default=True)
@click.option("--max-duration-secs", default=15.0, type=float, show_default=True)
@click.option("--max-memory-mb", default=64, type=int, show_default=True)
def main(
    target_specs: tuple[str, ...],
    host: str,
    port: int,
    max_duration_secs: float,
    max_memory_mb: int,
) -> None:
    """Serve an optional Code Mode MCP gateway over selected AI Helpers servers."""
    specs = target_specs
    if not specs and (env := os.environ.get("AI_HELPERS_GATEWAY_TARGETS")):
        specs = tuple(part for part in env.split(",") if part.strip())
    targets = parse_targets(specs) if specs else dict(DEFAULT_TARGETS)
    gateway = build_gateway(
        targets,
        max_duration_secs=max_duration_secs,
        max_memory_bytes=max_memory_mb * 1024 * 1024,
    )
    click.echo(
        f"AI Helpers Code Mode gateway -> http://{host}:{port}/mcp "
        f"({len(targets)} upstream helpers)"
    )
    gateway.run(transport="http", host=host, port=port, path="/mcp")


if __name__ == "__main__":  # pragma: no cover
    main()
