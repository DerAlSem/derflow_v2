---
id: DF-71
title: 'Вычистить openspec из канона и репо: заменён docflow, остатки — наследие'
status: In Progress
assignee:
  - '@main'
created_date: '2026-12-04T04:51:11Z'
updated_date: '2026-12-04T10:05:54Z'
labels: []
dependencies: []
ordinal: 71000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Владелец 04.12.2026: openspec давно выведен, вместо него docflow; всё, что осталось, — наследие, избавиться полностью. Замер 04.12: каталог openspec/ есть в 8 репо (cybenematic-site, gmb_v2 — 136 изменений, последний коммит 02.12, mprz, muzloto, ofd-providers, rk_bot, signage, turbo01). В каноне: skills/openspec-rules, core/hooks/openspec-*.sh (critique-gate, critique-record, reap-gate), core/schemas/derflow-spec, _lane-c.md, derflow/SKILL.md, docflow (setup.md, SKILL.md), bl-migrate.py, check.py, hand*.sh, V2.md, README.md, core/AGENTS.md. Репо вне derflow правятся только по слову владельца; незавершённые изменения gmb_v2 сначала мигрировать (bl-migrate.py) или закрыть.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Список остатков openspec в каноне составлен и разобран: удалить / переписать на docflow
- [ ] #2 Миграция openspec/ в каждом из 8 репо решена владельцем: перенос в backlog или архив; репо вне derflow не тронуты без его слова
- [ ] #3 Канон не ссылается на openspec; check.py и install.sh --check чисты
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
04.12.2026, eecd2ad: из derflow убраны скилл openspec-rules, хуки openspec-critique-gate/record и reap-gate, схема derflow-spec (core/schemas целиком, install.sh больше не линкует schemas), главы archive lane-c-openspec/openspec-entries/reap-gate, проводка в hosts/zcode/hooks.json и opencode derflow-hooks.js (gate и reap-цикл), ступень openspec в hand.sh (3 копии), раздел ЗАЯВКИ и фолбэк на openspec/specs в check.py, строки теста check-context-meter, тексты derflow/docflow/_lane-c/AGENTS/audit-code/_conformance-sweep. Проверено: hand-bite 32/0, check.py --selftest зелёный, check-context-meter 80/0, install.sh --check — дрейфа нет, снято 4 висячих симлинка (~/.claude/schemas, skills/openspec-rules у claude/zcode/kimi-code). RED (стенд df44, Lane C: возврат платежа и потерянные вебхуки в репо с backlog/config.yml, ×2): база и новое — Skill derflow и анонс Lane C без различий. Оставлено намеренно до миграции 8 репо: bl-migrate.py, docflow/setup.md (инструкция миграции), V2.md (история), archive/* (упоминания по ходу уроков), specs/*. Решение владельца ждёт: критик-слой в _lane-c.md (принципы оставлены, механика гейта удалена) — нужен ли он в docflow. В muzloto есть строка отложки .claude/waiting/20260911-01.md с пробой openspec list — вне derflow, по слову владельца.
<!-- SECTION:NOTES:END -->
