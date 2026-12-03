---
id: DF-62
title: >-
  main-tree-guard.py: derflow не объявил readonly-root — влитие из корня идёт
  мимо сторожа, land.sh в репо нет
status: Done
assignee:
  - '@claude'
created_date: '2026-12-02T11:29:50Z'
updated_date: '2026-12-03T19:45:28Z'
labels: []
dependencies: []
ordinal: 61000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Сторож `core/hooks/main-tree-guard.py` действует только в репо с отслеживаемым маркером `.claude/readonly-root`. derflow маркер не объявил, а стартовый хук zcode зовёт корень «только для чтения». Своего `scripts/land.sh` в репо нет, и влитие веток идёт руками: `cd <корень> && git merge --ff-only <sha>` — по журналу `main` пять таких случаев за три дня (DF-55, DF-57, DF-59, DF-60; 30.11–02.12.2026), сторож пропустил каждый: тот же вход вручную — rc=0 (замер C·60.4, 02.12.2026). Правило живёт строкой хука, без кода.

Решение владельца 02.12.2026: отдельная задача. Выбор открыт: объявить маркер и завести `land.sh` под ствол `main` (текст отказа сторожа сегодня зовёт `develop`) — или признать ручной ff-only нормой для derflow и поправить строку стартового хука.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Решение владельца записано в задаче: маркер с land.sh — или ручной ff-only как норма derflow.
- [x] #2 По решению: либо git merge и git commit с целью в корне из сессии ворктри отклонены сторожем кодом 2, либо стартовый хук больше не зовёт корень только для чтения.
- [x] #3 В каноне записан способ влития ветки в main derflow, и на этой задаче он исполнен.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Решение владельца 03.12.2026: ручной ff-only — норма, land.sh и маркер не заводятся.
2. stale-root.py: хвост «Корень только для чтения» — только при маркере .claude/readonly-root; иначе нейтральный хвост.
3. check-stale-root.py: фикстуры без маркера и с маркером.
4. CLAUDE.md репо: способ влития в main записан.
5. Исполнить на этой задаче.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Решение владельца 03.12.2026: вариант 1 — ручной git merge --ff-only норма derflow; маркер readonly-root и land.sh не заводим.

03.12.2026. Ветка zt-df62 влита в main ручным git merge --ff-only (516b1c7) — способ из CLAUDE.md исполнен на этой задаче. check-stale-root.py ✅ все пробы, включая новую (маркер → хвост «только для чтения», без маркера — нейтральный). Сторож main-tree-guard.py не менялся: без маркера он молчит.

Дока не менялась: канон — CLAUDE.md репо; доки о хвосте стартового хука нет
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: ничего. Сделано: решение владельца (ручной ff-only — норма, land.sh и маркер не заводим) записано; стартовый хук stale-root.py зовёт корень «только для чтения» лишь у репо с маркером, у derflow велит проверить параллельные сессии; способ влития записан в CLAUDE.md репо и исполнен на этой задаче (zt-df62 → main, ff-only). Проверено: check-stale-root.py зелёный с новой пробой. НЕ проверено: сторож main-tree-guard.py на репо с маркером не гонялся — не менялся.
<!-- SECTION:FINAL_SUMMARY:END -->
