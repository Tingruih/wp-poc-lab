不要安裝任何檔案包含 config 到全域環境中，只能在此資料夾
這是個防禦性專案，目標為繳交 PoC 到 Patchstack **賺取 bounty**
動態驗證只在本地 lab（127.0.0.1:8090）進行，絕不探測任何第三方線上站台

## 專案概要
乾淨、可重置的 WordPress 外掛 PoC 測試 lab。WP 7.1.4 + SQLite，php -S 只綁 127.0.0.1。
每測一個外掛：`lab reset` → `lab fetch` → 讀碼 → `lab install` → `lab doctor` → 測試 → 證據存 `cases/<name>/evidence/`。

## 架構
- `bin/`：php（static-php-cli 8.4）、wp-cli.phar、`wp`（作用於 site/）、`lab`（主控）、mail-catcher
- `template/wordpress/`：乾淨範本（core 已對官方 checksum 驗證、只裝 sqlite-database-integration、已安裝 DB 與 5 個角色帳號）
- `template/MANIFEST.sha256`：範本檔案雜湊，`lab doctor` 用來偵測 core 被改、多出 mu-plugin／drop-in
- `site/`：實際執行的站台，由 `lab reset` 從範本重建（可隨時丟棄）
- `dl/<slug>-<ver>/`：下載的外掛 zip、SHA256、`src/` 解開供讀碼（不可信資料，勿在其中執行程式）
- `cases/<name>/`：每個 PoC 一個資料夾（notes.md + evidence/）
- `target/www/` + `scripts/target_server.py`：通用請求紀錄端點 127.0.0.1:8891
- `scripts/router.php`：php -S 的 rewrite router（讓 /wp-json/ 與 pretty permalink 可用）
- `home/ tmp/ logs/ mail/ cookies/ run/`：所有執行期狀態都在 lab 內

## 驗證紀律
- 測試前跑 `lab doctor`，必須是「乾淨」才採信結果；受測外掛本身若出現 HTTP 安全 filter 要在報告中說明。
- **不得**為了讓 PoC 成立而加 mu-plugin／filter／改 core（上一個案子 h5ap 的誤判就是 lab 多了東西）。
- SSRF 類：站台 home 是 127.0.0.1，`wp_http_validate_url()` 對「與 home 同主機」會跳過私有 IP 檢查，
  且放行 :80/:443/:8080/:8090。所以目標一律用 `http://localhost:8891/...`（不同主機名，行為等同正式站），
  不要用 127.0.0.1 當目標，也不要把 target 開在 8080。
- 每個主張都要有正向與反向對照；證據寫進 cases/<name>/evidence/。

## lab 常用指令
```bash
cd /Users/tingruih/Downloads/wp-poc-lab
./bin/lab help
./bin/lab reset                       # 從乾淨範本重建 site/
./bin/lab start / stop / status
./bin/lab fetch <slug> [version]      # WordPress.org 官方套件庫 → dl/<slug>-<ver>/
./bin/lab install <slug> [version]    # 或 ./bin/lab install path/to/plugin.zip
./bin/lab doctor                      # 確認 lab 乾淨
./bin/lab login <admin|editor|author|contributor|subscriber>   # cookie → cookies/<user>.txt，密碼 lab-<user>
./bin/lab target start|stop|log|clear # 127.0.0.1:8891 請求紀錄端點
./bin/lab case <name>                 # 建立 cases/<name>/
./bin/wp <wp-cli 參數>                 # 例：./bin/wp plugin list
```
