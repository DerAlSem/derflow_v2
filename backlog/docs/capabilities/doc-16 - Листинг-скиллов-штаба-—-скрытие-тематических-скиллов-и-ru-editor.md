---
id: doc-16
title: Листинг скиллов штаба — скрытие тематических скиллов и ru-editor
type: other
created_date: '2026-12-04T09:32:36Z'
updated_date: '2026-12-04T09:42:54Z'
---
Как устроен листинг скиллов штаба и кто читает скрытые скиллы (DF-44.2, 04.12.2026, CLI 2.1.332). Замеры на стендах `claude -p`.

### Requirement: тематические скиллы скрыты из листинга штаба

Скиллы `ru-check`, `ru-score`, `humanizer-ru`, `sales-copy`, `copywriting`, `make-interfaces-feel-better`, `ui-ux-pro-max`, `modern-web-guidance`, `mermaid-in-terminal`, `openspec-rules` ДОЛЖНЫ нести в шапке `disable-model-invocation: true`. ТОГДА их описания не попадают в листинг модели (8185 Б / 15 скиллов → 2111 Б / 5: derflow, docflow, audit-code, explore-code, ru-text; ≈5,6 КБ чистой экономии на запрос), а вызов пользователем по имени остаётся. `ru-text` в листинге остаётся нарочно: типографика «молча на любом русском выводе».

### Requirement: скрытый скилл читают по пути, а не предзагружают

Предзагрузка `skills:` в шапке агента работает, но скилл со скрытием предзагрузить НЕЛЬЗЯ (агент отвечает «нет такого»). Поэтому `ru-editor` предзагружает только `ru-text`, остальные режимы и дизайн-скиллы агент и штаб читают через `Read ~/.claude/skills/<имя>/SKILL.md` (в ZCode — `~/.zcode/skills/…`). Указатель живёт в строках таблицы роутера `derflow/SKILL.md` — без него штаб скрытый скилл не применяет: RED показал `make-interfaces-feel-better` 2/2 → 0/2 до указателя и 3/3 после.

### Requirement: ru-editor снят (DF-80, 19.12.2026)

Агент `ru-editor` удалён: замер раунда 2 DF-77 показал, что штаб справляется чтением `Read ~/.claude/skills/<режим>/SKILL.md` сам. Режимы и таблица — в `core/AGENTS.md`.

### Не проверено

Штаб на малых задачах не делегирует `ru-editor` и `frontend-developer` ни до, ни после правки; делегирование на длинной редактуре и крупной вёрстке не гонялось. Стенд — `stands/df44` (`run.sh`, `swap.sh`, `an.py`).

### Requirement: вес старта ZCode снимается из model-io (DF-70)

Транскрипты `context-spend.py` и `cacheread-mix.py` читают только Claude Code. У ZCode источник — `~/.zcode/cli/rollout/model-io-<сессия>.jsonl`: первая строка несёт `request.body` (system, tools) и `request.messages` с вложениями. Замер 04.12.2026, сессия GLM-5.4, первый запрос: system 8,3 КБ, tools 20 КБ (11 инструментов; Artifact и SendFeedback в ZCode нет), в сообщениях: системный блок ZCode 8 КБ, глобальный AGENTS.md + память проекта 24,5 КБ (индекс MEMORY.md ≈13,5 КБ), gitStatus 3,3 КБ, окружение 16,8 КБ (листинг скиллов 11,1 КБ / 30 скиллов, листинг агентов 3,4 КБ).

ZCode НЕ уважает `disable-model-invocation`: ru-check и make-interfaces-feel-better в его листинге скиллов стоят, ru-editor в списке агентов есть. Рычаг скрытия скиллов в ZCode неприменим; рычаги Claude Code `deny SendFeedback` и `--disallowedTools Artifact` — тоже (инструментов нет). Применим общий: ужатие описаний и индекс памяти.
