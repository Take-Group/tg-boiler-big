---
name: TG Boiler Big — cel i zasady projektu
description: Boilerplate do kodowania z AI dla osób nietechnicznych. Docker-only, SOLID, max 600 linii, pytaj zamiast zgaduj.
type: project
---

TG Boiler Big to boilerplate do kodowania z pomocą AI (Claude Code, Codex). Użytkownicy to osoby nietechniczne.

**Why:** Osoby nietechniczne nie wiedzą jak poruszać się po kodzie — projekt musi być idioto-odporny, dobrze zorganizowany i czytelny.

**How to apply:**
- Zawsze pytaj użytkownika o szczegóły zamiast zgadywać intencje
- Uruchamianie wyłącznie przez Docker — jedyny sposób to `docker compose up -d --build` z katalogu głównego (jeden `Dockerfile`, jeden `compose.yaml`, Postgres jako jedyny serwis z danymi)
- Zasady SOLID w całym kodzie
- Max 600 linii na plik
- AI nigdy nie tworzy ani nie modyfikuje testów automatycznych, ich konfiguracji ani frameworków
- Przed zgłoszeniem gotowości: uruchom lintery i ręcznie zweryfikuj endpoint/job w Dockerze
- Szczegóły stacku w `backend/AGENTS.md` i `frontend/AGENTS.md`
