# sdd-init

在目前的專案導入最新穩定版的 [Spec Kit](https://github.com/github/spec-kit)，讓 Claude 與 agy 都能使用。
這個 skill 是一份規則文件：agent 依規則執行 Spec Kit 官方工具 `specify`，Spec Kit 的檔案都由官方工具產生。

## 啟動限制

兩家指令相同，只由維護者啟動。

- Claude：設定為 agent 無法自行觸發。
- agy：沒有這種設定，只能靠 skill 內的規則限制（不是維護者要求時，先詢問、不執行任何指令），保證程度比 Claude 低。
- `agy` 位於 `PATH` 上時，本 repo 的 `tools/deploy.py` 會一併把這個 skill 安裝到 agy 的 plugin。

## 用法

在要導入的專案輸入 `/sdd-init`。不接受參數；有參數時只說明用法並停止。

完成後回報版本、全部變動的檔案、被 git 忽略的 Spec Kit 檔案，以及下一步：
自行檢視並提交，再執行 `/sdd-grill`，或 `/speckit-constitution` 接著 `/speckit-specify`。

## 前置需求

- `uv`、`git` 與網路。不需要安裝 agy。
- Windows 執行 Spec Kit 的腳本需要 Git Bash。

## 會停止的情況

下列任一情況，在寫入任何檔案前停止：

- 專案不是 git repository（請先自行建立）。
- 工作區有未提交的變更，包含未追蹤的檔案（請先提交或處理）。
- 已有 `.specify/`、`.claude/skills/speckit-*` 或 `.agents/skills/speckit-*`。已經導入過的專案請改用 `/sdd-update`。

執行中任何指令失敗時，回報它的訊息並停止，不重試、不改用其他方式，也不自動還原。

## 做了什麼

1. 取得 Spec Kit 最新穩定版的版本號，之後都用這一版。
2. 以官方工具導入兩家：

   | 使用者 | Spec Kit skill 的位置 |
   |---|---|
   | Claude | `.claude/skills/speckit-*` |
   | agy | `.agents/skills/speckit-*` |

3. 需要時建立 `.specify/.gitattributes`，讓 `.specify/scripts/bash/*.sh` 在 Windows 也維持 LF 換行。
   這是 **這個 skill 自己建立的檔案，不是 Spec Kit 的檔案**。檔案已存在時不修改，只回報要加入的那一行。
4. 以 `git add --chmod=+x` 把 `.sh` 加入暫存區，記下執行權限。在一個平台導入並提交後，另一個平台不需要重新導入。

不提交、不 push，由你檢視後自行提交。

## 還原與取回內容

導入前工作區是乾淨的，所以導入造成的變動都能用 git 檢視與還原。用 `git status --untracked-files=all` 查看變動。
要放棄整次導入（包含失敗後留下的檔案），在 repository 最上層執行：

```text
git restore --staged --worktree .
git clean -nd
git clean -fd
```

`git clean -nd` 只列出將刪除的檔案，確認後才執行 `git clean -fd`。如果導入後你又改了其他內容，這些指令也會一併丟棄。
被 git 忽略的檔案不受這些指令影響，需自行處理。

## 沒有移除功能

想移除已提交的 Spec Kit 時，用 git 還原該次提交，或自行刪除檔案。
