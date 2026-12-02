<?php
// php -S 用的 router：模擬 Apache/nginx 的 WP rewrite，讓 /wp-json/ 與 pretty permalink 可用。
// 真實存在的檔案或目錄交回內建伺服器處理；其他一律交給 index.php。
$root = rtrim( $_SERVER['DOCUMENT_ROOT'], '/' );
$path = urldecode( parse_url( $_SERVER['REQUEST_URI'], PHP_URL_PATH ) ?? '/' );
if ( $path !== '/' && file_exists( $root . $path ) ) {
	return false;
}
$_SERVER['SCRIPT_NAME']     = '/index.php';
$_SERVER['SCRIPT_FILENAME'] = $root . '/index.php';
$_SERVER['PHP_SELF']        = '/index.php';
chdir( $root );
require $root . '/index.php';
