# PostHog Analytics Skill

Query product analytics, manage feature flags, analyze user behavior, and more — directly from Claude Code using the native PostHog API.

## Setup

### 1. Set Environment Variables

```bash
export POSTHOG_API_KEY="phx_your_personal_api_key"
export POSTHOG_PROJECT_ID="12345"
export POSTHOG_HOST="https://us.posthog.com"
```

| Variable | How to get it |
|----------|---------------|
| `POSTHOG_API_KEY` | PostHog → Settings → Personal API Keys → Create (starts with `phx_`) |
| `POSTHOG_PROJECT_ID` | PostHog → Settings → Project → Project ID (integer) |
| `POSTHOG_HOST` | `https://us.posthog.com` (US), `https://eu.posthog.com` (EU), or your self-hosted URL |

### 2. No Dependencies Required

All scripts use Python stdlib only (`urllib.request`, `json`, `os`). No `pip install` needed.

## Skill Structure

```
posthog/
├── SKILL.md                          # Workflow instructions for Claude
├── README.md                         # This file
├── scripts/
│   ├── posthog_query.py              # Run HogQL analytics queries
│   └── posthog_api.py                # CRUD operations (flags, dashboards, etc.)
├── references/
│   ├── hogql-reference.md            # HogQL syntax, functions, fields
│   ├── api-endpoints.md              # All PostHog API endpoints
│   └── example-queries.md            # Ready-to-use query examples
└── evals/
    └── evals.json                    # Test cases for skill evaluation
```

## Usage Examples

### Run a HogQL Query

```bash
python3 scripts/posthog_query.py --query "SELECT event, count() FROM events GROUP BY event ORDER BY count() DESC LIMIT 10"
```

### Get Daily Active Users

```bash
python3 scripts/posthog_query.py --query "SELECT toDate(timestamp) AS day, count(DISTINCT person_id) AS dau FROM events WHERE timestamp > now() - interval 30 day GROUP BY day ORDER BY day"
```

### List Feature Flags

```bash
python3 scripts/posthog_api.py --method GET --path "feature_flags/"
```

### Create a Feature Flag

```bash
python3 scripts/posthog_api.py --method POST --path "feature_flags/" --json '{"key":"my-flag","name":"My Flag","active":true,"filters":{"groups":[{"rollout_percentage":50}]}}'
```

### Output Formats

The query script supports three output formats:

```bash
# ASCII table (default)
python3 scripts/posthog_query.py --query "..." --format table

# JSON
python3 scripts/posthog_query.py --query "..." --format json

# CSV
python3 scripts/posthog_query.py --query "..." --format csv
```

## What This Skill Covers

| Category | Examples |
|----------|----------|
| **Analytics (HogQL)** | Pageviews, DAU/WAU/MAU, funnels, retention, top events, traffic sources |
| **Feature Flags** | Create, list, update, toggle, rollout percentage, user targeting |
| **Dashboards** | Create, list, update dashboards |
| **Insights** | Trends, funnels, retention insights |
| **Cohorts** | User segments based on behavior |
| **Session Recordings** | List and inspect user sessions |
| **Experiments** | A/B tests |
| **Annotations** | Timestamp markers for releases/incidents |
| **Surveys** | In-app feedback collection |

## References

- [PostHog API Docs](https://posthog.com/docs/api)
- [HogQL Documentation](https://posthog.com/docs/hogql)
- [Feature Flags](https://posthog.com/docs/feature-flags)
- [Session Replay](https://posthog.com/docs/session-replay)
- [Experiments](https://posthog.com/docs/experiments)
