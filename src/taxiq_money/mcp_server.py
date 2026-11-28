"""MCP server: any AI assistant can use the TaxIQ engine instead of guessing numbers.

    taxiq-money-mcp        # stdio

Every tool returns the engine's answer: the headline, the figures, the working,
what would change it and the next steps. The assistant explains; it does not compute.
"""

from __future__ import annotations

import inspect

from mcp.server.mcpserver import MCPServer

from taxiq_money.api import TOOLS

app = MCPServer(
    "taxiq-money",
    instructions=(
        "Use these tools for any Indian personal-finance number: loans, EMIs, credit cards, SIPs, goals, "
        "retirement, hospital bills under health cover, life cover, policies, scams and family money. "
        "Quote amounts exactly as the tools return them and show the working when asked. "
        "Do not name or recommend specific funds, shares, policies or lenders."
    ),
)


def _as_tool(fn):
    """Expose an engine function with its own parameters, returning a plain dict."""
    sig = inspect.signature(fn, eval_str=True)
    params = [p for name, p in sig.parameters.items() if name != "today"]

    def run(**kwargs):
        return fn(**kwargs).to_dict()

    run.__name__ = fn.__name__
    run.__doc__ = fn.__doc__
    run.__signature__ = sig.replace(parameters=params, return_annotation=dict)
    run.__annotations__ = {p.name: p.annotation for p in params} | {"return": dict}
    return run


for _name, _fn in TOOLS.items():
    app.add_tool(_as_tool(_fn), name=_name, description=inspect.cleandoc(_fn.__doc__ or _name))


def main() -> None:
    app.run()


if __name__ == "__main__":
    main()
