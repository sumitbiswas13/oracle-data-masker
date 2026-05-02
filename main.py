#!/usr/bin/env python3
"""
Oracle Data Masking Utility — CLI entrypoint
Masks sensitive columns in Oracle tables and exports safe data for dev/test use.
"""

import argparse
import sys
import json

from src.masker import ColumnMaskConfig, MaskStrategy, auto_detect_strategies
from src.connector import mask_table, auto_mask_table, fetch_columns


def main():
    parser = argparse.ArgumentParser(
        description="🔒 Oracle Data Masking Utility — Generate safe dev/test data from production Oracle tables",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Auto-detect and mask sensitive columns, export to CSV
  python main.py --host localhost --service ORCL --user hr --password secret --schema HR --table EMPLOYEES

  # Specify columns and strategies manually
  python main.py --host localhost --service ORCL --user hr --password secret \\
    --schema HR --table EMPLOYEES \\
    --columns FIRST_NAME:fake_name LAST_NAME:fake_name EMAIL:fake_email PHONE_NUMBER:fake_phone

  # Export as JSON
  python main.py --host localhost --service ORCL --user hr --password secret \\
    --schema HR --table EMPLOYEES --format json --output safe_employees.json

  # List available masking strategies
  python main.py --list-strategies

  # Preview what would be detected (dry run)
  python main.py --host localhost --service ORCL --user hr --password secret \\
    --schema HR --table EMPLOYEES --dry-run
        """,
    )

    parser.add_argument("--host",     help="Oracle DB hostname")
    parser.add_argument("--port",     type=int, default=1521)
    parser.add_argument("--service",  help="Oracle service name")
    parser.add_argument("--user",     help="Database username")
    parser.add_argument("--password", help="Database password")
    parser.add_argument("--schema",   help="Schema name")
    parser.add_argument("--table",    help="Table to mask")
    parser.add_argument("--columns",  nargs="*", metavar="COL:STRATEGY",
                        help="Column:strategy pairs e.g. EMAIL:fake_email SSN:fake_ssn")
    parser.add_argument("--format",   choices=["csv", "json", "inplace"], default="csv",
                        help="Output format: csv (default), json, or inplace (writes back to DB)")
    parser.add_argument("--output",   help="Output file path")
    parser.add_argument("--limit",    type=int, help="Max rows to process")
    parser.add_argument("--dry-run",  action="store_true",
                        help="Show what would be masked without doing anything")
    parser.add_argument("--list-strategies", action="store_true",
                        help="List all available masking strategies")

    args = parser.parse_args()

    if args.list_strategies:
        print("\n📋 Available masking strategies:\n")
        descriptions = {
            "fake_name":        "Replace with a realistic fake full name",
            "fake_email":       "Replace with a realistic fake email address",
            "fake_phone":       "Replace with a realistic fake phone number",
            "fake_address":     "Replace with a realistic fake street address",
            "fake_company":     "Replace with a realistic fake company name",
            "fake_ssn":         "Replace with a fake SSN (US format)",
            "fake_credit_card": "Replace with a fake (but valid-format) credit card number",
            "fake_date":        "Replace with a random date of birth",
            "fake_username":    "Replace with a realistic fake username",
            "redact":           "Replace entire value with *** asterisks",
            "hash":             "One-way SHA-256 hash — preserves uniqueness, not reversible",
            "partial":          "Show first/last 2 chars, mask middle (e.g. Jo******th)",
            "nullify":          "Set value to NULL",
            "random_number":    "Replace with a random number of similar magnitude",
            "random_string":    "Replace with a random string of the same length",
        }
        for s in MaskStrategy:
            print(f"  {s.value:20s}  {descriptions.get(s.value, '')}")
        print()
        return

    required = ["host", "service", "user", "password", "schema", "table"]
    missing = [r for r in required if not getattr(args, r)]
    if missing:
        parser.error(f"Missing required arguments: {', '.join('--' + m for m in missing)}")

    if args.dry_run:
        print(f"\n🔍 Dry run — fetching columns for {args.schema}.{args.table}...\n")
        try:
            columns = fetch_columns(
                args.host, args.port, args.service, args.user, args.password,
                args.schema, args.table,
            )
        except Exception as e:
            print(f"❌ {e}", file=sys.stderr)
            sys.exit(1)

        detected = auto_detect_strategies(columns)
        if not detected:
            print("  No sensitive columns auto-detected.")
        else:
            print(f"  {'Column':<30} Strategy")
            print(f"  {'-'*30} {'-'*20}")
            for c in detected:
                print(f"  {c.column_name:<30} {c.strategy.value}")
        print(f"\n  Total columns: {len(columns)}, Sensitive: {len(detected)}\n")
        return

    configs = []
    if args.columns:
        for item in args.columns:
            parts = item.split(":")
            if len(parts) != 2:
                parser.error(f"Invalid column spec '{item}'. Use COL:STRATEGY format.")
            col, strategy_str = parts
            try:
                strategy = MaskStrategy(strategy_str)
            except ValueError:
                parser.error(f"Unknown strategy '{strategy_str}'. Run --list-strategies to see options.")
            configs.append(ColumnMaskConfig(column_name=col, strategy=strategy))

    print(f"\n🔌 Connecting to {args.host}:{args.port}/{args.service}...")

    try:
        if configs:
            result = mask_table(
                args.host, args.port, args.service, args.user, args.password,
                args.schema, args.table, configs,
                output_format=args.format,
                output_path=args.output,
                limit=args.limit,
            )
        else:
            result = auto_mask_table(
                args.host, args.port, args.service, args.user, args.password,
                args.schema, args.table,
                output_format=args.format,
                output_path=args.output,
                limit=args.limit,
            )
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"\n📊 Summary:")
    print(f"   Table          : {result['table']}")
    print(f"   Rows processed : {result['rows_processed']}")
    print(f"   Columns masked : {', '.join(result['columns_masked']) or 'none'}")
    print(f"   Output format  : {result['output_format']}\n")


if __name__ == "__main__":
    main()
