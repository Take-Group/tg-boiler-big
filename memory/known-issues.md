# Known issues & workarounds

## TypeScript przypięty do 6.x (frontend)
**Nie aktualizuj TypeScript do 7.x.**

`@astrojs/check` 0.9.12 (`bun run check`) wymaga `typescript` `^5 || ^6`.
Odblokować, gdy `@astrojs/check` doda TS 7 do peerDependencies.

## Procrastinate: aktualizacja wymaga migracji

Schemat kolejki tworzy migracja `0002_procrastinate` z pakietu w wersji 3.12.0.
Podbicie `procrastinate` w `pyproject.toml` wymaga nowej migracji, która wykona
pliki z `procrastinate/sql/migrations` między starą a nową wersją. Bez niej
worker może paść na brakującej kolumnie albo funkcji.

## Bun nie obsługuje zagnieżdżonych `overrides`

Ani zagnieżdżona składnia npm (`"minimatch": { "brace-expansion": "..." }`),
ani ścieżkowe `resolutions` w stylu Yarn nie działają — Bun wypisuje
`warn: Bun currently does not support nested "overrides"` i je ignoruje.
Obsługiwane są tylko płaskie `overrides` (jedna wersja na pakiet w całym drzewie).

Konsekwencja: gdy dwie gałęzie drzewa potrzebują **różnych** major wersji tego
samego pakietu (np. `brace-expansion` 1.x dla `minimatch@3` i 5.x dla
`minimatch@10`, o niekompatybilnym kształcie eksportu), płaski override nic nie
da — złamie jedną z gałęzi. Rozwiązanie: **skasuj `bun.lock` i zrób
`bun install` od zera**. `bun update` podbija tylko zależności bezpośrednie
i zostawia przypięte tranzytywne; świeża rozwiązywalność podnosi każdą z nich
do najwyższej wersji mieszczącej się w jej zakresie semver — a łatki
bezpieczeństwa zwykle się w tych zakresach mieszczą.

## Fałszywy alarm: CVE Go w obrazie `postgres`

`docker scout` raportuje dla obrazu `postgres` ~26 podatności w `golang/stdlib
1.24.6`. To artefakt skanowania warstw pośrednich — binarka `gosu` jest
kasowana w naszym `Dockerfile` (`rm /usr/local/bin/gosu`) i **w finalnym
systemie plików nie ma żadnej binarki Go** (zweryfikowane skanem
`find / -xdev -type f -perm -u+x` + `grep go1.`). Nie ma tu czego naprawiać.

## Porty 3000 i 8000 bywają zajęte przez inny projekt

Nie zabijaj cudzego stacku. Procedura zmiany portu jest w `AGENTS.md`
(sekcja „Konflikty portów"), kontekst w `memory/port-conflicts.md`.
