# TG Boiler Big Frontend

## Stack

| Warstwa       | Technologia                                              |
| ------------- | -------------------------------------------------------- |
| Runtime       | Bun                                                      |
| Framework     | Astro 7, SSR (`@astrojs/node`, standalone)               |
| Język         | TypeScript 6                                             |
| UI            | komponenty `.astro`; React 19 tylko w wyspach (`client:*`) |
| Style         | Tailwind CSS 4, tokeny w `src/styles/global.css`         |
| Ikony         | `@lucide/astro`                                          |

## Mapa

| Ścieżka | Co tam jest |
|---|---|
| `src/pages/` | strony; plik = adres (`users.astro` to `/users`) |
| `src/pages/api/[...path].ts` | przekazuje `/api/*` z przeglądarki do backendu, nie ruszaj |
| `src/layouts/AdminLayout.astro` | szkielet panelu: menu, nagłówek, treść |
| `src/components/` | komponenty `.astro`; `Sidebar.astro` trzyma pozycje menu |
| `src/components/islands/` | komponenty React, które działają w przeglądarce |
| `src/lib/api.ts` | `apiFetch()`: zapytania do backendu z serwera Astro |
| `src/lib/date-time.ts` | `formatDateTime()` w czasie polskim |
| `src/middleware.ts` | nagłówki odpowiedzi: `nosniff`, brak współdzielonego cache |

`src/components/islands/ExampleJob.tsx` to przykład wyspy z kolejką zadań.
Usuń go razem z `backend/app/api/example.py`.

## Uruchomienie (jedyny wspierany sposób)

```bash
docker compose up -d --build
```

Frontend nie ma własnego `Dockerfile` ani compose. Główny `Dockerfile` buduje
go w etapie `frontend-build` (`bun run build`), a target `frontend` dostaje
sam katalog `dist/` i binarkę Bun, bez `node_modules`.

**Nie ma hot-reloadu.** Po zmianie w `src/` przebuduj: `docker compose up -d --build frontend`.

Frontend działa pod http://localhost:3000. Jeśli port jest zajęty przez inną
aplikację, nie zabijaj jej. Zmień port zgodnie z procedurą w głównym [AGENTS.md](../AGENTS.md).

Sprawdzenie kodu przed zgłoszeniem gotowości:
```bash
cd frontend && bun install && bun run check && bun run build
```

## Zasady kodowania

### Astro najpierw, React tylko tam, gdzie trzeba
- Strona i komponent bez interakcji to `.astro`: renderuje się na serwerze i nie wysyła JavaScriptu.
- Wyspa React (`src/components/islands/`, `client:load` albo `client:visible`) tylko dla formularzy
  z walidacją na żywo, odświeżanych tabel, okien dialogowych.
- Prosty przełącznik (menu, rozwijana sekcja) to `<script>` w komponencie `.astro`, nie wyspa.

### Pozostałe
- Komponenty korzystają z `src/lib/`, nie z ręcznych `fetch` rozsianych po kodzie.
- SOLID, limit 600 linii na plik i testy: główny [AGENTS.md](../AGENTS.md).
