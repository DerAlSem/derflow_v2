---
id: DF-79
title: Удалить плагин self-learning из enabledPlugins и extraKnownMarketplaces
status: Done
assignee:
  - '@df-78/plugins-agents'
created_date: '2026-12-19T14:58:12Z'
updated_date: '2026-12-19T15:26:35Z'
field_updated_at:
  status: '2026-12-19T15:26:35.562Z'
  assignee: '2026-12-19T15:25:52.875Z'
  content: '2026-12-19T15:26:33.883Z'
labels: []
dependencies: []
ordinal: 82000
workflow_history:
  - at: '2026-12-19T14:58:15Z'
    status: To Do
  - at: '2026-12-19T15:25:52Z'
    from: To Do
    status: In Progress
  - at: '2026-12-19T15:26:24Z'
    checked: {ac: [1, 2]}
  - at: '2026-12-19T15:26:35Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Решение владельца 19.12.2026 по DF-77. Сначала сверить ссылки в derflow/_capture.md.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 self-learning убран из enabledPlugins и extraKnownMarketplaces в живом и эталонном settings.json
- [x] #2 ссылки в _capture.md и VENDOR.md сверены и поправлены
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Дока не менялась: плагин снят, поведение не менялось
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Сделано: плагин убран из обоих settings.json, ссылки в _capture.md и VENDOR.md поправлены. НЕ тронуто: SKILL.md:165 упоминает self-learning (правка роутера — через RED).
<!-- SECTION:FINAL_SUMMARY:END -->
