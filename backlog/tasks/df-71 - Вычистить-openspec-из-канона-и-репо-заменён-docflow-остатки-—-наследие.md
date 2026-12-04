---
id: DF-71
title: 'Вычистить openspec из канона и репо: заменён docflow, остатки — наследие'
status: In Progress
assignee:
  - '@main'
created_date: '2026-12-04T04:51:11Z'
updated_date: '2026-12-04T09:47:21Z'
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
- [ ] #1 Список остатков openspec в каноне составлен и разобран: удалить / переписать на docflow
- [ ] #2 Миграция openspec/ в каждом из 8 репо решена владельцем: перенос в backlog или архив; репо вне derflow не тронуты без его слова
- [ ] #3 Канон не ссылается на openspec; check.py и install.sh --check чисты
<!-- AC:END -->
