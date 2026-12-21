"""命令行入口：inquiry-radar serve|seed|evaluate。"""

from __future__ import annotations

import argparse
import json
import sys

from .api.app import create_app
from .bootstrap import build_container
from .config import Settings


def _settings_from_args(args: argparse.Namespace) -> Settings:
    overrides: dict = {}
    if getattr(args, "host", None):
        overrides["host"] = args.host
    if getattr(args, "port", None):
        overrides["port"] = args.port
    if getattr(args, "environment", None):
        overrides["environment"] = args.environment
    if getattr(args, "log_level", None):
        overrides["log_level"] = args.log_level
    return Settings().model_copy(update=overrides)


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    settings = _settings_from_args(args)
    app = create_app(settings)
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_config=None,
        access_log=False,
    )
    return 0


def cmd_seed(args: argparse.Namespace) -> int:
    from .logging_conf import configure_logging

    settings = _settings_from_args(args)
    configure_logging(level=settings.log_level, json_output=settings.log_json)
    container = build_container(settings, seed=False)
    try:
        count = container.service.seed(force=args.force)
        print(f"已导入 {count} 条样例询盘（数据库：{settings.resolved_database_url}）")
    finally:
        container.close()
    return 0


def cmd_evaluate(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    container = build_container(settings)
    try:
        result = container.service.evaluate()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        container.close()
    return 0 if result["total"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="inquiry-radar", description="外贸询盘分级 Agent")
    sub = parser.add_subparsers(dest="command")

    serve = sub.add_parser("serve", help="启动 HTTP 服务（含前端）")
    serve.add_argument("--host", default=None)
    serve.add_argument("--port", type=int, default=None)
    serve.add_argument("--environment", default=None, choices=["development", "test", "production"])
    serve.add_argument("--log-level", default=None)
    serve.set_defaults(func=cmd_serve, command="serve")

    seed = sub.add_parser("seed", help="导入演示样本")
    seed.add_argument("--force", action="store_true", help="清库后重新导入")
    seed.set_defaults(func=cmd_seed)

    evaluate = sub.add_parser("evaluate", help="输出分级一致率")
    evaluate.set_defaults(func=cmd_evaluate)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args_list = list(argv) if argv is not None else sys.argv[1:]
    if not any(item in ("serve", "seed", "evaluate") for item in args_list):
        args_list.append("serve")
    args = parser.parse_args(args_list)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
