---
id: DF-78
title: >-
  Обновить плагины superpowers 7.1.0 и ponytail 5.4.0,
  make-interfaces-feel-better до апстрима
status: Backlog
assignee: []
created_date: '2026-12-19T14:58:10Z'
updated_date: '2027-01-01T09:00:46Z'
field_updated_at:
  status: '2027-01-01T09:00:46.424Z'
  assignee: '2027-01-01T09:00:46.039Z'
  content: '2027-01-01T09:00:46.424Z'
due_date: '2027-01-15'
labels: []
dependencies: []
ordinal: 81000
workflow_history:
  - at: '2026-12-19T14:58:12Z'
    status: To Do
  - at: '2026-12-19T15:23:03Z'
    from: To Do
    status: In Progress
  - at: '2027-01-01T09:00:46Z'
    from: In Progress
    status: To Do
  - at: '2027-01-01T09:00:46Z'
    from: To Do
    status: Backlog
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Решение владельца 19.12.2026 по DF-77. superpowers 7.0.2→7.1.0, ponytail 5.3.3→5.4.0 через /plugin; make-interfaces-feel-better — рецепт из core/agents/VENDOR.md.

**Почему не сейчас:** остался только superpowers. 01.01.2027: тег v7.1.0 в апстриме есть, а official marketplace закреплён на sha v7.0.2. Проба ждёт смены пина.

```when
match: (?m)^PIN (?!22f0b463)[0-9a-f]{40}$
---
gh api repos/anthropics/claude-plugins-official/contents/.claude-plugin/marketplace.json -H 'Accept: application/vnd.github.raw' | python3 -c 'import json,sys;print("PIN",[p for p in json.load(sys.stdin)["plugins"] if p["name"]=="superpowers"][0]["source"]["sha"])'
```
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Апстрим make-interfaces-feel-better переписан 18.12.2026 (#11): SKILL.md 4,5 КБ против наших 11,8 КБ, новые файлы feedback.md, interactions.md, review.md. Наш рецепт обновления в VENDOR.md устарел: список файлов другой. Сохранить локальную строку disable-model-invocation: true во фронтматтере (скилл скрыт из листинга нарочно).

19.12: ponytail 5.4.0 и make-interfaces-feel-better сделаны. superpowers 7.1.0 marketplace не отдаёт (update → latest 7.0.2, даже после marketplace update и /reload-plugins) — ждём публикации, повторить позже.

01.01.2027: marketplace update + plugin update → latest 7.0.2. Замок снят, перенесено в Backlog.
<!-- SECTION:NOTES:END -->
