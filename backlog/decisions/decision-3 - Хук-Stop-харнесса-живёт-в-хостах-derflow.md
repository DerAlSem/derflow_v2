---
id: decision-3
title: Хук Stop харнесса живёт в хостах derflow
date: '2026-12-03T20:07:30Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Хук python3 ~/dev/derharness/stop.py (idle харнесса, DH-4, decision-7) добавлен руками в ~/.claude/settings.json и ~/.zcode/cli/config.json. install.sh --check видит дрейф claude-хуков, а install.sh для ztui может затереть чужую запись.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Запись хука Stop — в каноне derflow: hosts/claude/settings.json и hosts/zcode/hooks.json. Раскладывает и проверяет её install.sh, как остальные хуки. Решение владельца 03.12.2026, вариант (а).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Один канон, дрейф виден в install.sh --check. Путь к stop.py в публичном репо: без хоста и ключей (см. правило публичного репо). Правка эталонов и ./install.sh — отдельным шагом по слову владельца (AC2/AC3 DF-66).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
(б) отдельный слой derharness, о котором install.sh --check знает и который не трогает; (в) иная схема.
<!-- SECTION:ALTERNATIVES:END -->

