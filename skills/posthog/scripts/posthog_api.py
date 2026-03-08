#!/usr/bin/env python3
"""Make PostHog API requests (GET, POST, PATCH, DELETE).

Uses only Python stdlib — no third-party dependencies.

Usage:
    # GET request
    python3 posthog_api.py --method GET --path "feature_flags/"

    # POST with inline JSON body
    python3 posthog_api.py --method POST --path "feature_flags/" --json '{"key":"my-flag","name":"My Flag","active":true}'

    # POST with body from file
    python3 posthog_api.py --method POST --path "feature_flags/" --body /tmp/flag.json

    # PATCH (update)
    python3 posthog_api.py --method PATCH --path "feature_flags/123/" --json '{"active":false}'

All paths are relative to /api/projects/{project_id}/
Use --raw-path for paths outside the project scope (e.g., "organizations/@current/")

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
        sys.exit(1)

    return api_key, project_id, host.rstrip("/")


def make_request(method, url, api_key, body=None):
    """Make an HTTP request to the PostHog API."""
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {api_key}")
    if body:
        req.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(req) as resp:
            response_body = resp.read().decode()
            if response_body:
                return json.loads(response_body)
            return {"status": resp.status, "message": "Success (no content)"}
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


def main():
    parser = argparse.ArgumentParser(description="PostHog API client")
    parser.add_argument("--method", "-m", required=True,
                        choices=["GET", "POST", "PATCH", "DELETE"],
                        help="HTTP method")
    parser.add_argument("--path", "-p", required=True,
                        help="API path relative to /api/projects/{project_id}/")
    parser.add_argument("--body", "-b",
                        help="Path to JSON file for request body")
    parser.add_argument("--json", "-j",
                        help="Inline JSON string for request body")
    parser.add_argument("--raw-path", action="store_true",
                        help="Use path as-is under /api/ (not scoped to project)")
    parser.add_argument("--limit", "-l", type=int,
                        help="Limit results (appended as query param)")
    parser.add_argument("--offset", "-o", type=int,
                        help="Offset for pagination (appended as query param)")
    args = parser.parse_args()

    api_key, project_id, host = get_env()

    # Build URL
    path = args.path.lstrip("/")
    if args.raw_path:
        url = f"{host}/api/{path}"
    else:
        url = f"{host}/api/projects/{project_id}/{path}"

    # Add query params
    params = []
    if args.limit is not None:
        params.append(f"limit={args.limit}")
    if args.offset is not None:
        params.append(f"offset={args.offset}")
    if params:
        separator = "&" if "?" in url else "?"
        url += separator + "&".join(params)

    # Load body
    body = None
    if args.body:
        with open(args.body) as f:
            body = json.load(f)
    elif args.json:
        body = json.loads(args.json)

    print(f"{args.method} {url}", file=sys.stderr)
    result = make_request(args.method, url, api_key, body)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
