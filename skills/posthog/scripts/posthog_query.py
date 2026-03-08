#!/usr/bin/env python3
"""Run HogQL analytics queries against PostHog.

Uses only Python stdlib — no third-party dependencies.

Usage:
    # Inline query
    python3 posthog_query.py --query "SELECT event, count() FROM events GROUP BY event LIMIT 10"

    # From config file
    python3 posthog_query.py --config /tmp/query.json

Config JSON format:
    {
        "query": "SELECT ...",
        "format": "table"  // "table" (default), "json", "csv"
    }

Environment variables (required):
    POSTHOG_API_KEY    - Personal API key (phx_...)
    POSTHOG_PROJECT_ID - Project ID (integer)
    POSTHOG_HOST       - PostHog host URL (e.g., https://us.posthog.com)
"""

import os
import sys
import json
import argparse
import urllib.request
import urllib.error


def get_env():
    """Get and validate required environment variables."""
    api_key = os.environ.get("POSTHOG_API_KEY")
    project_id = os.environ.get("POSTHOG_PROJECT_ID")
    host = os.environ.get("POSTHOG_HOST")

    missing = []
    if not api_key:
        missing.append("POSTHOG_API_KEY")
    if not project_id:
        missing.append("POSTHOG_PROJECT_ID")
    if not host:
        missing.append("POSTHOG_HOST")

    if missing:
        print(f"ERROR: Missing environment variables: {', '.join(missing)}", file=sys.stderr)
        print("\nRequired:", file=sys.stderr)
        print('  export POSTHOG_API_KEY="phx_your_key"', file=sys.stderr)
        print('  export POSTHOG_PROJECT_ID="12345"', file=sys.stderr)
        print('  export POSTHOG_HOST="https://us.posthog.com"', file=sys.stderr)
        sys.exit(1)

    return api_key, project_id, host.rstrip("/")


def run_query(query_str, api_key, project_id, host):
    """Execute a HogQL query and return the result."""
    url = f"{host}/api/projects/{project_id}/query/"
    body = json.dumps({
        "query": {
            "kind": "HogQLQuery",
            "query": query_str
        }
    }).encode()

    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(req) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        error_body = e.read().decode()
        try:
            error_json = json.loads(error_body)
            print(f"ERROR {e.code}: {json.dumps(error_json, indent=2)}", file=sys.stderr)
        except json.JSONDecodeError:
            print(f"ERROR {e.code}: {error_body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"CONNECTION ERROR: {e.reason}", file=sys.stderr)
        sys.exit(1)


def format_table(result):
    """Format query result as a readable ASCII table."""
    columns = result.get("columns", [])
    rows = result.get("results", [])

    if not columns or not rows:
        print("No results.")
        return

    # Calculate column widths
    col_widths = [len(str(c)) for c in columns]
    for row in rows:
        for i, val in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(val)))

    # Header
    header = " | ".join(str(c).ljust(col_widths[i]) for i, c in enumerate(columns))
    separator = "-+-".join("-" * w for w in col_widths)
    print(header)
    print(separator)

    # Rows
    for row in rows:
        line = " | ".join(str(v).ljust(col_widths[i]) for i, v in enumerate(row))
        print(line)

    print(f"\n({len(rows)} rows)")


def format_csv(result):
    """Format query result as CSV."""
    columns = result.get("columns", [])
    rows = result.get("results", [])

    print(",".join(str(c) for c in columns))
    for row in rows:
        print(",".join(str(v) for v in row))


def main():
    parser = argparse.ArgumentParser(description="Run HogQL queries against PostHog")
    parser.add_argument("--query", "-q", help="HogQL query string")
    parser.add_argument("--config", "-c", help="Path to JSON config file")
    parser.add_argument("--format", "-f", choices=["table", "json", "csv"], default="table",
                        help="Output format (default: table)")
    args = parser.parse_args()

    # Load query
    if args.config:
        with open(args.config) as f:
            config = json.load(f)
        query_str = config["query"]
        output_format = config.get("format", args.format)
    elif args.query:
        query_str = args.query
        output_format = args.format
    else:
        print("ERROR: Provide --query or --config", file=sys.stderr)
        sys.exit(1)

    api_key, project_id, host = get_env()

    print(f"Running query against {host} (project {project_id})...\n", file=sys.stderr)
    result = run_query(query_str, api_key, project_id, host)

    if output_format == "json":
        print(json.dumps(result, indent=2))
    elif output_format == "csv":
        format_csv(result)
    else:
        format_table(result)


if __name__ == "__main__":
    main()
