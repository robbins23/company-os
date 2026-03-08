# HogQL Reference

HogQL is PostHog's SQL-like query language for analyzing events. It runs via the `/api/projects/{project_id}/query/` endpoint.

---

## Basic Syntax

```sql
SELECT column1, column2, aggregate()
FROM events
WHERE condition
GROUP BY column1
ORDER BY column1 DESC
LIMIT 100
```

## Available Tables

| Table | Description |
|-------|-------------|
| `events` | All tracked events (primary table) |
| `persons` | User profiles and properties |
| `groups` | Group analytics data |
| `session_replay_events` | Session recording metadata |
| `cohort_people` | Cohort membership |
| `person_distinct_ids` | Mapping of distinct IDs to persons |

## Event Fields

| Field | Type | Description |
|-------|------|-------------|
| `event` | String | Event name (e.g., `$pageview`, `$autocapture`, custom events) |
| `timestamp` | DateTime | When the event occurred |
| `distinct_id` | String | User's distinct ID |
| `person_id` | UUID | Internal person UUID |
| `properties` | Object | Event properties (access via `properties.key` or `properties.$key`) |
| `person` | Object | Person properties (access via `person.properties.key`) |
| `elements_chain` | String | Element chain for autocapture events |
| `created_at` | DateTime | When the event was ingested |
| `uuid` | UUID | Unique event ID |

## Common Properties

| Property | Description |
|----------|-------------|
| `properties.$current_url` | Page URL |
| `properties.$pathname` | URL path |
| `properties.$referrer` | Referrer URL |
| `properties.$referring_domain` | Referrer domain |
| `properties.$browser` | Browser name |
| `properties.$os` | Operating system |
| `properties.$device_type` | Desktop, Mobile, Tablet |
| `properties.$screen_height` | Screen height |
| `properties.$screen_width` | Screen width |
| `properties.utm_source` | UTM source |
| `properties.utm_medium` | UTM medium |
| `properties.utm_campaign` | UTM campaign |

## Person Properties

Access via `person.properties.key`:

```sql
SELECT person.properties.email, person.properties.name
FROM events
WHERE person.properties.email IS NOT NULL
LIMIT 10
```

## Aggregate Functions

| Function | Description |
|----------|-------------|
| `count()` | Count rows |
| `count(DISTINCT expr)` | Count unique values |
| `sum(expr)` | Sum values |
| `avg(expr)` | Average |
| `min(expr)` | Minimum |
| `max(expr)` | Maximum |
| `uniq(expr)` | Approximate unique count (faster than `count(DISTINCT)`) |
| `uniqExact(expr)` | Exact unique count |

## Date/Time Functions

| Function | Description |
|----------|-------------|
| `now()` | Current timestamp |
| `today()` | Current date |
| `toDate(timestamp)` | Extract date from timestamp |
| `toStartOfDay(timestamp)` | Start of day |
| `toStartOfWeek(timestamp)` | Start of week (Monday) |
| `toStartOfMonth(timestamp)` | Start of month |
| `toStartOfHour(timestamp)` | Start of hour |
| `dateDiff('unit', start, end)` | Difference between dates |
| `dateAdd(unit, amount, date)` | Add to date |
| `formatDateTime(ts, 'fmt')` | Format datetime |

### Interval Syntax

```sql
-- Relative time ranges
WHERE timestamp > now() - interval 7 day
WHERE timestamp > now() - interval 1 month
WHERE timestamp > now() - interval 24 hour
WHERE timestamp BETWEEN '2026-01-01' AND '2026-01-31'
```

## String Functions

| Function | Description |
|----------|-------------|
| `like(str, pattern)` | Pattern match (use `%` wildcard) |
| `notLike(str, pattern)` | Negated pattern match |
| `match(str, regex)` | Regex match |
| `extract(str, regex)` | Extract regex match |
| `lower(str)` | Lowercase |
| `upper(str)` | Uppercase |
| `trim(str)` | Trim whitespace |
| `substring(str, offset, length)` | Substring |
| `concat(str1, str2, ...)` | Concatenate |
| `replaceAll(str, from, to)` | Replace all occurrences |

## Conditional Functions

```sql
-- CASE/WHEN
SELECT
  CASE
    WHEN properties.$device_type = 'Desktop' THEN 'desktop'
    WHEN properties.$device_type = 'Mobile' THEN 'mobile'
    ELSE 'other'
  END AS device_category,
  count()
FROM events
GROUP BY device_category

-- if(condition, then, else)
SELECT if(properties.$os = 'iOS', 'apple', 'other') AS platform, count()
FROM events GROUP BY platform

-- multiIf for multiple conditions
SELECT multiIf(
  properties.$browser = 'Chrome', 'Chrome',
  properties.$browser = 'Firefox', 'Firefox',
  'Other'
) AS browser, count()
FROM events GROUP BY browser
```

## JSON Access

```sql
-- Access nested JSON properties
SELECT
  properties.$current_url,
  properties.custom_field,
  JSONExtractString(properties, 'nested', 'key')
FROM events
LIMIT 10
```

## Window Functions

```sql
SELECT
  distinct_id,
  event,
  timestamp,
  row_number() OVER (PARTITION BY distinct_id ORDER BY timestamp) AS event_number
FROM events
WHERE timestamp > now() - interval 7 day
LIMIT 100
```

## Subqueries

```sql
SELECT avg(event_count) AS avg_events_per_user
FROM (
  SELECT distinct_id, count() AS event_count
  FROM events
  WHERE timestamp > now() - interval 30 day
  GROUP BY distinct_id
)
```

## Notes

- The `events` table is the primary source for all analytics queries
- Use `properties.key` syntax (dot notation) for top-level properties
- `$` prefix denotes PostHog built-in properties (`$pageview`, `$current_url`, etc.)
- Custom event names have no prefix
- `person_id` links events to persons for cross-session analysis
- Results are limited to 10,000 rows by default — always use `LIMIT`
- Use `uniq()` instead of `count(DISTINCT)` for better performance on large datasets
