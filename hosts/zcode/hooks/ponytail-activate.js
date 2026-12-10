// Ponytail в ZCode, SessionStart: режим всегда включён — правила уходят в контекст
// на старте, после /clear и после сжатия. Скрипт плагина лежит в клоне маркетплейса
// (путь в нём стабильный, в кэше носит версию); обёртка нужна, чтобы запись хука
// считалась своей у install.sh. PLUGIN_DATA в команде записи ведёт хук по ветке
// Codex — JSON вместо текста, состояние уровня общее с Claude Code.
require(require('path').join(require('os').homedir(),
  '.zcode/cli/plugins/marketplaces/ponytail/hooks/ponytail-activate.js'));
