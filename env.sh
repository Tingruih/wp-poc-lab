# 用法：. ./env.sh   （在 lab 根目錄 source；所有執行期狀態都限制在 lab/ 內）
# 注意：會把此 shell 的 HOME 改成 lab/home，避免任何工具寫入全域設定。開新 shell 即恢復。
if [ -n "${BASH_SOURCE:-}" ]; then _f="${BASH_SOURCE[0]}"; elif [ -n "${ZSH_VERSION:-}" ]; then _f="${(%):-%x}"; else _f="./env.sh"; fi
export LAB="$(cd "$(dirname "$_f")" && pwd)"; unset _f
export HOME="$LAB/home"
export TMPDIR="$LAB/tmp/"
export XDG_CONFIG_HOME="$LAB/home/.config" XDG_CACHE_HOME="$LAB/home/.cache" XDG_DATA_HOME="$LAB/home/.local/share"
export PHPRC="$LAB/php.ini" PHP_INI_SCAN_DIR=""
export WP_CLI_CACHE_DIR="$LAB/home/.wp-cli/cache" WP_CLI_PACKAGES_DIR="$LAB/home/.wp-cli/packages" WP_CLI_CONFIG_PATH="$LAB/wp-cli.yml"
export WP_CLI_PHP="$LAB/bin/php"
export LAB_URL="http://127.0.0.1:8090"
export PATH="$LAB/bin:/usr/bin:/bin:/usr/sbin:/sbin"
