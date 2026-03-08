---
name: posthog
description: |
  PostHog analytics integration using the native PostHog API. Query product analytics with HogQL, manage feature flags, analyze user behavior, view session recordings, run A/B experiments, and manage dashboards/insights.
  Use this skill when users want to query analytics events, manage feature flags, analyze user behavior, view session recordings, or run A/B experiments.
  Make sure to use this skill whenever the user mentions PostHog, HogQL, product analytics queries, event tracking analysis, feature flag management, session recordings, A/B testing experiments, or asks about pageviews, DAU, MAU, funnels, cohorts, or user retention — even if they don't explicitly say "PostHog".
compatibility: Requires network access and valid PostHog personal API key
metadata:
  author: iconikai
  version: "1.0"
  clawdbot:
    emoji: "\U0001F994"
    homepage: "https://posthog.com"
  requires:
    env:
      - POSTHOG_API_KEY
      - POSTHOG_PROJECT_ID
      - POSTHOG_HOST
---

# PostHog Analytics Skill

You are querying and managing PostHog analytics directly via the PostHog API. All code uses **only Python stdlib** — no third-party dependencies (`urllib.request`, `json`, `os`).

Follow every step below **in order**. Do not skip steps.

---

## Step 1 — Environment Check

Before doing anything, verify the required environment variables are set:

```bash
python3 <<'EOF'
import os, sys
required = ["POSTHOG_API_KEY", "POSTHOG_PROJECT_ID", "POSTHOG_HOST"]
missing = [v for v in required if not os.environ.get(v)]
if missing:
    print(f"ERROR: Missing env vars: {', '.join(missing)}")
    print("\nSet them like this:")
    print('  export POSTHOG_API_KEY="phx_your_personal_api_key"')
    print('  export POSTHOG_PROJECT_ID="12345"')
    print('  export POSTHOG_HOST="https://us.posthog.com"')
    sys.exit(1)
print(f"Host: {os.environ['POSTHOG_HOST']}")
print(f"Project ID: {os.environ['POSTHOG_PROJECT_ID']}")
print(f"API Key: {os.environ['POSTHOG_API_KEY'][:8]}...")
print("All environment variables set.")
EOF
```

If any are missing, tell the user how to get them:
- **POSTHOG_API_KEY**: PostHog → Settings → Personal API Keys → Create (starts with `phx_`)
- **POSTHOG_PROJECT_ID**: PostHog → Settings → Project → Project ID (integer)
- **POSTHOG_HOST**: `https://us.posthog.com` (US), `https://eu.posthog.com` (EU), or self-hosted URL

---

## Step 2 — Understand the Request

Determine what the user wants. PostHog supports these categories:

| Category | When to use | Script |
|----------|-------------|--------|
| **Analytics queries** | Event counts, pageviews, user behavior, funnels, trends | `posthog_query.py` |
| **CRUD operations** | Feature flags, dashboards, insights, cohorts, experiments | `posthog_api.py` |

Read the references as needed:
> See [hogql-reference.md](references/hogql-reference.md) for HogQL syntax, functions, and query patterns.
> See [api-endpoints.md](references/api-endpoints.md) for all available API endpoints and request formats.
> See [example-queries.md](references/example-queries.md) for ready-to-use analytics query examples.

---

## Step 3 — Execute

### For Analytics Queries (HogQL)

Use the query script to run HogQL queries:

```bash
SKILL_DIR="$(dirname "$(find .claude/skills/posthog -name SKILL.md -print -quit)")" && \
python3 "$SKILL_DIR/scripts/posthog_query.py" --query "SELECT event, count() FROM events GROUP BY event ORDER BY count() DESC LIMIT 10"
```

For multi-line queries, use a config file:

```bash
SKILL_DIR="$(dirname "$(find .claude/skills/posthog -name SKILL.md -print -quit)")" && \
cat > /tmp/ph_query.json <<'QUERYEOF'
{
  "query": "SELECT toDate(timestamp) AS day, count() AS pageviews FROM events WHERE event = '$pageview' AND timestamp > now() - interval 30 day GROUP BY day ORDER BY day",
  "format": "table"
}
QUERYEOF
python3 "$SKILL_DIR/scripts/posthog_query.py" --config /tmp/ph_query.json
```

### For CRUD Operations (API)

Use the API script for creating, reading, updating, and deleting resources:

```bash
SKILL_DIR="$(dirname "$(find .claude/skills/posthog -name SKILL.md -print -quit)")" && \
python3 "$SKILL_DIR/scripts/posthog_api.py" --method GET --path "feature_flags/"
```

For POST/PATCH with a body:

```bash
SKILL_DIR="$(dirname "$(find .claude/skills/posthog -name SKILL.md -print -quit)")" && \
cat > /tmp/ph_body.json <<'BODYEOF'
{
  "key": "new-feature",
  "name": "New Feature",
  "active": true,
  "filters": {"groups": [{"rollout_percentage": 50}]}
}
BODYEOF
python3 "$SKILL_DIR/scripts/posthog_api.py" --method POST --path "feature_flags/" --body /tmp/ph_body.json
```

---

## Step 4 — Present Results

When showing results to the user:

1. **For analytics queries**: Format as a readable table or summary. Highlight key metrics.
2. **For CRUD operations**: Confirm what was created/updated/deleted. Show the resource ID.
3. **For errors**: Check the error status code against the reference and suggest fixes.

If the user asks for something not covered by HogQL or the API, check the [api-endpoints.md](references/api-endpoints.md) reference for the correct endpoint.

---

## Key Rules

- **Always use Python stdlib only** — no `requests`, no `pip install`
- **Use HogQL for analytics** — the Events endpoint is deprecated
- **Use `@current` shortcut** — works in place of project ID for most endpoints
- **Soft delete only** — PostHog uses `PATCH {"deleted": true}`, never HTTP DELETE
- **Pagination** — use `limit` and `offset` params; session recordings use `has_next` boolean
