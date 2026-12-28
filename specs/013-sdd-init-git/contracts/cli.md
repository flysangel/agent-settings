# Contract: sdd_init.py 相對於 003 的變更

[003 的 cli.md](../../003-sdd-init/contracts/cli.md) 仍然有效，以下條文取代它的對應部分：

| 003 的條文 | 取代為 |
|---|---|
| `Git: not a git repository, and none was created. …` | 只剩 git 找得到 repository 但不在工作目錄內（例如 bare repository）時使用；其他情況見「`Git:` 一行」 |
| 「兩個指令都不 commit、不建立 repository」 | 只有狀態為 `none` 時，`init` 建立 repository 與一個初始 commit |
| `init` 對暫存區唯一的異動是加入 `.sh` | 狀態為 `none` 時，另加入初始 commit 的其他檔案 |
| 「已完整導入」只輸出一行、零異動 | 狀態為 `inside` 時不變；`none` 與 `unknown` 見下方 |

指令、參數與其他結束碼不變，沒有新的選項。狀態的定義見 [data-model.md](../data-model.md)。

## 結束碼

| 碼 | 意義 | 專案內是否有異動 |
|---|---|---|
| 5 | 導入已完成，但建立 repository 或初始 commit 失敗 | 是；導入的檔案保留，已建立的 repository 與 index 也保留 |

`unknown` 狀態的結束碼是 0。`remove` 不使用結束碼 5。

## init 的輸出

`created`、`skipped`、`warning` 行與摘要第一行不變。狀態為 `none` 時，不輸出 `staged` 行，並在 `skipped` 之後、`warning` 之前依路徑排序輸出：

```text
excluded  .specify/memory/constitution.md (modified since init, not committed)
excluded  .claude/skills/speckit-plan/SKILL.md (ignored by git, not committed)
```

`.specify/.gitattributes` 不是 `/sdd-init` 建立時，`warning` 的判斷沿用 003 在 repository 外的規則。

### `Git:` 一行

| 情況 | 內容 |
|---|---|
| 成功 | `Git: created a repository and the initial commit <short hash> with <n> files.` |
| `unknown` | `Git: no repository was created, because it is unclear whether this project is already in one: <原因>.` |
| `git init` 失敗 | `Git: no repository was created: git init failed.` |
| 之後的步驟失敗 | `Git: created a repository, but the initial commit failed.` |

- `<n>` 是初始 commit 的檔案數，包含導入紀錄。
- 成功後工作區還有未提交的內容（包含被略過、被修改的檔案與維護者的檔案，不含被忽略的檔案）時，下一行是：

```text
Git: other files are not committed. Review and commit them yourself before running /sdd-drive.
```

- 能不能看到未追蹤的檔案 MUST NOT 受 `status.showUntrackedFiles` 影響。

之後是不變的兩行下一步建議；結束碼 5 時也輸出，因為導入已完成。完整範例：

```text
Spec Kit 1.5.1 initialized: 31 created, 0 skipped.
Git: created a repository and the initial commit 1a2b3c4 with 32 files.
Next: run /sdd-grill to be questioned until the constitution and specs are decided.
Or use Spec Kit directly: run /speckit-constitution, then /speckit-specify.
```

### 先前已完整導入

| 狀態 | 摘要第一行 | 其餘 |
|---|---|---|
| `inside` | 與 003 相同 | 與 003 相同 |
| `none` | `Spec Kit <版本> is already initialized. Nothing was created.` | `excluded` 行、`Git:` 行與下一步建議，與新導入相同 |
| `unknown` | `Spec Kit <版本> is already initialized. Nothing changed.` | `unknown` 的 `Git:` 一行，沒有下一步建議 |

三種狀態都不連線、不執行官方工具。

### 失敗時的 stderr

依序為：

1. `error: <步驟> failed: <一行原因>`；`<步驟>` 是 `git init`、`git add`、`writing the record` 或 `git commit`。
2. git 或 hook 輸出的最後 15 行（有輸出時）。
3. 已保留的內容與下一步：

| 失敗的步驟 | 下一步 |
|---|---|
| `git init` | 排除原因後再次執行 `/sdd-init` |
| `git add`、`writing the record` | 排除原因後，以 `git add` 加入 `.specify` 與 `.claude/skills/speckit-*`、以 `git add --chmod=+x` 加入 `.sh`，再執行 `git commit`；逐字列出指令 |
| `git commit` | 檔案已在 index；排除原因後執行 `git commit -m "chore: add Spec Kit <版本> with sdd-init"` |

- 沒有設定身分時，另提示設定 `user.name` 與 `user.email`；MUST NOT 填入任何值。
- `git add` 之後的步驟 MUST 說明再次執行 `/sdd-init` 不會 commit。
- 有被修改的檔案時，`git add` 的指令 MUST 提醒先檢查 `excluded` 列出的檔案。

## remove 的輸出

紀錄的 `repository_created` 為 true，且專案在 git 工作目錄內時，摘要之後多一行：

```text
Git: the repository created by sdd-init and all its commits were kept. The deletions are not committed.
```

沒有刪除任何檔案時，省略第二句。`unstaged` 行的格式不變，範圍依 [data-model.md](../data-model.md) 的「移除」擴大。

## 保證

- 狀態為 `inside` 或 `unknown` 時，不建立 repository、commit 或分支。
- 不屬於導入紀錄的檔案不會被加入 index 或 commit，內容也不變。
- 不執行 `git config`、`git push`、`git remote`、`git reset`，不使用 `--no-verify`、`--no-gpg-sign`、`-f`。
- 每次執行最多一個 commit；不自動重試。
- 除了 commit 識別碼與 git 自己的錯誤文字，兩個平台的輸出相同。
