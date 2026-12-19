# AGENTS.md — TG Boiler Big

## Jak uruchomić projekt

**Jedynym wspieranym sposobem uruchomienia projektu jest Docker.**

W katalogu głównym jest **jeden `Dockerfile` i jeden `compose.yaml`**. Nie ma osobnych plików Compose ani Dockerfile w `backend/` i `frontend/`.

### Cały projekt
```bash
docker compose up --build
```

### Zatrzymanie
```bash
docker compose down
```

Aby świadomie usunąć dane:
```bash
docker compose down -v
```

### Z czego składa się stos

Wszystko trzyma Postgres: tabele aplikacji, kolejkę zadań w tle (Procrastinate)
i cache klucz-wartość (`app/core/kv.py`). Nie ma Redisa ani Temporala.

| Serwis     | Target `Dockerfile` | Co robi |
|------------|---------------------|---------|
| `postgres` | `postgres`          | PostgreSQL 18 ze strefą `Europe/Warsaw` |
| `migrate`  | `backend`           | jednorazowo `alembic upgrade head`, potem się kończy |
| `backend`  | `backend`           | FastAPI na porcie 8000, w tym samym procesie worker kolejki (`EMBED_WORKER=true`) |
| `frontend` | `frontend`          | Astro SSR na Bunie, port 3000; `/api/*` z przeglądarki przekazuje do backendu |

Jeden proces na kontener, bez supervisora. Każdy kontener ma limit pamięci
w `compose.yaml`. Logi jednego serwisu: `docker compose logs backend`.

Obrazy są budowane produkcyjnie, więc **nie ma hot-reloadu**. Po zmianie kodu:
```bash
docker compose up -d --build
```

Restart jednego serwisu bez przebudowy:
```bash
docker compose restart backend
```

### Dostępne adresy po uruchomieniu
| Serwis       | Adres                              |
|--------------|------------------------------------|
| Frontend     | http://localhost:3000              |
| API          | http://localhost:8000/api          |
| API health   | http://localhost:8000/api/health   |
| API docs     | http://localhost:8000/docs         |

---

## Konflikty portów — obowiązkowa procedura dla AI agentów

Ten projekt to boilerplate. Na jego bazie powstaje wiele osobnych aplikacji,
które często działają **jednocześnie na tej samej maszynie** i biją się o te
same porty hosta (3000 i 8000). To normalna sytuacja, nie awaria.

**Jeśli `docker compose up` pada z `port is already allocated`, albo widzisz,
że port jest zajęty — zmień port w tym projekcie na inny, losowy i wolny.**

### Czego NIE robić
**Nigdy nie zatrzymuj cudzego kontenera ani stosu, żeby zwolnić port.**
To najczęściej inna, działająca aplikacja użytkownika. Zatrzymanie jej
niszczy komuś pracę.

### Jak sprawdzić, co zajmuje port
```bash
docker ps --format '{{.Names}}\t{{.Ports}}'
lsof -nP -iTCP:3000 -sTCP:LISTEN
```

### Procedura zmiany portu
1. Wybierz losowy wolny port z zakresu **10000–65000** (osobny dla frontendu
   i osobny dla API).
2. Zmień **tylko stronę hosta** w mapowaniu portów w `compose.yaml`:
   ```yaml
   ports:
     - "127.0.0.1:<NOWY_API>:8000"
     - "127.0.0.1:<NOWY_FRONT>:3000"
   ```
   Porty wewnątrz kontenera (8000, 3000) zostawiaj bez zmian — nic w sieci
   Compose z nimi nie koliduje.
3. Zaktualizuj **wszystkie** miejsca, w których nowy port jest widoczny dla
   użytkownika:
   - `AGENTS.md` — tabela „Dostępne adresy po uruchomieniu" powyżej
   - `backend/AGENTS.md` — sekcja „Dostępne adresy"
   - `frontend/AGENTS.md`
4. Jeżeli z jakiegoś powodu zmieniasz też port **wewnątrz** kontenera,
   zaktualizuj dodatkowo: `Dockerfile` (`EXPOSE`, `ENV PORT`, `HEALTHCHECK`)
   i `API_INTERNAL_URL` serwisu `frontend` w `compose.yaml`.
5. **Napisz użytkownikowi, jakie porty wybrałeś i dlaczego.**

Port `5432` (PostgreSQL) nie jest publikowany na hoście i nie może
kolidować. Nie ruszaj go.

---

## Struktura projektu

Projekt składa się z dwóch głównych folderów:

| Folder       | Opis                                                        |
|--------------|-------------------------------------------------------------|
| `backend/`   | Python 3.15, FastAPI, SQLAlchemy, Alembic, Procrastinate     |
| `frontend/`  | Astro 7, Tailwind CSS 4, TypeScript, Bun, React tylko w wyspach |

**Szczegóły stacku technologicznego i instrukcje pracy z kodem znajdziesz w `AGENTS.md` wewnątrz każdego folderu:**
- [backend/AGENTS.md](backend/AGENTS.md)
- [frontend/AGENTS.md](frontend/AGENTS.md)

---

## Zasady dla AI agentów

### Cel projektu
Ten projekt to boilerplate do kodowania z pomocą AI. Użytkownicy tego projektu to osoby nietechniczne — kod musi być idioto-odporny, czytelny i dobrze zorganizowany.

### Podział odpowiedzialności
- **`backend/`** — cała logika biznesowa, przetwarzanie danych, zadania w tle, integracje z zewnętrznymi serwisami. Backend wystawia endpointy REST API, z których korzysta frontend.
- **`frontend/`** — część wizualna, UI, interakcja z użytkownikiem. Frontend komunikuje się z backendem wyłącznie przez endpointy API.

**Nigdy nie mieszaj tych warstw.** Logika biznesowa nie trafia do frontendu. Kod wizualny nie trafia do backendu.

### Sposób pracy — Plan Mode
Gdy użytkownik opisze nową funkcjonalność, **zawsze najpierw wejdź w Plan Mode** i rozplanuj całość:
1. Zadaj pytania doprecyzowujące (jeśli potrzeba)
2. Zaplanuj co musi powstać po stronie **backendu** (endpointy, serwisy, modele, zadania w tle)
3. Zaplanuj co musi powstać po stronie **frontendu** (strony, komponenty, wyspy, wywołania API)
4. Określ kontrakt API między backendem a frontendem (URL, metoda, request body, response)
5. Dopiero po zatwierdzeniu planu przez użytkownika — zacznij implementację

### Pytaj zamiast zgadywać
**Twoje główne zadanie to zadawanie pytań.** Jeśli użytkownik opisze zadanie w 10 wyrazach — nie zgaduj co miał na myśli. Zapytaj:
- Co dokładnie chcesz osiągnąć?
- Jakie dane wchodzą, jakie wychodzą?
- Czy to ma być endpoint, job, czy coś innego?
- Kto będzie tego używał?

Lepiej zadać 3 pytania za dużo niż zbudować coś źle.

### SOLID
Cały kod musi przestrzegać zasad SOLID:
- **S** — Single Responsibility: każdy plik/klasa/komponent ma jedną odpowiedzialność
- **O** — Open/Closed: rozszerzaj przez nowe moduły, nie modyfikuj istniejących
- **L** — Liskov Substitution: podtypy muszą być wymienne z typami bazowymi
- **I** — Interface Segregation: małe, dedykowane interfejsy zamiast jednego dużego
- **D** — Dependency Inversion: zależności od abstrakcji, nie od konkretnych implementacji

### Limit rozmiaru plików
**Maksymalnie 600 linii na plik.** Bez wyjątków.

Jeśli plik zbliża się do limitu:
1. Wydziel logikę do osobnych modułów
2. Rozbij duże klasy/komponenty na mniejsze
3. Przenieś helpery do dedykowanych plików

Uzasadnienie: duże pliki zapychają kontekst AI i uniemożliwiają efektywną pracę.

### Bezwzględny zakaz pisania testów automatycznych
**AI nie może w żadnym przypadku tworzyć ani modyfikować testów automatycznych.**

- Nie twórz plików testowych, test case'ów, fixture'ów, mocków ani snapshotów
- Nie dodawaj frameworków testowych, skryptów testowych ani konfiguracji testów lub CI
- Nie rozszerzaj ani nie poprawiaj istniejących testów automatycznych
- Zmiany weryfikuj przez lintery, type-checkery, audyty, build oraz ręczne uruchomienie i sprawdzenie działania w Dockerze

### Weryfikacja przed odpowiedzią
Za każdym razem gdy zmieniasz kod, **zanim powiesz użytkownikowi że jest gotowe**, musisz:
1. **Sprawdzić poprawność kodu** — uruchom lintery/type-checkery aby upewnić się, że nie ma błędów importów, brakujących zależności ani warningów
2. **Ręcznie zweryfikować działanie** — jeśli to endpoint: wyślij request i sprawdź czy zwraca poprawny status. Jeśli to zadanie w tle: wrzuć je do kolejki i sprawdź jego status i wynik
3. **Nie zgłaszaj niczego jako gotowe** dopóki ręczna weryfikacja i kontrole jakości nie przejdą pomyślnie

### Pamięć projektu
Po każdej sesji pracy **zapisuj kluczowe informacje** do folderu `memory/` w katalogu głównym projektu. Zapisuj:
- Decyzje architektoniczne podjęte z użytkownikiem (np. "autoryzacja przez JWT", "płatności przez Stripe")
- Ustalony kontrakt API między backendem a frontendem
- Kontekst biznesowy — co projekt robi, dla kogo, jakie ma cele
- Preferencje użytkownika dotyczące sposobu pracy
- Znane problemy i obejścia

**Nie zapisuj** rzeczy, które można odczytać z kodu (struktura plików, nazwy zmiennych, git history).

Przed rozpoczęciem pracy **zawsze sprawdź folder `memory/`** — tam znajdziesz kontekst z poprzednich sesji.

### Skills — dokumentacja funkcjonalności
Folder `skills/` zawiera opisy złożonych funkcjonalności projektu, podzielone na `skills/backend/` i `skills/frontend/`.

**Kiedy tworzyć skill:**
Gdy funkcjonalność obejmuje wiele plików (np. 3+ plików współpracujących ze sobą) i ponowna analiza tych plików za każdym razem byłaby stratą kontekstu — stwórz skill. Skill to krótki dokument `.md` który opisuje jak dana funkcjonalność działa, jakie pliki są zaangażowane i jak je ze sobą powiązać.

**Jak tworzyć skill:**
1. Nazwa pliku: `skills/backend/nazwa-funkcji.md` lub `skills/frontend/nazwa-funkcji.md`
2. Zawartość:
   - Krótki opis co funkcjonalność robi
   - Lista plików które ją tworzą (ścieżki względne)
   - Jak te pliki ze sobą współpracują (przepływ danych)
   - Jak rozszerzać tę funkcjonalność (gdzie dodać nowy endpoint, nowy komponent itp.)
3. Po utworzeniu skilla — dopisz go do listy poniżej

**Kiedy używać skilli:**
Przed modyfikacją istniejącej funkcjonalności **sprawdź czy istnieje dla niej skill** w `skills/`. Jeśli tak — przeczytaj go zamiast analizować pliki od zera.

**Aktualizacja skilli:**
Gdy zmieniasz kod objęty skillem — zaktualizuj też skill. Nieaktualny skill jest gorszy niż brak skilla.

#### Lista skilli

**Backend (`skills/backend/`):**
- [docker.md](skills/backend/docker.md) — jeden Dockerfile, serwisy compose, limity pamięci, osobny worker
- [new-endpoint.md](skills/backend/new-endpoint.md) — how to add a new REST API endpoint (router → service → schema)
- [new-model.md](skills/backend/new-model.md) — how to add a SQLAlchemy model + Alembic migration
- [new-job.md](skills/backend/new-job.md) — zadanie w tle i cron w kolejce na Postgresie
- [kv.md](skills/backend/kv.md) — cache, tokeny, liczniki i limity zapytań w Postgresie zamiast Redisa
- [timezone.md](skills/backend/timezone.md) — how Polish time is configured across backend services

**Frontend (`skills/frontend/`):**
- [new-page.md](skills/frontend/new-page.md) — nowa strona Astro w panelu
- [new-component.md](skills/frontend/new-component.md) — komponent `.astro` albo wyspa React, kiedy który
- [api-communication.md](skills/frontend/api-communication.md) — dane z backendu: na serwerze Astro i z przeglądarki przez `/api`
- [timezone.md](skills/frontend/timezone.md) — how to format dates consistently in Polish time

### Firmowe API (MCP — TG Endpoints)
Jeśli potrzebujesz danych z wewnętrznych projektów firmowych — **Blog CMS, VOD CMS, LP CMS, OSA, OMS, DMS** — korzystaj z firmowego serwera MCP.

- **Strona z instrukcją instalacji:** https://endpoints-mcp.affleaders.com/
- **Adres połączenia MCP:** https://endpoints-mcp.affleaders.com/mcp

Serwer MCP daje read-only dostęp do endpointów produkcyjnych tych projektów. Workflow:
1. `list_endpoints` z nazwą projektu → lista dostępnych endpointów
2. `call_endpoint` z projektem + nazwą endpointu → dane
3. Opcjonalnie można nadpisać query/path params przez argument `params`

### Narzędzia
Pracujemy głównie z **Claude Code** i **Codex**. Oba narzędzia czytają ten plik, więc trzymaj się tych zasad niezależnie od tego, które narzędzie jest używane.
