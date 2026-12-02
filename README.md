# WordPress Plugin PoC Testing Lab

A clean, resettable local WordPress environment for reproducing plugin vulnerability PoCs. All services bind only to 127.0.0.1, and all state is kept in this directory; no global settings are modified.

- WordPress 7.1.4 (core verified against the official WordPress.org checksums) + SQLite (default); can also use the bundled MySQL 8.4 server (see [MySQL Mode](#mysql-mode))
- PHP 8.4 (static-php-cli, `bin/php`) + WP-CLI (`bin/wp-cli.phar`)
- Site: http://127.0.0.1:8090, with pretty permalinks and `/wp-json/` enabled
- `WP_HTTP_BLOCK_EXTERNAL` is enabled: the site cannot make external requests; cron and automatic updates are disabled; outgoing mail is saved to `mail/`

## Commands

```bash
cd /Users/tingruih/Downloads/wp-poc-lab
./bin/lab reset                              # 1. Start with a clean site
./bin/lab fetch some-plugin 1.2.3            # 2. Download the official ZIP to dl/some-plugin-1.2.3/ (includes SHA256 and src/)
#    Read the source code in dl/some-plugin-1.2.3/src/ first
./bin/lab install some-plugin 1.2.3          # 3. Install and activate (a local ZIP path is also accepted)
./bin/lab start                              # 4. Start the site
./bin/lab doctor                             # 5. Must report "clean"
./bin/lab case some-plugin-ssrf              # 6. Create a case directory
./bin/lab target start                       #    Start if an external target is needed
./bin/lab login subscriber                   #    Log in as a low-privilege user if needed
curl -b cookies/subscriber.txt http://127.0.0.1:8090/wp-admin/admin-ajax.php -d action=...
./bin/lab reset                              # 7. Reset after testing
```

## Accounts

| Username | Role | Password |
|---|---|---|
| admin | administrator | lab-admin |
| editor | editor | lab-editor |
| author | author | lab-author |
| contributor | contributor | lab-contributor |
| subscriber | subscriber | lab-subscriber |

The template also contains one post (`LABMARKER_POST`) and one page (`LABMARKER_PAGE`).

## Target endpoint (127.0.0.1:8891)

- Logs the method, path, headers, and body of every request to `logs/target-requests.log` (`lab target log`)
- Serves files from `target/www/`: `feed.xml` (RSS with an enclosure), `plain.txt`, `meta.txt`, `data.json`, and `index.html`; add more files as needed
- `/__redirect?to=<url>`: redirect with status 302; `/__status/<code>`: return the specified status code; `/__sleep/<seconds>`: delay the response

## Same-host exception (read before SSRF testing)

The site's home URL is `127.0.0.1`. In WP core, `wp_http_validate_url()` **skips private-IP checks** for URLs on the same host as the home URL, and allows ports :80, :443, :8080, and the home URL's port. A production site's home URL is usually a regular domain and does not have this exception.

- Always use `http://localhost:8891/...` as the SSRF target: it has a different hostname from the home URL, so the full private-IP checks run, matching production behavior
- Do not use `127.0.0.1:...` as the target or run the target on port 8080; either can produce a lab-only false positive

## `lab doctor` checks

1. Core and template files in `site/` match `template/MANIFEST.sha256` (detects core modifications)
2. No unexpected mu-plugins, drop-ins, or core files are present
3. Lists active plugins
4. Scans `wp-content` for filters that weaken HTTP security (`http_request_host_is_external`, `http_allowed_safe_ports`, `http_request_reject_unsafe_urls`, `pre_http_request`). Filters found in the tested plugin are also reported; explain whether they affect your conclusion when submitting a report
5. Verifies the home URL and that services bind only to 127.0.0.1 (also checks :33306 in MySQL mode)
6. In MySQL mode, reports the database mode, file-access mode, and the actual `secure_file_priv` setting and `FILE` privilege for the `lab` account

## MySQL mode

Some plugins depend on MySQL-specific behavior (`SLEEP()`, `information_schema`, FULLTEXT, `ON DUPLICATE KEY`, etc.) that may differ in the SQLite translation layer. Use the bundled MySQL server in those cases:

```bash
./bin/lab setup-mysql              # One-time: download MySQL 8.4.13 and PHP with mysqli into the lab (verified against fixed hashes)
./bin/lab rebuild-mysql-template   # One-time: create the MySQL template data directory and template/MANIFEST.mysql.sha256
./bin/lab reset --mysql            # Thereafter: start with a clean MySQL site (omit --mysql for SQLite)
./bin/lab reset --mysql --file=dir # For testing LOAD_FILE/INTO OUTFILE; see "File access modes" below
./bin/lab start && ./bin/lab doctor
./bin/lab sql -e "SELECT ..."      # Connect to the lab database as root; ./bin/wp db query also works
```

- `mysqld` binds only to 127.0.0.1:33306; its socket, data, and logs are all inside the lab. Database credentials are `lab`/`lab` (root has no password and can connect only via the socket)
- The mode is determined by whether `site/wp-content/db.php` exists. `lab stop` also stops `mysqld`, and `lab reset` replaces `mysql/data` with the template data directory
- MySQL mode uses `bin/php-mysqli` (static-php-cli bulk, PHP 8.4.8, with mysqli); SQLite mode continues to use `bin/php` (8.4.23). The minor versions differ, so report the mode and version used when submitting a report
- The template files are the same as in SQLite mode, except that sqlite-database-integration and `db.php` are removed and `template/wp-config-mysql.php` is used instead

### File access modes (`--file=off|dir|open`) Read before SQL injection testing

MySQL can read and write files on the server using `LOAD_FILE()` and `INTO OUTFILE`. This requires **both** of the following:
(1) the database account has the `FILE` privilege; and (2) `secure_file_priv` permits access to the path. Since production configurations vary, the lab provides these modes:

| Mode | `secure_file_priv` | `FILE` privilege for `lab` | Result |
|---|---|---|---|
| `off` (**default**) | `NULL` | No | `LOAD_FILE()` returns NULL; `INTO OUTFILE` reports `ERROR 1227`. Most restrictive; approximates typical shared hosting |
| `dir` | `mysql/files/` | Yes | Can read and write only files inside `mysql/files/`; paths outside it report `ERROR 1290` |
| `open` | Empty string (unrestricted) | Yes | `mysqld` can read and write any path accessible to the user running it. Least restrictive; approximates a site where the database runs with elevated privileges |

- Set the mode with `lab reset --mysql --file=<mode>`. It is stored in `mysql/file-mode` and reused by `lab start`, `lab doctor`, and `lab status`. **Every `lab reset` resets this setting:** omitting `--file` selects `off`, so specify it again after every reset when testing file access
- `lab doctor` reports the selected mode and the actual `secure_file_priv` and `FILE` privilege queried from `mysqld`. Both must match expectations before you can rely on the results
- `--file` applies only with `--mysql`; SQLite does not provide these functions and does not support these tests
- `lab reset` clears `tmp/`. Create test files after resetting, or put them in `mysql/files/` when using `dir` mode
- In `open` mode, `INTO OUTFILE` can write into `site/`. `lab doctor` reports added files as warnings. Do not modify `site/` to make a PoC work; run `lab reset` after testing

**Reporting requirements**

- **A failed file read or write in `off` mode is not evidence that the SQL injection cannot read or write files**; a production site may allow it. Report only that it could not be reproduced with `off` (no `FILE` privilege), and that feasibility depends on the target site's `FILE` privilege and `secure_file_priv`
- To claim that files can be read or written, reproduce it in `dir` or `open` mode and document the mode and its prerequisites in the "Limitations and unverified claims" section of `notes.md`. Patchstack reviewers may ask how common those settings are in production; the `FILE` privilege is usually required and is unavailable on many shared-hosting environments
- For every SQL injection case, record the database mode (sqlite/mysql), file-access mode (off/dir/open), MySQL version, and `lab doctor` output in `notes.md` (the template generated by `lab case` already includes a reminder)

## Notes

- `nonce`: A nonce generated by WP-CLI differs from one in a browser session because a nonce is tied to a session token. If your PoC requires a nonce, use `lab login` to obtain a cookie, then retrieve the nonce from page HTML or a REST response
- Code in `dl/` is untrusted third-party code: read it, but do not execute it. Install plugins only through `lab install` into `site/`
- Running `. ./env.sh` changes that shell's `HOME` to `lab/home`. Normally, call `./bin/lab` and `./bin/wp` directly; there is no need to source the file
- After changing the template (for example, to preinstall a theme), run `./bin/lab stop && ./bin/lab rebuild-template` to regenerate the database and manifest
