from __future__ import annotations

import argparse
from collections.abc import Sequence


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tushare_viewer",
        description="TuShare Local Viewer",
    )
    subparsers = parser.add_subparsers(dest="command")

    serve = subparsers.add_parser("serve", help="Start the local web viewer")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8770)

    subparsers.add_parser("check-config", help="Validate local configuration")

    registry = subparsers.add_parser("registry", help="Registry audit and export tools")
    registry_sub = registry.add_subparsers(dest="registry_command", required=True)
    audit = registry_sub.add_parser("audit", help="Inspect a registry project")
    audit.add_argument("--from", dest="source", required=True)
    export = registry_sub.add_parser("export", help="Export registry data")
    export.add_argument("--from", dest="source", required=True)
    export.add_argument(
        "--profile",
        choices=["sample", "full-local", "custom"],
        default="sample",
    )
    export.add_argument("--output", default="registry/exported")

    return parser


def main(argv: Sequence[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        raise SystemExit(0)

    if args.command == "serve":
        from .server import serve

        serve(host=args.host, port=args.port)
        return

    if args.command == "check-config":
        from .config import check_config

        check_config()
        print("CONFIG_OK")
        return

    if args.command == "registry":
        if args.registry_command == "audit":
            from .registry_tools import audit_registry

            print(audit_registry(args.source).to_text())
            return
        if args.registry_command == "export":
            from .registry_tools import export_registry

            result = export_registry(args.source, args.profile, args.output)
            print(result.to_text())
            return
        parser.error("registry requires a subcommand")

    parser.error(f"unknown command: {args.command}")
