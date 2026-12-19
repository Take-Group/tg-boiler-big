# Skill: Frontend to backend API

## What it does
The frontend talks to the backend in two ways. The browser never calls port 8000 directly.

| Where the code runs | How | Address |
|---|---|---|
| page frontmatter, `.astro` component (server) | `apiFetch()` from `src/lib/api.ts` | `API_INTERNAL_URL` (`http://backend:8000` in compose) |
| React island (browser) | `fetch('/api/...')` | same origin; `src/pages/api/[...path].ts` forwards it to the backend |

The proxy passes method, body, cookies and status as they are. One origin means no CORS and
first-party cookies.

## Files involved
- `src/lib/api.ts`: `apiFetch<T>(path, init)`, throws `ApiError` on a non-2xx answer
- `src/lib/api-proxy.ts`, `src/pages/api/[...path].ts`: the `/api/*` forwarder
- `compose.yaml`: `API_INTERNAL_URL` of the `frontend` service

## Examples
Server side, in a page:
```astro
---
import { apiFetch, ApiError } from '@/lib/api';
let items: Item[] = [];
try {
  items = await apiFetch<Item[]>('/items');
} catch (error) {
  if (!(error instanceof ApiError)) throw error;
}
---
```
Browser side, in an island:
```ts
const response = await fetch('/api/items', {
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ name }),
});
if (!response.ok) throw new Error(`API answered ${response.status}`);
```

## Pitfalls
- `apiFetch` paths start after `/api`: `apiFetch('/items')` calls `/api/items`.
- After a change in the browser (POST from an island), reload server-rendered data with
  `location.reload()` or keep that data in the island.
- Every backend route lives under `/api` (`backend/app/api/router.py`), or the proxy cannot reach it.
