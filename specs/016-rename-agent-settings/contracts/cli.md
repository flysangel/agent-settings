# Contract: 指令介面（改名後）

只列出與 [001 的契約](../../001-deploy-tool/contracts/cli.md) 不同之處；參數、結束碼與其他輸出不變。

## 一行指令

`<RAW>` 是 `https://raw.githubusercontent.com/flysangel/agent-settings/main`。

```text
Linux:   curl -fsSL <RAW>/tools/setup.sh | bash [-s -- <參數>]
Windows: irm <RAW>/tools/setup.ps1 | iex
         & ([scriptblock]::Create((irm <RAW>/tools/setup.ps1))) <參數>
```

setup 腳本的順序（兩個平台相同）：

1. 檢查 `git`、`uv`；缺少時結束碼 3。
2. 檢查新舊並存；有時輸出衝突並以結束碼 2 停止，不執行任何 git 指令。
3. 選擇 clone：

   | `~/.claude-settings/.git` | `~/.agent-settings` | 動作 |
   |---|---|---|
   | 有 | 無 | 更新舊 clone，執行其中的 `deploy.py` |
   | 無 | 有 `.git` | 更新新 clone，執行其中的 `deploy.py` |
   | 無 | 存在但沒有 `.git` | 錯誤，結束碼 1 |
   | 無 | 無 | 取得 clone 到 `~/.agent-settings`，執行其中的 `deploy.py` |

4. 以 `deploy.py` 的結束碼結束。

環境變數 `AGENT_SETTINGS_REPO` 取代 `CLAUDE_SETTINGS_REPO`，只供測試指定 repo。

## deploy.py

安裝來源是 repo 的 `claude/`。安裝或更新的順序：

1. 檢查新舊並存 → 結束碼 2。
2. 以找到的安裝紀錄檢查檔案衝突；沒有 `--replace` 時 → 結束碼 2，不遷移。
3. 遷移 clone，再遷移安裝紀錄。
4. 寫入檔案與安裝紀錄。

`remove` 執行第 1 步後，直接使用找到的安裝紀錄，不遷移。

## 新增的輸出

遷移（stdout；路徑固定以 `~` 與 `/` 表示）：

```text
migrated  ~/.claude-settings -> ~/.agent-settings
migrated  ~/.claude/.claude-settings -> ~/.claude/.agent-settings
```

遷移之後沒有其他異動時的摘要：

```text
Migrated. Files are already up to date.
```

新舊並存（stdout，結束碼 2；只列出並存的項目）：

```text
conflict  ~/.claude-settings and ~/.agent-settings both exist
conflict  ~/.claude/.claude-settings and ~/.claude/.agent-settings both exist
Nothing was written. Keep only one of each pair, then run this again.
```

這個情況不提示 `--replace`，加上它結果也相同。

clone 無法改名時（stderr，結束碼 1），此時 `~/.claude` 沒有異動：

```text
error: could not move ~/.claude-settings to ~/.agent-settings: <原因>. Leave that folder, close programs using it, then run this again.
```

既有輸出中的 `.claude-settings/backups/...` 與 `.claude-settings/discarded/...` 改為 `.agent-settings/...`；
對舊名稱的安裝執行 `remove` 時，顯示實際使用的舊路徑。
