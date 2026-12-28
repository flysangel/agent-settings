# Quickstart: 驗證 sdd-init 建立 git repository

輸出的完整格式見 [contracts/cli.md](./contracts/cli.md)。

## 前置需求

- `uv`、`git`、`bash` 在 `PATH` 上（Windows 為 Git Bash）；可以連線到 PyPI。
- 已設定 git 的 `user.name` 與 `user.email`。
- 以下的 `<repo>` 是本專案的路徑；情境都在新的暫存目錄執行，且暫存目錄不在任何 repository 內。

## 自動測試

```text
uv run --with pytest pytest
```

預期：全部通過；CI 的 `test` 與 `cross-platform` job 在兩個平台都通過。

## 情境 1：空目錄（US1）

```text
uv run <repo>/home/skills/sdd-init/scripts/sdd_init.py init
git log --oneline
git status --short
git ls-files -s .specify/scripts/bash
```

預期：結束碼 0；回報 repository 與 commit 識別碼；只有一個 commit；工作區乾淨；`.sh` 的模式都是 100755。

再執行一次 `init`。預期：只有 `… is already initialized. Nothing changed.`，仍只有一個 commit。

## 情境 2：已有維護者檔案（US1）

先建立 `notes.txt` 再執行 `init`。

預期：`git show --stat` 沒有 `notes.txt`；`git status --short` 顯示 `?? notes.txt`；回報提醒還有未提交的檔案。

## 情境 3：既有 repository（US2）

分別在 `git init` 後的根目錄（尚無 commit）、其子目錄與 worktree 執行 `init`。

預期：commit 數量與分支不變，子目錄內沒有新的 `.git`，輸出與 003 相同。

## 情境 4：無法確定（US2）

在目錄內建立內容為 `x` 的 `.git` 檔案，再執行 `init`。

預期：結束碼 0；導入完成；`Git:` 一行說明沒有建立 repository 與原因；`.git` 檔案不變。

## 情境 5：沒有設定身分

讓 `GIT_CONFIG_GLOBAL` 指向一個空檔案、設定 `GIT_CONFIG_NOSYSTEM=1`，再執行 `init`。

預期：結束碼 5；導入的檔案與 `.git` 都在；stderr 說明 `git commit` 失敗、需要設定身分，以及要執行的 `git commit` 指令。
設定身分後執行該指令，得到與情境 1 相同檔案的初始 commit。

## 情境 6：移除（US3）

在情境 1 之後加入並提交自己的檔案，再執行 `remove`。

預期：導入的檔案被刪除；`git log` 的兩個 commit 都在；回報 repository 被保留、刪除尚未提交。

## 在 Claude Code 內

部署後在空目錄輸入 `/sdd-init`。預期：Claude 只執行一次腳本，回報 `Git:` 的內容，不自行執行任何 git 指令。
