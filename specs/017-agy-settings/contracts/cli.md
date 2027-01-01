# Contract: 指令介面

只列出與 [001](../../001-deploy-tool/contracts/cli.md)、[016](../../016-rename-agent-settings/contracts/cli.md) 不同之處。
一行指令、參數、結束碼與 setup 腳本都不變；同一個指令處理 Claude 與 agy 兩部分。

## 輸出

agy 部分的檔案以 `~/.gemini/config/` 開頭，Claude 部分維持原樣：

```text
created   CLAUDE.md
created   ~/.gemini/config/plugins/agent-settings/hooks.json
backup    ~/.gemini/config/plugins/agent-settings/plugin.json -> ~/.gemini/config/.agent-settings/backups/plugins/agent-settings/plugin.json
```

沒有安裝 agy（stdout，只在安裝與更新，結束碼不受影響）：

```text
skipped   agy (no agy command on PATH; install agy, then run this again)
```

有衝突時，兩部分的衝突一起列出，數量合計，任何部分都不寫入：

```text
conflict  CLAUDE.md (modified since install)
conflict  ~/.gemini/config/plugins/agent-settings/plugin.json (not installed by this tool)
2 conflicts. Nothing was written. Re-run with --replace to overwrite (originals are backed up).
```

摘要只有一行，合計兩部分：

| 情況 | 摘要 |
|---|---|
| 任一部分有異動 | `Installed: 9 created.` 這類既有格式 |
| 兩部分都沒有異動 | `Already up to date.`（遷移過時為 016 的摘要） |
| 移除 | `Removed N files.`；兩部分都沒有紀錄時 `Nothing to remove.` |
| 移除後留有手動修改 | 每個留有內容的部分各一行既有的 `Modified files were kept in ...` |

略過 agy 時，`skipped` 在摘要之前輸出，重複執行也會輸出。

## 結束碼

| 碼 | 意義 |
|---|---|
| 0 | 成功，包含略過 agy |
| 1 | 執行失敗；任一部分有資料夾擋住檔案時也是，且不寫入任何部分 |
| 2 | 任一部分有衝突，沒有寫入任何部分 |
| 3 | 缺少 `git` 或 `uv`（agy 不是必要指令） |
