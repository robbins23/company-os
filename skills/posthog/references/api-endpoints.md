# PostHog API Endpoints Reference

All paths are relative to `{POSTHOG_HOST}/api/`. Project-scoped paths include `/projects/{project_id}/`.

## Table of Contents

- [Authentication](#authentication)
- [Organization & Project](#organization--project)
- [Query (HogQL)](#query-hogql--primary-analytics)
- [Persons](#persons)
- [Dashboards](#dashboards)
- [Insights](#insights)
- [Feature Flags](#feature-flags)
- [Cohorts](#cohorts)
- [Actions](#actions)
- [Session Recordings](#session-recordings)
- [Annotations](#annotations)
- [Surveys](#surveys)
- [Experiments](#experiments)
- [Event & Property Definitions](#event--property-definitions)
- [Pagination](#pagination)
- [Error Codes](#error-codes)

---

## Authentication

All requests require:

```
Authorization: Bearer {POSTHOG_API_KEY}
```

For POST/PATCH requests, also include:

```
Content-Type: application/json
```

---

## Organization & Project

| Method | Path | Description |
|--------|------|-------------|
| GET | `/organizations/@current/` | Current organization details |
| GET | `/projects/` | List all projects |
| GET | `/projects/@current/` | Current project details |
| GET | `/users/@me/` | Current user profile |

---

## Query (HogQL) — Primary Analytics

| Method | Path | Description |
|--------|------|-------------|
| POST | `/projects/{id}/query/` | Run a HogQL query |

**Body:**

```json
{
  "query": {
    "kind": "HogQLQuery",
    "query": "SELECT event, count() FROM events GROUP BY event LIMIT 10"
  }
}
```

**Response:**

```json
{
  "columns": ["event", "count()"],
  "results": [["$pageview", 140504]],
  "types": [["event", "String"], ["count()", "UInt64"]]
}
```

---

## Persons

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/persons/?limit=10` | List persons |
| GET | `/projects/{id}/persons/{uuid}/` | Get person by UUID |

**Response fields:** `id`, `uuid`, `name`, `is_identified`, `distinct_ids`, `properties`

---

## Dashboards

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/dashboards/` | List dashboards |
| GET | `/projects/{id}/dashboards/{dashboard_id}/` | Get dashboard |
| POST | `/projects/{id}/dashboards/` | Create dashboard |
| PATCH | `/projects/{id}/dashboards/{dashboard_id}/` | Update dashboard |

**Create body:** `{"name": "...", "description": "..."}`

---

## Insights

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/insights/?limit=10` | List insights |
| GET | `/projects/{id}/insights/{insight_id}/` | Get insight |
| POST | `/projects/{id}/insights/` | Create insight |
| PATCH | `/projects/{id}/insights/{insight_id}/` | Update insight |

**Create Trends Insight:**

```json
{
  "name": "Daily Active Users",
  "query": {
    "kind": "InsightVizNode",
    "source": {
      "kind": "TrendsQuery",
      "series": [{"kind": "EventsNode", "event": "$pageview", "math": "dau"}],
      "interval": "day",
      "dateRange": {"date_from": "-30d"}
    }
  }
}
```

---

## Feature Flags

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/feature_flags/` | List flags |
| GET | `/projects/{id}/feature_flags/{flag_id}/` | Get flag |
| POST | `/projects/{id}/feature_flags/` | Create flag |
| PATCH | `/projects/{id}/feature_flags/{flag_id}/` | Update flag |
| PATCH | `/projects/{id}/feature_flags/{flag_id}/` | Delete (soft) — `{"deleted": true}` |

**Create body:**

```json
{
  "key": "my-feature-flag",
  "name": "My Feature Flag",
  "active": true,
  "filters": {
    "groups": [{"rollout_percentage": 100}]
  }
}
```

**Rollout to specific properties:**

```json
{
  "key": "beta-feature",
  "name": "Beta Feature",
  "active": true,
  "filters": {
    "groups": [{
      "properties": [{"key": "email", "value": ["user@example.com"], "type": "person", "operator": "exact"}],
      "rollout_percentage": 100
    }]
  }
}
```

---

## Cohorts

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/cohorts/` | List cohorts |
| GET | `/projects/{id}/cohorts/{cohort_id}/` | Get cohort |
| POST | `/projects/{id}/cohorts/` | Create cohort |
| PATCH | `/projects/{id}/cohorts/{cohort_id}/` | Update cohort |

**Create body:**

```json
{
  "name": "Active Users",
  "groups": [{
    "properties": [{"key": "$pageview", "type": "event", "value": "performed_event"}]
  }]
}
```

---

## Actions

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/actions/` | List actions |
| POST | `/projects/{id}/actions/` | Create action |

**Create body:** `{"name": "Signed Up", "steps": [{"event": "$identify"}]}`

---

## Session Recordings

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/session_recordings/?limit=10` | List recordings |
| GET | `/projects/{id}/session_recordings/{recording_id}/` | Get recording |

**Response fields:** `id`, `distinct_id`, `recording_duration`, `start_time`, `end_time`, `click_count`, `keypress_count`, `start_url`

**Pagination:** Uses `has_next` boolean instead of `count`/`next`/`previous`.

---

## Annotations

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/annotations/` | List annotations |
| POST | `/projects/{id}/annotations/` | Create annotation |

**Create body:**

```json
{
  "content": "New feature launched",
  "date_marker": "2026-02-23T00:00:00Z",
  "scope": "project"
}
```

---

## Surveys

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/surveys/` | List surveys |
| POST | `/projects/{id}/surveys/` | Create survey |

**Create body:**

```json
{
  "name": "NPS Survey",
  "type": "popover",
  "questions": [{"type": "rating", "question": "How likely are you to recommend us?"}]
}
```

---

## Experiments

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/experiments/` | List experiments |
| POST | `/projects/{id}/experiments/` | Create experiment |

**Create body:** `{"name": "Button Color Test", "feature_flag_key": "button-color-test"}`

---

## Event & Property Definitions

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/{id}/event_definitions/?limit=10` | List event definitions |
| GET | `/projects/{id}/property_definitions/?limit=10` | List property definitions |

---

## Pagination

Most endpoints use offset-based pagination:

```
?limit=10&offset=20
```

Response:

```json
{
  "count": 100,
  "next": "https://us.posthog.com/api/projects/{id}/persons/?limit=10&offset=30",
  "previous": "https://us.posthog.com/api/projects/{id}/persons/?limit=10&offset=10",
  "results": [...]
}
```

Session recordings use `has_next` boolean instead.

---

## Error Codes

| Status | Meaning |
|--------|---------|
| 400 | Bad request / malformed body |
| 401 | Invalid or missing API key |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 429 | Rate limited |

### Rate Limits

| Endpoint type | Per minute | Per hour |
|---------------|-----------|----------|
| Analytics (insights, persons, recordings) | 240 | 1,200 |
| HogQL query | — | 120 |
| CRUD (flags, dashboards, etc.) | 480 | 4,800 |

---

## Notes

- Use `@current` as project ID shortcut: `/api/projects/@current/dashboards/`
- Project IDs are integers
- PostHog uses **soft delete**: `PATCH {"deleted": true}`, never HTTP DELETE
- The Events endpoint is deprecated — use the Query endpoint with HogQL
