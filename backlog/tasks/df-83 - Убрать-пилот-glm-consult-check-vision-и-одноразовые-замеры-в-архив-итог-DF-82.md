---
id: DF-83
title: >-
  Убрать пилот glm-consult, check-vision и одноразовые замеры в архив (итог
  DF-82)
status: Done
assignee:
  - '@df-83/archive-pilots'
created_date: '2026-12-19T19:14:37Z'
updated_date: '2026-12-19T19:16:14Z'
field_updated_at:
  status: '2026-12-19T19:16:14.438Z'
  assignee: '2026-12-19T19:14:51.140Z'
  content: '2026-12-19T19:16:13.219Z'
labels: []
dependencies: []
ordinal: 86000
workflow_history:
  - at: '2026-12-19T19:14:41Z'
    status: To Do
  - at: '2026-12-19T19:14:51Z'
    from: To Do
    status: In Progress
  - at: '2026-12-19T19:16:11Z'
    checked: {ac: [1, 2, 3]}
  - at: '2026-12-19T19:16:14Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Решение владельца 19.12.2026 по отчёту DF-82: glm.sh не нужна (работа идёт через dispatch) — снять glm.sh, consult.sh, hooks/consult-receipt.py с регистрациями; check-vision.py — текущая GLM видит картинки; cost.py, context-spend.py, cacheread-mix.py, session-anatomy.py, toolcarry.py(+bite), memo.py(+bite), profile.sh, pdf-text.sh — в архив.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 consult.sh, consult-receipt.py и его регистрации сняты (эталон claude, kimi-code, живой settings.json)
- [x] #2 check-vision и замеры (cost, context-spend, cacheread-mix, session-anatomy, toolcarry, memo, profile, pdf-text) в archive/scripts/; доки doc-3/7/9 с пометкой
- [x] #3 check.py: новых находок нет
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Дока не менялась: снятие инструментов, доки поправлены в коммите
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Сделано по решению владельца 19.12: сняты consult.sh и хук consult-receipt с регистрациями; 11 файлов в archive/scripts/. glm.sh оставлена: на неё опирается hand.sh:405 (ребёнок на GLM при родителе на GLM); комментарии в glm.sh про consult.sh устарели. НЕ проверено: install.sh --check после влития — из корня.
<!-- SECTION:FINAL_SUMMARY:END -->
