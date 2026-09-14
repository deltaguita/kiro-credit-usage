"""Command-line interface for kiro_usage."""
import argparse
import json
import sys

from .auth import DEFAULT_CACHE_DIR, DEFAULT_TOKEN_FILENAME
from .client import DEFAULT_SERVICE_REGION
from .exceptions import KiroUsageError
from . import get_usage


def _fmt_date(dt):
    if not dt:
        return "-"
    return dt.astimezone().strftime("%Y-%m-%d")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="kiro-usage",
        description="Check your Kiro credit usage from the command line.",
    )
    parser.add_argument("--json", action="store_true", help="Print raw JSON instead of a summary")
    parser.add_argument(
        "--service-region",
        default=None,
        help=(
            "CodeWhisperer API region (default: "
            f"{DEFAULT_SERVICE_REGION}; SSO region comes from the cached token)"
        ),
    )
    parser.add_argument(
        "--cache-dir",
        default=DEFAULT_CACHE_DIR,
        help=f"AWS SSO cache directory (default: {DEFAULT_CACHE_DIR})",
    )
    parser.add_argument(
        "--token-file",
        default=DEFAULT_TOKEN_FILENAME,
        help=f"Cached Kiro token filename within --cache-dir (default: {DEFAULT_TOKEN_FILENAME})",
    )
    args = parser.parse_args(argv)

    try:
        usage = get_usage(
            cache_dir=args.cache_dir,
            token_filename=args.token_file,
            region=args.service_region,
        )
    except KiroUsageError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(usage.raw, ensure_ascii=False, indent=2))
        return 0

    print(f"Plan: {usage.subscription_title or '-'}")
    print(f"Next reset: {_fmt_date(usage.next_date_reset)}")
    print()

    if not usage.breakdowns:
        print("(no usage data returned)")
        return 0

    for b in usage.breakdowns:
        print(f"{b.display_name_plural}: {b.current_usage:.2f} / {b.usage_limit:.2f} ({b.percent_used:.1f}%)")
        if b.is_over_limit:
            print(f"  Overage: {b.current_overages:.2f} credits -> est. {b.overage_charges:.2f} {b.currency}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
