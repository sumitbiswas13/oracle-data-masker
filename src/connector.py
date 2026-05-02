"""
Oracle Connector
Reads rows from Oracle, applies masking, and writes back or exports.
"""

import csv
import json
from pathlib import Path
from typing import Optional

import oracledb

from src.masker import ColumnMaskConfig, mask_row, auto_detect_strategies


def _connect(host: str, port: int, service: str, user: str, password: str):
    dsn = oracledb.makedsn(host, port, service_name=service)
    return oracledb.connect(user=user, password=password, dsn=dsn)


def fetch_columns(
    host: str, port: int, service: str, user: str, password: str,
    schema: str, table: str,
) -> list[str]:
    """Return column names for a given table."""
    with _connect(host, port, service, user, password) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT COLUMN_NAME FROM ALL_TAB_COLUMNS "
            "WHERE OWNER = :owner AND TABLE_NAME = :table ORDER BY COLUMN_ID",
            {"owner": schema.upper(), "table": table.upper()},
        )
        return [r[0] for r in cur.fetchall()]


def mask_table(
    host: str, port: int, service: str, user: str, password: str,
    schema: str,
    table: str,
    configs: list[ColumnMaskConfig],
    output_format: str = "csv",          # "csv" | "json" | "inplace"
    output_path: Optional[str] = None,
    batch_size: int = 500,
    limit: Optional[int] = None,
) -> dict:
    """
    Read rows from Oracle, apply masking, and either:
      - Export to CSV / JSON  (output_format = "csv" | "json")
      - Write masked data back to the same table (output_format = "inplace")

    Returns a summary dict with row count and columns masked.
    """
    col_names_upper = {c.column_name.upper() for c in configs}
    limit_clause = f" FETCH FIRST {limit} ROWS ONLY" if limit else ""

    with _connect(host, port, service, user, password) as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT * FROM {schema.upper()}.{table.upper()}{limit_clause}"
        )
        columns = [d[0] for d in cur.description]
        rows = [dict(zip(columns, row)) for row in cur.fetchall()]

    masked_rows = [mask_row(row, configs) for row in rows]

    if output_format == "csv":
        path = output_path or f"{table.lower()}_masked.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerows(masked_rows)
        print(f"✅ CSV saved to {path}")

    elif output_format == "json":
        path = output_path or f"{table.lower()}_masked.json"
        Path(path).write_text(
            json.dumps(masked_rows, indent=2, default=str), encoding="utf-8"
        )
        print(f"✅ JSON saved to {path}")

    elif output_format == "inplace":
        # Build UPDATE statement for masked columns only
        masked_cols = [c for c in columns if c.upper() in col_names_upper]
        set_clause = ", ".join(f"{c} = :{c}" for c in masked_cols)
        pk_col = columns[0]  # assume first column is PK — user can override
        sql = f"UPDATE {schema.upper()}.{table.upper()} SET {set_clause} WHERE {pk_col} = :PK__"

        with _connect(host, port, service, user, password) as conn:
            cur = conn.cursor()
            for i in range(0, len(masked_rows), batch_size):
                batch = masked_rows[i : i + batch_size]
                orig_batch = rows[i : i + batch_size]
                params = []
                for masked, orig in zip(batch, orig_batch):
                    p = {c: masked[c] for c in masked_cols}
                    p["PK__"] = orig[pk_col]
                    params.append(p)
                cur.executemany(sql, params)
            conn.commit()
        print(f"✅ {len(masked_rows)} rows updated in-place")

    return {
        "table": table.upper(),
        "rows_processed": len(masked_rows),
        "columns_masked": sorted(col_names_upper),
        "output_format": output_format,
    }


def auto_mask_table(
    host: str, port: int, service: str, user: str, password: str,
    schema: str, table: str,
    output_format: str = "csv",
    output_path: Optional[str] = None,
    limit: Optional[int] = None,
) -> dict:
    """
    Auto-detect sensitive columns by name and mask them.
    Convenience wrapper around mask_table.
    """
    columns = fetch_columns(host, port, service, user, password, schema, table)
    configs = auto_detect_strategies(columns)

    if not configs:
        print(f"ℹ️  No sensitive columns auto-detected in {table}. Nothing to mask.")
        return {"table": table, "rows_processed": 0, "columns_masked": []}

    print(f"🔍 Auto-detected {len(configs)} sensitive column(s):")
    for c in configs:
        print(f"   {c.column_name:30s} → {c.strategy.value}")

    return mask_table(
        host, port, service, user, password,
        schema, table, configs,
        output_format=output_format,
        output_path=output_path,
        limit=limit,
    )
