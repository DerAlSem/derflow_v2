---
id: DF-82
title: Аудит скриптов core/scripts и хуков derflow под новые модели
status: Done
assignee:
  - '@df-82/scripts-hooks'
created_date: '2026-12-19T15:11:43Z'
updated_date: '2026-12-19T19:12:13Z'
field_updated_at:
  status: '2026-12-19T19:12:13.511Z'
  assignee: '2026-12-19T19:12:09.679Z'
  content: '2026-12-19T19:12:12.676Z'
labels: []
dependencies: []
ordinal: 85000
workflow_history:
  - at: '2026-12-19T15:11:47Z'
    status: To Do
  - at: '2026-12-19T19:12:09Z'
    from: To Do
    status: In Progress
  - at: '2026-12-19T19:12:11Z'
    checked: {ac: [1, 2]}
  - at: '2026-12-19T19:12:13Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Остаток DF-77 (решение владельца 19.12.2026): ~40 скриптов core/scripts и 9 хуков core/hooks не оценены. Какие закодированы под провалы старых моделей и больше не нужны; canon-budget.py как инструмент.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 каждый скрипт и хук отнесён: оставить / кандидат на снятие / под вопросом, с доводом
- [x] #2 отчёт reports/DF-82.md; удаления не делались — решение владельца
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Дока не менялась: аудит, код не менялся
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Сделано: аудит 40 скриптов и 9 хуков, отчёт ~/dev/derflow/reports/DF-82.md. Ждёт владельца: п.1 consult.sh+consult-receipt (пользуется ли glm.sh как сессией), п.2 check-vision (видит ли текущая GLM картинки), п.3–5 в archive/ одним решением. НЕ проверено: поведение хуков под моделями, частота запусков (счёт по транскриптам шумный).
<!-- SECTION:FINAL_SUMMARY:END -->
