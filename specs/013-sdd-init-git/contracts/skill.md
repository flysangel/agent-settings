# Contract: SKILL.md 與 README

## home/skills/sdd-init/SKILL.md（英文）

- 仍只執行一次腳本；frontmatter 的觸發方式與參數不變。
- 回報項目 MUST 增加：每一行 `excluded`，以及所有 `Git:` 行（可能不只一行）；`remove` 也要回報 `Git:` 行。
- 失敗一節 MUST 說明結束碼 5：Spec Kit 已導入，失敗的是 repository 或初始 commit；回報失敗的步驟、原因與腳本列出的下一步後停止。
- MUST 禁止 Claude 自行執行 `git init`、`git add`、`git commit`、設定 git 身分、略過 hook 或簽章來補救。
- 「不 commit」一節 MUST 說明唯一的 commit 由腳本產生；維護者其他未提交的檔案留給維護者。

## home/skills/sdd-init/README.md（繁體中文）

MUST 說明：

- 不在任何 repository 內時，會建立 repository 與只含導入檔案的初始 commit；其他檔案不會被提交，需由維護者自行提交。
- 已在 repository 內時不 commit；無法確定時不建立並說明原因。
- 使用維護者既有的 git 身分、預設分支、簽章與 hook；沒有設定身分時 commit 會失敗。
- 失敗時保留了什麼，以及下一步。
- 移除時 repository 與所有 commit 都保留，檔案的刪除需由維護者提交。

MUST 移除「不是 repository 時不會建立 repository」等不再成立的敘述。

## README.md（繁體中文）

- 「在專案導入 Spec Kit」一節說明上述新行為的摘要。
- 新增 Spec Kit 官方流程與本專案流程的對照表，涵蓋 spec 對照表的七個階段；「建立 repository」一列寫成已由 `/sdd-init` 提供。
- 說明不安裝官方 git extension 的原因：它在每次 specify 之前建立分支，與 `/sdd-grill` 一次產生多份 spec、`/sdd-drive` 自行建立分支重疊。

## 不修改

`home/CLAUDE.md`、`sdd-update` 的 SKILL.md 與 README：它們的敘述仍然成立。
