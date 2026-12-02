# WordPress 外掛 PoC 測試 lab

乾淨、可一鍵重置的本地 WordPress，用來重現外掛漏洞 PoC。全程只綁 127.0.0.1，所有狀態都在本資料夾內，
不寫入任何全域設定。

- WordPress 7.1.4（core 已對 WordPress.org 官方 checksum 驗證）+ SQLite（預設）；也可切換成 lab 自帶的真 MySQL 8.4（見下方「MySQL 模式」）
- PHP 8.4（static-php-cli，`bin/php`）+ wp-cli（`bin/wp-cli.phar`）
- 站台：http://127.0.0.1:8090 ，pretty permalink 與 `/wp-json/` 可用
- `WP_HTTP_BLOCK_EXTERNAL` 開啟：站台不會對外連線；cron 與自動更新關閉；外寄信件存到 `mail/`

## 指令

```bash
cd /Users/tingruih/Downloads/wp-poc-lab
./bin/lab reset                              # 1. 乾淨站台
./bin/lab fetch some-plugin 1.2.3            # 2. 下載官方 zip → dl/some-plugin-1.2.3/（含 SHA256、src/）
#    先讀 dl/some-plugin-1.2.3/src/ 的原始碼
./bin/lab install some-plugin 1.2.3          # 3. 安裝並啟用（也可給本地 zip 路徑）
./bin/lab start                              # 4. 啟動
./bin/lab doctor                             # 5. 必須顯示「乾淨」
./bin/lab case some-plugin-ssrf              # 6. 建立案件資料夾
./bin/lab target start                       #    需要外連目標時
./bin/lab login subscriber                   #    需要低權限帳號時
curl -b cookies/subscriber.txt http://127.0.0.1:8090/wp-admin/admin-ajax.php -d action=...
./bin/lab reset                              # 7. 測完重置
```

## 帳號

| 帳號 | 角色 | 密碼 |
|---|---|---|
| admin | administrator | lab-admin |
| editor | editor | lab-editor |
| author | author | lab-author |
| contributor | contributor | lab-contributor |
| subscriber | subscriber | lab-subscriber |

範本另有一篇文章（`LABMARKER_POST`）與一個頁面（`LABMARKER_PAGE`）。

## target 端點（127.0.0.1:8891）

- 任何 method 都記錄 method／path／header／body 到 `logs/target-requests.log`（`lab target log`）
- 回應 `target/www/` 下的檔案：`feed.xml`（含 enclosure 的 RSS）、`plain.txt`、`meta.txt`、`data.json`、`index.html`，可自行新增
- `/__redirect?to=<url>`：302 轉址；`/__status/<code>`：指定狀態碼；`/__sleep/<秒>`：延遲回應

## 同主機例外（SSRF 必讀）

站台 home 是 `127.0.0.1`。WP core 的 `wp_http_validate_url()` 對「與 home 同主機」的 URL 會**跳過私有 IP 檢查**，
並放行 :80/:443/:8080 與 home 的 port。正式站的 home 是一般網域，不會有這個例外。

- SSRF 目標一律用 `http://localhost:8891/...`：主機名和 home 不同，會走完整私有 IP 檢查，行為等同正式站
- 不要用 `127.0.0.1:...` 當目標，也不要把 target 開在 8080，否則容易得到 lab 才有的假陽性

## lab doctor 檢查項目

1. site/ 內 core 與範本檔案和 `template/MANIFEST.sha256` 一致（偵測 core 被改）
2. 沒有多出的 mu-plugin、drop-in 或 core 檔
3. 列出啟用中的外掛
4. 掃描 wp-content 是否有放寬 HTTP 安全的 filter（`http_request_host_is_external`、`http_allowed_safe_ports`、
   `http_request_reject_unsafe_urls`、`pre_http_request`）；受測外掛自己出現時也會列出，送件前要說明是否影響結論
5. home 設定正確，服務只綁 127.0.0.1（MySQL 模式另含 :33306）
6. MySQL 模式：印出資料庫模式、檔案存取模式，以及 mysqld 實際的 `secure_file_priv` 與 `lab` 帳號 `FILE` 權限

## MySQL 模式

有些外掛依賴 MySQL 專屬行為（`SLEEP()`、`information_schema`、FULLTEXT、`ON DUPLICATE KEY` 等），SQLite 翻譯層會不同，這時改用真 MySQL：

```bash
./bin/lab setup-mysql              # 一次性：下載 MySQL 8.4.13 與帶 mysqli 的 php 到 lab/ 內（固定雜湊驗證）
./bin/lab rebuild-mysql-template   # 一次性：建立 MySQL 範本資料目錄與 template/MANIFEST.mysql.sha256
./bin/lab reset --mysql            # 之後每次：乾淨的 MySQL 站台（不加 --mysql 就是 SQLite）
./bin/lab reset --mysql --file=dir # 需要測 LOAD_FILE／INTO OUTFILE 時，見下方「檔案讀寫開關」
./bin/lab start && ./bin/lab doctor
./bin/lab sql -e "SELECT ..."      # root 連到 lab 資料庫；./bin/wp db query 也可用
```

- mysqld 只綁 127.0.0.1:33306，socket、資料、log 全在 lab 內；DB 帳號 `lab`/`lab`（root 無密碼，僅 socket）
- 模式由 `site/wp-content/db.php` 是否存在判斷；`lab stop` 會一併停掉 mysqld，`lab reset` 會用範本資料目錄覆蓋 `mysql/data`
- MySQL 模式用 `bin/php-mysqli`（static-php-cli bulk，PHP 8.4.8，有 mysqli），SQLite 模式仍用 `bin/php`（8.4.23）；
  兩者小版本不同，送件時請在報告註明所用模式與版本
- 範本檔案與 SQLite 模式相同，只差：拿掉 sqlite-database-integration／db.php，換成 `template/wp-config-mysql.php`

### 檔案讀寫開關（`--file=off|dir|open`）⚠ SQL injection 案件必讀

MySQL 能透過 `LOAD_FILE()` 與 `INTO OUTFILE` 讀寫伺服器磁碟上的檔案，能不能用取決於**兩個**條件，缺一不可：
(1) 資料庫帳號有 `FILE` 權限；(2) `secure_file_priv` 允許該路徑。真實站台的設定五花八門，所以 lab 做成開關：

| 模式 | `secure_file_priv` | `lab` 帳號 `FILE` 權限 | 結果 |
|---|---|---|---|
| `off`（**預設**） | `NULL` | 無 | `LOAD_FILE()` 回 NULL、`INTO OUTFILE` 報 `ERROR 1227`；最嚴，近似一般託管 |
| `dir` | `mysql/files/` | 有 | 只能讀寫 `mysql/files/` 內的檔案；目錄外報 `ERROR 1290` |
| `open` | 空字串（不限制） | 有 | mysqld（以你的使用者身分執行）能讀寫的任何路徑；最寬，近似「DB 以高權限跑」的站台 |

- 設定用 `lab reset --mysql --file=<模式>` 決定，存於 `mysql/file-mode`；之後 `lab start`、`lab doctor`、`lab status` 都讀同一份。
  **每次 `lab reset` 都會重設**：不帶 `--file` 就是 `off`，所以要測檔案讀寫時，每次 reset 都要重新指定
- `lab doctor` 會印出目前模式，以及從 mysqld 實際查到的 `secure_file_priv` 與 `FILE` 權限（兩者必須和預期一致才採信結果）
- `--file` 只適用於 `--mysql`；SQLite 沒有這兩個函式，等同不支援
- `lab reset` 會清空 `tmp/`，要讀的測試檔請放在 reset 之後才建立，或放在 `mysql/files/`（`dir` 模式）
- `open` 模式下 `INTO OUTFILE` 可以寫進 `site/`，`lab doctor` 會把新增的檔案列為警告（不得為了讓 PoC 成立而改 site）；用完請 `lab reset`

**撰寫報告時的規則**
- **`off` 下沒有讀寫檔案，不能當作「這個 SQL injection 做不到讀寫檔案」的證據**——真實站台可能允許。
  只能寫成「在 off（無 FILE 權限）設定下未能重現；是否可行取決於目標站台的 `FILE` 權限與 `secure_file_priv`」
- 主張「可讀寫檔案」時，必須用 `dir` 或 `open` 重現，並在 `notes.md`「限制與未證事項」寫明所用模式與其前提
  （Patchstack 審查者會問真實站台是否常見這種設定；通常需要 `FILE` 權限，在多數託管環境並不成立）
- 每個 SQL injection 案件的 `notes.md`（`lab case` 產生的範本已加上提示）都要記錄：資料庫模式（sqlite／mysql）、
  檔案存取模式（off／dir／open）、MySQL 版本，以及 `lab doctor` 的輸出

## 注意

- `nonce`：wp-cli 產生的 nonce 和瀏覽器 session 不同（nonce 綁 session token），需要 nonce 的 PoC 請用
  `lab login` 取得 cookie 後，從頁面 HTML 或 REST 回應中取 nonce
- `dl/` 內是不可信的第三方程式碼，只讀不執行；只能透過 `lab install` 安裝進 site/
- `. ./env.sh` 會把該 shell 的 HOME 改成 `lab/home`；一般使用直接呼叫 `./bin/lab`、`./bin/wp` 即可，不需 source
- 改了範本（例如想預裝某個主題）後執行 `./bin/lab stop && ./bin/lab rebuild-template` 重產 DB 與 manifest
