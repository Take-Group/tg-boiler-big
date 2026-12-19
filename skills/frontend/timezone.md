# Skill: Frontend timezone

## What it does
Keeps date formatting in `Europe/Warsaw` on the server and in the browser, whatever the device timezone.

## Files involved
- `frontend/src/lib/date-time.ts`: `formatDateTime()` and `APP_TIME_ZONE`
- `Dockerfile`, `compose.yaml`: `TZ=Europe/Warsaw` for the frontend runtime

## Flow
1. `formatDateTime` passes `timeZone: 'Europe/Warsaw'` and the `pl-PL` locale to `Intl.DateTimeFormat`.
2. The same function works in `.astro` files (server) and in islands (browser).

## How to extend
- Use `formatDateTime` instead of `toLocaleString()`.
- A live clock in an island: render it after mount (`useEffect`), so server and browser output match.
- Keep API timestamps unambiguous: ISO 8601 with an offset or `Z`.
