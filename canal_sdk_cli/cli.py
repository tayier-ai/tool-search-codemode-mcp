"""Interface CLI pour Tool Search & Code Mode (#36)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

TOOL_ROOT = Path(__file__).resolve().parents[1]
if str(TOOL_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOL_ROOT))

from canal_sdk_cli.sdk import ToolSearchCodeModeSdk


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="MCP Tool Search & Code Mode CLI")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    sub.add_parser("ping", help="Verifier le catalogue indexe.")

    p_search = sub.add_parser("search", help="Rechercher des outils pertinents et leur workflow.")
    p_search.add_argument("query", help="Besoin en langage naturel ou mots-cles.")
    p_search.add_argument("--limit", type=int, default=6)
    p_search.add_argument("--server", default=None)

    p_wf = sub.add_parser("workflow", help="Afficher le GPS Workflow complet d'un outil/serveur.")
    p_wf.add_argument("target", help="Nom d'outil ou identifiant serveur.")

    p_call = sub.add_parser("invoke", help="Invoquer dynamiquement un outil MCP.")
    p_call.add_argument("--server", required=True)
    p_call.add_argument("--tool", required=True)
    p_call.add_argument("--args", default="{}")
    p_call.add_argument("--timeout", type=int, default=120)

    p_code = sub.add_parser("codemode", help="Executer un script Python sandboxe avec mcp.*")
    p_code.add_argument("--script", required=True)
    p_code.add_argument("--timeout", type=int, default=120)

    p_init = sub.add_parser("init", help="Initialiser .mcp.json, .vscode/mcp.json et .claude/settings.json.")
    p_init.add_argument("--target", default=".", help="Repertoire du projet cible (defaut: .).")
    p_init.add_argument("--client", choices=["all", "mcp", "vscode", "claude"], default="all")
    p_init.add_argument("--command", choices=["uvx", "python"], default="uvx")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    sdk = ToolSearchCodeModeSdk()

    if args.subcommand == "ping":
        payload = sdk.ping()
    elif args.subcommand == "search":
        payload = sdk.search_tools(args.query, limit=args.limit, server_filter=args.server)
    elif args.subcommand == "workflow":
        payload = sdk.inspect_workflow(args.target)
    elif args.subcommand == "invoke":
        payload = sdk.invoke_tool(
            server_id=args.server,
            tool_name=args.tool,
            arguments=json.loads(args.args),
            timeout_sec=args.timeout,
        )
    elif args.subcommand == "codemode":
        payload = sdk.execute_codemode(args.script, timeout_sec=args.timeout)
    elif args.subcommand == "init":
        payload = sdk.init_workspace(args.target, client=args.client, command=args.command)
    else:
        parser.error(f"Commande inconnue: {args.subcommand}")
        return 2

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
