<?php
// lab 專用 wp-config：路徑皆相對於此檔，資料夾可整包搬移
define( 'DB_NAME', 'lab' ); define( 'DB_USER', 'lab' ); define( 'DB_PASSWORD', 'lab' ); define( 'DB_HOST', 'localhost' );
define( 'DB_CHARSET', 'utf8mb4' ); define( 'DB_COLLATE', '' );
define( 'DB_DIR', __DIR__ . '/wp-content/database/' ); define( 'DB_FILE', 'lab.sqlite' );
define( 'AUTH_KEY', 'lab-a1' ); define( 'SECURE_AUTH_KEY', 'lab-a2' ); define( 'LOGGED_IN_KEY', 'lab-a3' ); define( 'NONCE_KEY', 'lab-a4' );
define( 'AUTH_SALT', 'lab-s1' ); define( 'SECURE_AUTH_SALT', 'lab-s2' ); define( 'LOGGED_IN_SALT', 'lab-s3' ); define( 'NONCE_SALT', 'lab-s4' );
$table_prefix = 'wp_';
define( 'WP_DEBUG', true ); define( 'WP_DEBUG_LOG', dirname( __DIR__ ) . '/logs/wp-debug.log' ); define( 'WP_DEBUG_DISPLAY', false );
// lab 不對外連線（只擋對外部主機；回環仍走 WP core 正常的 safe-URL 驗證，不額外放寬）
define( 'WP_HTTP_BLOCK_EXTERNAL', true );
define( 'AUTOMATIC_UPDATER_DISABLED', true ); define( 'WP_AUTO_UPDATE_CORE', false ); define( 'DISABLE_WP_CRON', true );
define( 'WP_HOME', 'http://127.0.0.1:8090' ); define( 'WP_SITEURL', 'http://127.0.0.1:8090' );
if ( ! defined( 'ABSPATH' ) ) define( 'ABSPATH', __DIR__ . '/' );
require_once ABSPATH . 'wp-settings.php';
