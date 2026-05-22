#!/usr/bin/env python3
"""
Migration Diff Tool — Compare database schemas and generate migration SQL.
"""

import sys
import json
import argparse
from pathlib import Path


def parse_schema(filepath):
    """Parse schema JSON file into structured format."""
    data = json.loads(Path(filepath).read_text())
    tables = {}
    for table in data.get("tables", []):
        name = table["name"]
        columns = {col["name"]: col for col in table.get("columns", [])}
        indexes = {idx["name"]: idx for idx in table.get("indexes", [])}
        tables[name] = {"columns": columns, "indexes": indexes}
    return tables


def diff_schemas(old_schema, new_schema):
    """Compare two schemas and generate diff."""
    changes = {
        "tables_added": [],
        "tables_removed": [],
        "columns_added": [],
        "columns_removed": [],
        "columns_modified": [],
        "indexes_added": [],
        "indexes_removed": [],
    }

    old_tables = set(old_schema.keys())
    new_tables = set(new_schema.keys())

    # Added/removed tables
    changes["tables_added"] = list(new_tables - old_tables)
    changes["tables_removed"] = list(old_tables - new_tables)

    # Compare shared tables
    for table in old_tables & new_tables:
        old_cols = old_schema[table]["columns"]
        new_cols = new_schema[table]["columns"]

        for col_name in set(new_cols) - set(old_cols):
            changes["columns_added"].append({"table": table, "column": new_cols[col_name]})

        for col_name in set(old_cols) - set(new_cols):
            changes["columns_removed"].append({"table": table, "column": old_cols[col_name]})

        for col_name in set(old_cols) & set(new_cols):
            if old_cols[col_name] != new_cols[col_name]:
                changes["columns_modified"].append({
                    "table": table,
                    "old": old_cols[col_name],
                    "new": new_cols[col_name],
                })

        # Indexes
        old_idx = old_schema[table]["indexes"]
        new_idx = new_schema[table]["indexes"]
        for idx_name in set(new_idx) - set(old_idx):
            changes["indexes_added"].append({"table": table, "index": new_idx[idx_name]})
        for idx_name in set(old_idx) - set(new_idx):
            changes["indexes_removed"].append({"table": table, "index": old_idx[idx_name]})

    return changes


def generate_sql(changes, new_schema):
    """Generate migration SQL from diff."""
    statements = []

    for table_name in changes["tables_added"]:
        table = new_schema[table_name]
        cols = []
        for col in table["columns"].values():
            col_def = f"  {col['name']} {col['type']}"
            if col.get("primary_key"):
                col_def += " PRIMARY KEY"
            if col.get("not_null"):
                col_def += " NOT NULL"
            if col.get("default") is not None:
                col_def += f" DEFAULT {col['default']}"
            cols.append(col_def)
        statements.append(f"CREATE TABLE {table_name} (\n{','.join(cols)}\n);")

    for table_name in changes["tables_removed"]:
        statements.append(f"DROP TABLE IF EXISTS {table_name};")

    for change in changes["columns_added"]:
        col = change["column"]
        col_def = f"{col['name']} {col['type']}"
        if col.get("not_null"):
            col_def += " NOT NULL"
        if col.get("default") is not None:
            col_def += f" DEFAULT {col['default']}"
        statements.append(f"ALTER TABLE {change['table']} ADD COLUMN {col_def};")

    for change in changes["columns_removed"]:
        statements.append(f"ALTER TABLE {change['table']} DROP COLUMN {change['column']['name']};")

    for change in changes["columns_modified"]:
        col = change["new"]
        statements.append(f"ALTER TABLE {change['table']} ALTER COLUMN {col['name']} TYPE {col['type']};")

    for change in changes["indexes_added"]:
        idx = change["index"]
        cols = ", ".join(idx.get("columns", []))
        unique = "UNIQUE " if idx.get("unique") else ""
        statements.append(f"CREATE {unique}INDEX {idx['name']} ON {change['table']} ({cols});")

    for change in changes["indexes_removed"]:
        statements.append(f"DROP INDEX IF EXISTS {change['index']['name']};")

    return "\n\n".join(statements)


def main():
    parser = argparse.ArgumentParser(description="Compare schemas and generate migration SQL")
    parser.add_argument("old", help="Old schema JSON file")
    parser.add_argument("new", help="New schema JSON file")
    parser.add_argument("-o", "--output", help="Output SQL file")
    parser.add_argument("--json", action="store_true", help="Output diff as JSON")
    args = parser.parse_args()

    old_schema = parse_schema(args.old)
    new_schema = parse_schema(args.new)
    changes = diff_schemas(old_schema, new_schema)

    if args.json:
        print(json.dumps(changes, indent=2))
        return

    total = sum(len(v) for v in changes.values() if isinstance(v, list))
    print(f"\n🔄 Schema Diff: {total} changes")
    print(f"   Tables added: {len(changes['tables_added'])}")
    print(f"   Tables removed: {len(changes['tables_removed'])}")
    print(f"   Columns added: {len(changes['columns_added'])}")
    print(f"   Columns removed: {len(changes['columns_removed'])}")
    print(f"   Columns modified: {len(changes['columns_modified'])}")
    print(f"   Indexes added: {len(changes['indexes_added'])}")
    print(f"   Indexes removed: {len(changes['indexes_removed'])}")

    sql = generate_sql(changes, new_schema)
    if sql:
        print(f"\n-- Migration SQL:\n")
        print(sql)

        if args.output:
            Path(args.output).write_text(sql)
            print(f"\nSaved: {args.output}")


if __name__ == "__main__":
    main()
