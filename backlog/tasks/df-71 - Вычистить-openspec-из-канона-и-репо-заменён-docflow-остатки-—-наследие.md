---
id: DF-71
title: 'Вычистить openspec из канона и репо: заменён docflow, остатки — наследие'
status: Done
assignee:
  - '@main'
created_date: '2026-12-04T04:51:11Z'
updated_date: '2026-12-04T12:12:19Z'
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
- [x] #2 Миграция openspec/ в каждом из 8 репо решена владельцем: перенос в backlog или архив; репо вне derflow не тронуты без его слова
- [x] #3 Канон derflow не ссылается на openspec, кроме bl-migrate.py, главы миграции в docflow/setup.md и V2.md — их удаляет DF-71.2 (AC9); install.sh --check чист
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
04.12.2026, eecd2ad: из derflow убраны скилл openspec-rules, хуки openspec-critique-gate/record и reap-gate, схема derflow-spec (core/schemas целиком, install.sh больше не линкует schemas), главы archive lane-c-openspec/openspec-entries/reap-gate, проводка в hosts/zcode/hooks.json и opencode derflow-hooks.js (gate и reap-цикл), ступень openspec в hand.sh (3 копии), раздел ЗАЯВКИ и фолбэк на openspec/specs в check.py, строки теста check-context-meter, тексты derflow/docflow/_lane-c/AGENTS/audit-code/_conformance-sweep. Проверено: hand-bite 32/0, check.py --selftest зелёный, check-context-meter 80/0, install.sh --check — дрейфа нет, снято 4 висячих симлинка (~/.claude/schemas, skills/openspec-rules у claude/zcode/kimi-code). RED (стенд df44, Lane C: возврат платежа и потерянные вебхуки в репо с backlog/config.yml, ×2): база и новое — Skill derflow и анонс Lane C без различий. Оставлено намеренно до миграции 8 репо: bl-migrate.py, docflow/setup.md (инструкция миграции), V2.md (история), archive/* (упоминания по ходу уроков), specs/*. Решение владельца ждёт: критик-слой в _lane-c.md (принципы оставлены, механика гейта удалена) — нужен ли он в docflow. В muzloto есть строка отложки .claude/waiting/20260911-01.md с пробой openspec list — вне derflow, по слову владельца.

04.12.2026, сверка openspec ↔ Backlog (только чтение, репо не тронуты). gmb_v2: 136 живых изменений; 135 уже имеют задачу (миграция была). По git и tasks.md: A 49 (коммиты в develop, ≥75% пунктов — вероятно выкачено, задача в Backlog), B 41 (спорные), C 29 (коммитов нет), D 17 (задача Done, каталог openspec остался). Причина зависших — миграция: bl-migrate закрывала только при 100% пунктов или влитой ветке хендоффа, «выкачено, но не отмечено» уходило в Backlog/triage (127 задач). Список — .claude/tmp/gmb-triage.md (вне git). Решение владельца 04.12: gmb_v2 отдельным днём — он просматривает A и D, потом закрытие по списку; B построчно, C — в работу или архив. Семь спящих — те же признаки: ВСЕ УЖЕ МИГРИРОВАНЫ (задачи MP/TB/CS/MZ/SN существуют, доки capability есть, specs ≤ доков), openspec/ — остаток. Исключения без задачи: muzloto/two-content-windows (44/49, коммитов нет), rk_bot/add-video-localization-pipeline (0/38, коммит 10.09). Задачи в To Do при ≥90% пунктов и сентябрьских коммитах — mprz MP-1..7 (кроме MP-2, tasks 0/0), turbo01 TB-1..9 (TB-6 Done), cybenematic CS-1/2, signage SN-1..3 (tasks 0/0), muzloto MZ-1/2 — вероятно выкачено, нужен глаз владельца. ofd-providers: живых 0, openspec/ только specs+archive. Строки отложки: mprz 35, turbo01 26, rk_bot 3, muzloto 2 — не трогал. Вывод: «перенос» семи = закрыть/подтвердить зависшие задачи с владельцем и удалить openspec/ (git хранит историю), две заявки без задач — перенести руками.

04.12 МСК: решение владельца — миграция задач уже сделана, чистка репо (DF-71.2) отложена в Backlog как не срочная. AC2 закрыт этим решением. AC3 открыт: в каноне остались bl-migrate.py, глава миграции в docflow/setup.md, пометки V2.md (удаляются по DF-71.2 AC9, после чистки репо); specs/* и doc-16 — историческая справка, не трогать. install.sh --check чист; check.py даёт 20 находок по путям в докам (не про openspec), не нулевой.

04.12 МСК: AC3 переформулирован по слову владельца (остаток канона — в DF-71.2 AC9); check.py с 20 находками по путям доков — отдельный долг, не про openspec.

Дока не менялась: чистка канона от openspec и README: поведение системы не меняется
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: ничего по DF-71; чистка репо — DF-71.2 в Backlog, попутно.
Сделано: канон derflow очищен от openspec (скилл, хуки, схема, тексты, README), миграция задач в 8 репо подтверждена; push до 4eb920a.
Найдено: проба openspec list в muzloto сломается — переписать при заходе; check.py 20 находок по путям доков (не openspec); плагин opencode проверен только node --check.
<!-- SECTION:FINAL_SUMMARY:END -->
