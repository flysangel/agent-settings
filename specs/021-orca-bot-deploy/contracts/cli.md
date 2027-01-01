# Contract: 指令介面

只列出與 [001](../../001-deploy-tool/contracts/cli.md)、[016](../../016-rename-agent-settings/contracts/cli.md)、
[017](../../017-agy-settings/contracts/cli.md) 不同之處。一行指令與參數都不變；同一個指令處理 Claude、agy 與 bot 三部分。

## 輸出

bot 部分的路徑以 `~/.orca/bots/<資料夾>/` 開頭，資料夾名稱由 Orca 決定：

```text
created   ~/.orca/bots/project-supervisor/skills/sdd-watch/SKILL.md
backup    ~/.orca/bots/project-supervisor/SOUL.md -> ~/.orca/bots/project-supervisor/.agent-settings/backups/SOUL.md
```

略過（stdout，只在安裝與更新，在摘要之前，結束碼不受影響）：

```text
skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)
skipped   orca (no bot named "Project Supervisor"; create it in Orca, then run this again)
```

## 衝突

三部分的衝突一起列出。bot 部分在 `conflict` 各行之後，逐檔附上內容差異，最後才是既有的摘要：

```text
conflict  ~/.orca/bots/project-supervisor/SOUL.md (modified since install)
--- project: orca/project-supervisor/SOUL.md
+++ bot: ~/.orca/bots/project-supervisor/SOUL.md
@@ -10,3 +10,4 @@
 ...
+bot 新增的規則
1 conflict. Nothing was written. Re-run with --replace to overwrite (originals are backed up).
```

| 原因 | 意義 | 差異 |
|---|---|---|
| `not installed by this tool` | bot 已有不是本專案部署的規則 | 有 |
| `modified since install` | 部署後被修改 | 有；專案已不再提供該檔案時沒有 |
| `deleted since install` | 部署後被刪除；只用於 bot 部分 | 沒有 |

- 差異比較「專案目前的版本」與「bot 目前的版本」，`+` 是 bot 的內容。
- 疑似含機密的行以 `<hidden: looks like a secret>` 取代；無法以 UTF-8 解讀的檔案只輸出 `(binary files differ)`。
- 主控台無法顯示的字元以跳脫形式輸出，不得因此失敗。
- 移除時的衝突只列出檔案，不附差異。

維護者的兩種處理方式：把 `+` 的內容收回 `orca/project-supervisor/` 並合併後再更新；或加上 `--replace`。

同名的 bot 超過一個（安裝與更新；`--replace` 也一樣）：

```text
conflict  ~/.orca/bots/project-supervisor and ~/.orca/bots/project-supervisor-2 are both named "Project Supervisor"
Nothing was written. Keep only one bot with this name, then run this again.
```

## 移除

依 `~/.orca/bots/*/.agent-settings/manifest.json` 決定，不看 bot 的名稱，所以 bot 改名後仍能移除。

`backups/` 還有安裝紀錄以外的原檔時不刪除，並在最後輸出位置（適用所有部分，結束碼不變）：

```text
Originals that were not restored were kept in ~/.orca/bots/project-supervisor/.agent-settings/backups.
```

## 結束碼

| 碼 | 意義 |
|---|---|
| 0 | 成功，包含略過 bot |
| 1 | 執行失敗；規劃時發現的問題不會寫入任何部分 |
| 2 | 任一部分有衝突，或有多個同名的 bot，沒有寫入任何部分 |
| 3 | 缺少 `git` 或 `uv`（Orca 不是必要的） |
