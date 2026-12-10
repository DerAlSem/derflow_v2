// Ponytail в ZCode, UserPromptSubmit: слушает «/ponytail <уровень|off>» в промпте и
// меняет уровень. Остальное как в ponytail-activate.js: скрипт плагина в клоне
// маркетплейса, обёртка ради install.sh, PLUGIN_DATA в команде записи.
require(require('path').join(require('os').homedir(),
  '.zcode/cli/plugins/marketplaces/ponytail/hooks/ponytail-mode-tracker.js'));
