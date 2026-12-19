---
name: Konflikty portów między aplikacjami
description: Porty hosta kolidują między appkami na jednej maszynie: zmieniaj port w tym projekcie, nigdy nie zabijaj cudzego stacku.
type: feedback
---

Jeśli port Dockera jest zajęty, zmień go w tym projekcie na inny, losowy,
i zaktualizuj we wszystkich miejscach, gdzie występuje. Nie zatrzymuj cudzego kontenera.

**Why:** na jednej maszynie działa wiele appek z portami 3000 i 8000. Zatrzymanie
cudzego stosu niszczy komuś pracę.

**How to apply:**
- Procedura: `AGENTS.md`, sekcja „Konflikty portów — obowiązkowa procedura dla AI agentów".
- Losowy wolny port z zakresu 10000–65000, zmieniana tylko strona hosta
  w `compose.yaml`; porty wewnątrz kontenera zostają.
- Zawsze powiedz użytkownikowi, jakie porty wybrałeś.

Powiązane: [[docker-orchestration]]
