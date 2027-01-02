# Contract: 部署指令

取代 `specs/001-deploy-tool`、`specs/016-rename-agent-settings`、`specs/021-orca-bot-deploy` 的 CLI 中不同的部分。

## 指令

| 平台 | 指令 |
|---|---|
| Linux | `curl -fsSL https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.sh \| bash` |
| Windows PowerShell | `irm https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.ps1 \| iex` |

安裝與更新是同一行。腳本依序：

1. 檢查 `git` 與 `uv`；缺少時逐一列出 `missing`，以 3 結束，不寫入。
2. `~/.agent-settings` 是 clone 時 `git pull --ff-only`；不存在時 clone；存在但不是 clone 時以 1 結束。
3. 以 uv 執行該 clone 的 `tools/deploy.py`，原樣傳遞參數並回傳它的結束碼。

`AGENT_SETTINGS_REPO` 可改變 clone 的來源，只供測試使用。不檢查也不處理舊名稱 `claude-settings`。

`deploy.py` 不接受參數。有任何參數（包含 `remove` 與 `--replace`）時，在 stderr 輸出 `usage: deploy.py`，以 1 結束，不安裝。

## 結束碼

| 碼 | 意義 |
|---|---|
| 0 | 沒有衝突；略過的部分不影響 |
| 1 | 執行失敗；訊息在 stderr，以 `error: ` 開頭（參數錯誤為用法） |
| 2 | 至少一處有衝突；該處沒有寫入，其餘已安裝 |
| 3 | 缺少 `git` 或 `uv` |

## 輸出

每行是動作（左對齊 9 字元）、空格與內容。路徑一律以 `~/` 開頭、以 `/` 分隔，兩個平台相同。

```text
created   ~/.claude/skills/sdd-init/SKILL.md
updated   ~/.claude/CLAUDE.md
updated   ~/.orca/bots/project-supervisor/SOUL.md (modified since install)
deleted   ~/.claude/skills/old/SKILL.md
deleted   ~/.claude/skills/old/README.md (modified since install)
conflict  ~/.gemini/config/plugins/agent-settings/plugin.json (not installed by this tool)
skipped   agy (no agy command on PATH; install agy, then run this again)
skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)
skipped   orca (no bot named "Project Supervisor"; create it in Orca, then run this again)
```

- 順序是 Claude、agy、bot。
- 每個被改過而遭覆蓋或刪除的檔案剛好一行，帶 `(modified since install)`。
- 有衝突的一處只輸出該處所有的 `conflict` 行，接著一行：
  `Nothing was written to <安裝位置>. Move or delete these files, then run this again.`
- 多個同名的 bot：每個資料夾一行 `conflict  ~/.orca/bots/<資料夾> (more than one bot named "Project Supervisor")`，
  接著 `Nothing was written to these bots. Keep only one bot with this name, then run this again.`
- 最後一行是總結：有異動時 `Installed: 2 created, 1 updated, 1 deleted.`（省略為 0 的項目）；
  沒有異動也沒有衝突時 `Already up to date.`；沒有異動但有衝突時不輸出總結。
- 不輸出檔案內容或差異。

## 保證

- 不寫入、不刪除清單以外的既有檔案；唯一例外是清單本身。
- 不產生備份或另存的副本；不碰 `.agent-settings/` 內舊版留下的 `backups/` 與 `discarded/`。
- repo 沒有變動且安裝的檔案沒有被改過時，不寫入任何檔案，包含清單。

## README 的內容

根目錄 README 說明：安裝與更新、衝突的處理、更新會覆蓋修改（bot 的修改先收回 repo）、結束碼，以及手動移除：

1. 開啟各安裝位置的 `.agent-settings/manifest.json`，刪除 `entries` 列出的檔案。
2. 需要舊版備份時先從同一資料夾的 `backups/` 與 `discarded/` 取回，再刪除 `.agent-settings/`。
3. 刪除 `~/.agent-settings` 這份 clone。
