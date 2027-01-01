# Contract: sdd_init.py 與 sdd_update.py 的變更

[003](../../003-sdd-init/contracts/cli.md)、[004](../../004-sdd-update/contracts/cli.md) 與 [013](../../013-sdd-init-git/contracts/cli.md) 的 cli.md 仍然有效，
以下只寫差異。指令、參數與結束碼的數字不變，沒有新的選項。資料規則見 [data-model.md](../data-model.md)。

## 結束碼

| 碼 | 變更 |
|---|---|
| 1 | 寫入失敗時專案已還原，沒有異動；只有還原也失敗時才可能有部分寫入 |
| 4 | 另涵蓋「這一版的 Spec Kit 無法讓兩家並存」；專案沒有異動 |

## 官方工具

在專案外的暫存目錄，以同一個 `specify-cli==<版本>` 依序執行：

```text
specify init --here --non-interactive --ignore-agent-tools --integration claude --script sh
specify integration install agy --script sh --force
```

- MUST NOT 在專案目錄內執行官方工具。
- MUST NOT 檢查或要求機器安裝 agy。

## 兩個指令共通的輸出

### 無法並存（結束碼 4）

stdout 只有一行，`<nothing>` 在 `/sdd-init` 是 `created`，在 `/sdd-update` 是 `changed`：

```text
Spec Kit <版本> cannot be set up for both Claude and agy: <原因>. Nothing was <nothing>.
```

stderr 是 `error: <原因>`、官方工具輸出的最後 15 行（有的話），以及說明這不是網路問題、重試沒有幫助。
`<原因>` 是下列之一：

| 情況 | 原因 |
|---|---|
| `agy` 步驟結束碼不是 0 | `the official tool refused to add agy (exit code <n>)` |
| 改動或刪除了 `claude` 步驟的檔案 | `adding agy changed <路徑>`（依路徑排序的第一個） |
| `integration.json` 沒有同時列出兩家 | `.specify/integration.json does not list both` |
| skill 不一致 | `<skill 名稱> is available to only one of them`（排序後的第一個） |
| 沒有任何 skill | `the official tool produced no speckit skills` |

### 兩個路徑指向同一個位置（結束碼 1）

stderr（`/sdd-update` 另依 004 在 stdout 輸出一行 `Spec Kit was not updated: …`）：

```text
error: <路徑 1> and <路徑 2> are the same location in this project, so Claude and agy would overwrite each other.
Nothing was changed. Remove the symbolic link, then run /<skill> again.
```

### 寫入失敗（結束碼 1）

取代 003 與 004 的「可能已部分寫入」訊息，stdout 仍不輸出摘要：

```text
error: writing into the project failed: <原因>
Everything this run had written was undone. Fix the cause, then run /<skill> again.
```

還原也失敗時，第二行改為下列內容，並逐行列出無法還原的路徑：

```text
Undoing it failed too. These paths may be incomplete:
  <路徑>
Fix the cause, then run /<skill> again; it finishes the work and never overwrites a file you changed.
```

## sdd_init.py init

- 新導入的 `created`、`skipped` 行包含 `.agents/skills/speckit-*/SKILL.md` 與 `.specify/integrations/agy.manifest.json`，依路徑排序。
- 已完整導入兩家時不變：一行 `… is already initialized. Nothing changed.`，不連線。
- 紀錄的範圍只有 Claude 時，在原本的輸出最後加一行，結束碼不變：

```text
Agy: this project has Spec Kit for Claude only. Run /sdd-update to add agy.
```

- 結束碼 5 且失敗在 `git commit` 之前時，列出的第一個指令改為下列內容；範圍只有 Claude 時維持原本的指令：

```text
  git add .specify .claude/skills/speckit-* .agents/skills/speckit-*
```

## sdd_init.py remove

格式不變；`deleted` 與 `kept` 包含兩家的檔案。拒絕超出範圍的紀錄時，訊息列出的範圍加上 `.agents/skills/speckit-*/`。

## sdd_update.py

每個檔案的動作行、`Git:` 與 `Next:` 不變。

| 情況 | 摘要第一行 |
|---|---|
| 版本有變 | 與 004 相同 |
| 版本相同，補上 agy | `Spec Kit <版本> now supports both Claude and agy: <u> updated, <c> created, <r> removed, <k> kept.` |
| 已是最新且已有兩家 | 與 004 相同 |

- 由只有 Claude 變成兩家、且版本有變時，摘要第一行之後多一行：`Agy: added, so both Claude and agy now use Spec Kit <版本>.`
- 專案比最新穩定版還新、且只有 Claude 時，原本的一行之後多一行：
  `Agy: not added, because that would need a release as new as the project's. Run /sdd-update again when there is one.`
- 補上 agy 之後再次執行，輸出「已是最新」且沒有任何異動（仍待合併的 `kept` 行依 004）。

## 保證

- `.agents/` 中，`speckit-*` 以外的內容不讀不寫；既有的同名檔案不覆蓋、不刪除。
- 任何結束碼不是 0 的情況，除了 013 的結束碼 5 與還原失敗，專案的檔案與 index 都與執行前相同。
- 兩個平台的輸出相同。

## 只為測試存在的入口

`run_official` 的參數改為 `(version, dest, integration)`，每個 integration 呼叫一次；`resolve_version` 不變。
