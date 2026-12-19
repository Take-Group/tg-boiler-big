---
name: Git workflow — commit prosto na main
description: Commit i push bezpośrednio na main. Nie twórz gałęzi ani PR-ów bez wyraźnej prośby.
type: feedback
---

**Commituj i pushuj bezpośrednio na `main`.** Nie zakładaj gałęzi roboczych ani
pull requestów, jeśli użytkownik nie poprosił o to wprost.

**Why:** użytkownik pracuje sam, review przez PR jest tu zbędnym narzutem.

**How to apply:**
- „zrób commit" / „wypchnij" = `git commit` + `git push origin main`.
- Nie pytaj przy tym o PR, nie proponuj gałęzi.
- Commituj **tylko** wtedy, gdy użytkownik o to poprosi.
