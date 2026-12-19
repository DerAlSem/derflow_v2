---
id: DF-78
title: >-
  Обновить плагины superpowers 7.1.0 и ponytail 5.4.0,
  make-interfaces-feel-better до апстрима
status: In Progress
assignee:
  - '@df-78/plugins-agents'
created_date: '2026-12-19T14:58:10Z'
updated_date: '2026-12-19T15:25:47Z'
field_updated_at:
  status: '2026-12-19T15:23:03.545Z'
  assignee: '2026-12-19T15:23:03.545Z'
  content: '2026-12-19T15:25:47.886Z'
labels: []
dependencies: []
ordinal: 81000
workflow_history:
  - at: '2026-12-19T14:58:12Z'
    status: To Do
  - at: '2026-12-19T15:23:03Z'
    from: To Do
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Решение владельца 19.12.2026 по DF-77. superpowers 7.0.2→7.1.0, ponytail 5.3.3→5.4.0 через /plugin; make-interfaces-feel-better — рецепт из core/agents/VENDOR.md.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Апстрим make-interfaces-feel-better переписан 18.12.2026 (#11): SKILL.md 4,5 КБ против наших 11,8 КБ, новые файлы feedback.md, interactions.md, review.md. Наш рецепт обновления в VENDOR.md устарел: список файлов другой. Сохранить локальную строку disable-model-invocation: true во фронтматтере (скилл скрыт из листинга нарочно).

19.12: ponytail 5.4.0 и make-interfaces-feel-better сделаны. superpowers 7.1.0 marketplace не отдаёт (update → latest 7.0.2, даже после marketplace update и /reload-plugins) — ждём публикации, повторить позже.
<!-- SECTION:NOTES:END -->
