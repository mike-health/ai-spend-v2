"""CLI: python -m tesla_dislocation {backtest,scan,sensitivity}"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from dataclasses import replace

from .backtest import run_backtest
from .config import StrategyConfig, UniverseConfig
from .data import load_universe, snapshot_meta
from .paper import paper_plan
from .report import backtest_dict, format_backtest, format_scan, write_json
from .aggressive import discover_aggressive
from .discover import discover_leaps
from .scan import scan, scan_to_dict
from .trader_discovery import asdict, run_nightly_trader_scan, save_report
from .multi_asset_scanner import scan_all_leveraged_pairs




def _config_from_args(args: argparse.Namespace) -> StrategyConfig:
    config = StrategyConfig()
    if args.weekly:
        config = config.weekly()
    return replace(
        config,
        mode="tactical" if args.tactical else config.mode,
        entry_z=args.entry_z if args.entry_z is not None else config.entry_z,
        require_significant_down=not args.no_pa_confirm,
        trend_filter=args.trend_filter,
        fee_bps=args.fee_bps,
    )


def _load(args: argparse.Namespace):
    return load_universe(
        UniverseConfig(),
        cache_dir=Path(args.cache_dir) if args.cache_dir else None,
        refresh=args.refresh,
    )


def cmd_backtest(args: argparse.Namespace) -> int:
    prices = _load(args)
    config = _config_from_args(args)
    result = run_backtest(prices, config)
    text = format_backtest(result)
    print(text)
    if args.out:
        out = Path(args.out)
        if out.suffix == ".json":
            write_json(out, {**backtest_dict(result), "data": snapshot_meta(prices)})
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text + "\n")
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    prices = _load(args)
    config = _config_from_args(args)
    result = scan(prices, config)
    print(format_scan(result))
    if args.paper:
        print("\n# Paper plan\n")
        print(json.dumps(paper_plan(result), indent=2))
    if args.out:
        write_json(Path(args.out), scan_to_dict(result))
    return 0


def cmd_aggressive(args: argparse.Namespace) -> int:
    out_dir = Path(args.out) if args.out else Path("data/results")
    bundle = discover_aggressive(refresh=args.refresh, out_dir=out_dir)
    print(bundle["text"])
    return 0


def cmd_leaps(args: argparse.Namespace) -> int:
    out_dir = Path(args.out) if args.out else Path("data/results")
    bundle = discover_leaps(refresh=args.refresh, out_dir=out_dir)
    print(bundle["study"])
    print()
    print(bundle["text"])
    return 0


def cmd_sensitivity(args: argparse.Namespace) -> int:
    prices = _load(args)
    base = _config_from_args(args)
    rows = []
    for entry_z in (-1.25, -1.5, -1.75, -2.0, -2.25):
        for gap_window in (5, 10, 15):
            from dataclasses import replace

            config = replace(base, entry_z=entry_z, gap_window=gap_window)
            result = run_backtest(prices, config)
            rows.append(
                {
                    "entry_z": entry_z,
                    "gap_window": gap_window,
                    "timeframe": config.timeframe,
                    "mode": config.mode,
                    **result.metrics,
                }
            )
    rows.sort(key=lambda r: r.get("sharpe", float("-inf")), reverse=True)
    print(json.dumps(rows, indent=2, default=str))
    if args.out:
        write_json(Path(args.out), {"grid": rows})
    return 0


def cmd_discover_traders(args: argparse.Namespace) -> int:
    report = run_nightly_trader_scan()
    print(json.dumps(asdict(report), indent=2, default=str))
    if args.out:
        save_report(report, Path(args.out))
    return 0


def cmd_scan_multi(args: argparse.Namespace) -> int:
    results = scan_all_leveraged_pairs()
    data = [r.__dict__ for r in results]
    print(json.dumps(data, indent=2))
    if args.out:
        write_json(Path(args.out), {"scan": data})
    return 0


def build_parser() -> argparse.ArgumentParser:
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--refresh", action="store_true", help="refetch Yahoo prices")
    shared.add_argument("--cache-dir", default=None)
    shared.add_argument("--weekly", action="store_true")
    shared.add_argument("--tactical", action="store_true", help="cash↔TSLL instead of TSLA↔TSLL")
    shared.add_argument("--entry-z", type=float, default=None)
    shared.add_argument("--no-pa-confirm", action="store_true")
    shared.add_argument("--trend-filter", action="store_true")
    shared.add_argument("--fee-bps", type=float, default=10.0)
    shared.add_argument("--out", default=None)
    parser = argparse.ArgumentParser(
        description="Tesla derivative dislocation model",
        parents=[shared],
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("backtest", parents=[shared])
    scan_p = sub.add_parser("scan", parents=[shared])
    scan_p.add_argument("--paper", action="store_true")
    sub.add_parser("sensitivity", parents=[shared])
    sub.add_parser("leaps", parents=[shared])
    sub.add_parser("aggressive", parents=[shared])
    sub.add_parser("discover-traders", parents=[shared])
    sub.add_parser("scan-multi", parents=[shared])
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.cmd == "backtest":
        return cmd_backtest(args)
    if args.cmd == "scan":
        return cmd_scan(args)
    if args.cmd == "sensitivity":
        return cmd_sensitivity(args)
    if args.cmd == "leaps":
        return cmd_leaps(args)
    if args.cmd == "aggressive":
        return cmd_aggressive(args)
    if args.cmd == "discover-traders":
        return cmd_discover_traders(args)
    if args.cmd == "scan-multi":
        return cmd_scan_multi(args)
    parser.error(f"unknown command {args.cmd}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
