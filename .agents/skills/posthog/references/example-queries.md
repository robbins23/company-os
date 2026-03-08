# PostHog Example Queries

## Table of Contents

- [Event Overview](#event-overview)
- [Pageviews & Traffic](#pageviews--traffic)
- [Users & Retention](#users--retention)
- [Funnels](#funnels)
- [Devices & Browsers](#devices--browsers)
- [Session Analysis](#session-analysis)
- [Feature Flag Analysis](#feature-flag-analysis)
- [Custom Event Analysis](#custom-event-analysis)
- [Performance](#performance)

Ready-to-use HogQL queries for common analytics tasks. Run them with:

```bash
SKILL_DIR="$(dirname "$(find .claude/skills/posthog -name SKILL.md -print -quit)")" && \
python3 "$SKILL_DIR/scripts/posthog_query.py" --query "<QUERY>"
```

---

## Event Overview

### Top events by volume

```sql
SELECT event, count() AS total
FROM events
WHERE timestamp > now() - interval 30 day
GROUP BY event
ORDER BY total DESC
LIMIT 20
```

### Events over time (daily)

```sql
SELECT toDate(timestamp) AS day, count() AS events
FROM events
WHERE timestamp > now() - interval 30 day
GROUP BY day
ORDER BY day
```

### Event breakdown by property

```sql
SELECT event, properties.$browser AS browser, count() AS total
FROM events
WHERE timestamp > now() - interval 7 day
GROUP BY event, browser
ORDER BY total DESC
LIMIT 30
```

---

## Pageviews & Traffic

### Daily pageviews (last 30 days)

```sql
SELECT toDate(timestamp) AS day, count() AS pageviews
FROM events
WHERE event = '$pageview'
  AND timestamp > now() - interval 30 day
GROUP BY day
ORDER BY day
```

### Top pages

```sql
SELECT properties.$pathname AS page, count() AS views
FROM events
WHERE event = '$pageview'
  AND timestamp > now() - interval 7 day
GROUP BY page
ORDER BY views DESC
LIMIT 20
```

### Traffic sources

```sql
SELECT properties.$referring_domain AS referrer, count() AS visits
FROM events
WHERE event = '$pageview'
  AND timestamp > now() - interval 30 day
  AND properties.$referring_domain IS NOT NULL
  AND properties.$referring_domain != ''
GROUP BY referrer
ORDER BY visits DESC
LIMIT 20
```

### UTM campaign breakdown

```sql
SELECT
  properties.utm_source AS source,
  properties.utm_medium AS medium,
  properties.utm_campaign AS campaign,
  count() AS visits
FROM events
WHERE event = '$pageview'
  AND timestamp > now() - interval 30 day
  AND properties.utm_source IS NOT NULL
GROUP BY source, medium, campaign
ORDER BY visits DESC
LIMIT 20
```

---

## Users & Retention

### Daily active users (DAU)

```sql
SELECT toDate(timestamp) AS day, count(DISTINCT person_id) AS dau
FROM events
WHERE timestamp > now() - interval 30 day
GROUP BY day
ORDER BY day
```

### Weekly active users (WAU)

```sql
SELECT toStartOfWeek(timestamp) AS week, count(DISTINCT person_id) AS wau
FROM events
WHERE timestamp > now() - interval 12 week
GROUP BY week
ORDER BY week
```

### Monthly active users (MAU)

```sql
SELECT toStartOfMonth(timestamp) AS month, count(DISTINCT person_id) AS mau
FROM events
WHERE timestamp > now() - interval 12 month
GROUP BY month
ORDER BY month
```

### New users per day

```sql
SELECT toDate(min_ts) AS day, count() AS new_users
FROM (
  SELECT person_id, min(timestamp) AS min_ts
  FROM events
  WHERE timestamp > now() - interval 30 day
  GROUP BY person_id
)
GROUP BY day
ORDER BY day
```

### Power users (most active)

```sql
SELECT
  person.properties.email AS email,
  count() AS total_events,
  count(DISTINCT toDate(timestamp)) AS active_days
FROM events
WHERE timestamp > now() - interval 30 day
  AND person.properties.email IS NOT NULL
GROUP BY email
ORDER BY total_events DESC
LIMIT 20
```

---

## Funnels

### Simple funnel (pageview → signup → purchase)

```sql
SELECT
  count(DISTINCT person_id) AS total_users,
  count(DISTINCT CASE WHEN event = '$pageview' THEN person_id END) AS viewed,
  count(DISTINCT CASE WHEN event = 'signed_up' THEN person_id END) AS signed_up,
  count(DISTINCT CASE WHEN event = 'purchase_completed' THEN person_id END) AS purchased
FROM events
WHERE timestamp > now() - interval 30 day
```

### Conversion rate between steps

```sql
SELECT
  step,
  users,
  round(users * 100.0 / first_value(users) OVER (ORDER BY step_order), 2) AS conversion_pct
FROM (
  SELECT 'Page View' AS step, 1 AS step_order, count(DISTINCT person_id) AS users
  FROM events WHERE event = '$pageview' AND timestamp > now() - interval 30 day
  UNION ALL
  SELECT 'Sign Up' AS step, 2 AS step_order, count(DISTINCT person_id) AS users
  FROM events WHERE event = 'signed_up' AND timestamp > now() - interval 30 day
  UNION ALL
  SELECT 'Purchase' AS step, 3 AS step_order, count(DISTINCT person_id) AS users
  FROM events WHERE event = 'purchase_completed' AND timestamp > now() - interval 30 day
)
ORDER BY step_order
```

---

## Devices & Browsers

### Browser breakdown

```sql
SELECT properties.$browser AS browser, count() AS total
FROM events
WHERE timestamp > now() - interval 30 day
  AND event = '$pageview'
GROUP BY browser
ORDER BY total DESC
LIMIT 10
```

### Device type breakdown

```sql
SELECT properties.$device_type AS device, count(DISTINCT person_id) AS users
FROM events
WHERE timestamp > now() - interval 30 day
GROUP BY device
ORDER BY users DESC
```

### OS breakdown

```sql
SELECT properties.$os AS os, count() AS total
FROM events
WHERE timestamp > now() - interval 30 day
  AND event = '$pageview'
GROUP BY os
ORDER BY total DESC
LIMIT 10
```

---

## Session Analysis

### Average session duration

```sql
SELECT
  avg(dateDiff('second', min_ts, max_ts)) AS avg_session_seconds
FROM (
  SELECT
    distinct_id,
    toStartOfHour(timestamp) AS session_bucket,
    min(timestamp) AS min_ts,
    max(timestamp) AS max_ts
  FROM events
  WHERE timestamp > now() - interval 7 day
  GROUP BY distinct_id, session_bucket
  HAVING dateDiff('second', min_ts, max_ts) > 0
)
```

### Events per session

```sql
SELECT
  avg(event_count) AS avg_events_per_session
FROM (
  SELECT distinct_id, toStartOfHour(timestamp) AS session_bucket, count() AS event_count
  FROM events
  WHERE timestamp > now() - interval 7 day
  GROUP BY distinct_id, session_bucket
)
```

---

## Feature Flag Analysis

### Events by feature flag value

```sql
SELECT
  properties.$feature/my-feature-flag AS flag_value,
  count() AS events,
  count(DISTINCT person_id) AS users
FROM events
WHERE timestamp > now() - interval 7 day
  AND properties.$feature/my-feature-flag IS NOT NULL
GROUP BY flag_value
ORDER BY events DESC
```

---

## Custom Event Analysis

### Custom event trend

```sql
SELECT toDate(timestamp) AS day, count() AS occurrences
FROM events
WHERE event = 'your_custom_event'
  AND timestamp > now() - interval 30 day
GROUP BY day
ORDER BY day
```

### Custom event with property breakdown

```sql
SELECT
  properties.your_property AS prop_value,
  count() AS total,
  count(DISTINCT person_id) AS unique_users
FROM events
WHERE event = 'your_custom_event'
  AND timestamp > now() - interval 30 day
GROUP BY prop_value
ORDER BY total DESC
LIMIT 20
```

---

## Performance

### Hourly event volume (detect spikes)

```sql
SELECT toStartOfHour(timestamp) AS hour, count() AS events
FROM events
WHERE timestamp > now() - interval 48 hour
GROUP BY hour
ORDER BY hour
```

### Identify high-cardinality properties

```sql
SELECT event, count(DISTINCT properties.$current_url) AS unique_urls, count() AS total
FROM events
WHERE timestamp > now() - interval 1 day
GROUP BY event
ORDER BY unique_urls DESC
LIMIT 20
```
