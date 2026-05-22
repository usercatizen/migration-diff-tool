# Migration Diff Tool

Compare database schemas and generate migration SQL automatically.

## Usage

```bash
python3 diff_tool.py old_schema.json new_schema.json
python3 diff_tool.py old.json new.json -o migration.sql
python3 diff_tool.py old.json new.json --json
```

## Schema Format

```json
{
  "tables": [
    {
      "name": "users",
      "columns": [
        {"name": "id", "type": "SERIAL", "primary_key": true},
        {"name": "email", "type": "VARCHAR(255)", "not_null": true}
      ],
      "indexes": [
        {"name": "idx_users_email", "columns": ["email"], "unique": true}
      ]
    }
  ]
}
```

## Features

- Detect added/removed/modified tables, columns, indexes
- Generate PostgreSQL-compatible migration SQL
- JSON diff export
- Support for constraints and defaults
