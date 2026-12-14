---
id: DF-75
title: 'Снять реестр отложки waiting.py: скрипты, хук, глава в CLAUDE.md, тесты'
status: Done
assignee: []
created_date: '2026-12-14T18:39:48Z'
updated_date: '2026-12-14T18:51:03Z'
labels: []
dependencies: []
ordinal: 78000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Отложка живёт в Backlog (docflow); все живые строки перенесены 14.12.2026 (CPVS-9, RK-25, MZ-44/45, DV-37, MS-1, DH-1). Убрать: scripts/waiting.py, waiting-bite.sh, skills/derflow/_waiting.md, хук waiting wake в hosts/claude/settings.json, главу «Отложка» из core/AGENTS.md, ссылки в скиллах, кейс в check-hook-emit.py, парсер из bl-migrate.py. Строки в репо .claude/waiting и каталог ~/.claude/waiting-cache — шаг 2, отдельно.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 waiting.py, waiting-bite.sh, _waiting.md удалены; на них нет живых ссылок
- [x] #2 install.sh --check зелёный, хук waiting wake снят из эталона settings
- [x] #3 bl-migrate.py и check-hook-emit.py работают без waiting.py
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Разведка 14.12.2026: объём больше ожидаемого. Порядок: правка источников, затем ./install.sh, затем install.sh --check.
1. Спасти канон «правило укуса» из шапки core/scripts/waiting-bite.sh (строки 1-70): на него ссылаются bl-wake-bite, close-bite, install-bite, zcode-hooks-bite и _gates.md:43. Переложить в skills/derflow/archive/ и перенаправить ссылки.
2. Хуки wake снять во всех хостах: hosts/claude/settings.json:23, hosts/zcode/hooks.json:11, hosts/kimi-code/config.toml:19-27, hosts/opencode/plugins/derflow-hooks.js:75 (плагин не тестирован). Слоты after-waiting.md у kimi-work, kimi-code, zcode несут и текст про hand: не терять; маркер slot:after-waiting в core/AGENTS.md:97 переименовать вместе со слотами и tools/build.py.
3. Глава «Отложка» в core/AGENTS.md:86-95 заменить указателем на docflow.
4. Убрать core/scripts/waiting.py, waiting-bite.sh, skills/derflow/_waiting.md; поправить ссылки: _capture.md:33 и 83, SKILL.md:34, docflow/setup.md:15, hosts/BRIEF.md:52, комментарии в bl-wake.py:74, canon-budget.py:6, zcode-hooks.py:10, toolcarry.py:21.
5. bl-migrate.py: снять --waiting, --global-waiting и _waiting_module (парсер из waiting.py); check-hook-emit.py:112-139: снять кейс waiting wake.
6. Прогон: build.py, install.sh --check, check-hook-emit.py, bl-wake-bite.sh, zcode-hooks-bite.sh.
Шаг 2, отдельно и по слову владельца: строки <repo>/.claude/waiting/*.md и каталог ~/.claude/waiting-cache.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Дока не менялась: реестр снят, поведение в docflow не менялось
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Ждёт тебя: шаг 2 — строки <repo>/.claude/waiting/*.md и каталог ~/.claude/waiting-cache (все живые перенесены в Backlog). НЕ проверено: плагин opencode и kimi-code/kimi-work на деле, правка только по тексту. Сделано: waiting.py, waiting-bite.sh, _waiting.md сняты; хуки убраны во всех хостах; канон правила укуса в archive/bite-rule.md; install.sh --check зелёный; check-hook-emit, bl-wake-bite, close-bite, install-bite, zcode-hooks-bite зелёные (43/0).
<!-- SECTION:FINAL_SUMMARY:END -->
