# Contract: `/sdd-init` 與 `/sdd-update`

兩個 `SKILL.md` 必須規定的行為；措辭由實作決定，不以測試檢查。理由見 [research.md](../research.md)，專案狀態的判斷見 [data-model.md](../data-model.md)。

## 共同規則

- 只由維護者啟動；不接受參數，有參數時說明用法並停止。沒有移除功能。
- Claude 與 agy 的規則相同，不需要安裝 agy。需要 `uv`、`git` 與網路。
- 全部指令在 repository 的最上層執行。任何指令失敗時回報它的訊息並停止，不重試、不改用其他方式、不還原；說明可用 git 還原。
- MUST NOT：commit、push、還原、建立 repository、手寫或修改 Spec Kit 的檔案、合併維護者的修改。

官方工具一律寫成（`<版本>` 由第一個指令得到）：

```text
uv tool run --from specify-cli@latest specify --version
uv tool run --from specify-cli==<版本> specify <子指令>
```

## `/sdd-init`

1. 檢查：是 repository；工作區乾淨；沒有 `.specify/`、`.claude/skills/speckit-*`、`.agents/skills/speckit-*`（直接看檔案，不看 git）。
2. 取得版本。
3. `init --here --force --non-interactive --ignore-agent-tools --integration claude --script sh`
4. `integration install agy --script sh --force`
5. 執行「跨平台的處理」。
6. 回報版本、全部變動的檔案、被 git 忽略的 Spec Kit 檔案，以及下一步：檢視後自行提交，再執行 `/sdd-grill`，或 `/speckit-constitution` 接著 `/speckit-specify`。

## `/sdd-update`

1. 檢查：是 repository；工作區乾淨；有 `.specify/integration.json`；尚未安裝的那一家沒有 `speckit-*` 資料夾。
2. 取得版本。兩家都有且版本相同時回報並結束；專案版本較新時停止。
3. 在 LF 的暫存 clone 執行 `integration status --json`，記下改過的檔案，再刪除暫存 clone。兩家都有時，結束碼 1 加上 `unsafe-multi-install` 是預期的。
   有 Spec Kit 檔案沒有進 git 時停止。
4. 已安裝的每一家：`integration upgrade <家> --script sh --force`
5. 還沒有的那一家：`integration install <家> --script sh --force`
6. 有 `.specify/workflows/speckit/` 時：`workflow remove speckit`
7. 與 `/sdd-init` 第 3 步相同的 `init`。
8. 執行「跨平台的處理」。
9. 回報：
   - 版本的變化與全部變動的檔案。
   - 其中哪些是維護者改過的，以及用 `git diff HEAD -- <檔案>` 比較、用 `git show HEAD:<檔案>` 取得舊內容；由維護者決定。
   - constitution 或 `specs/` 有變動時，指出檔案並提醒還原。
   - 有 `.specify/sdd-init.json` 或 `.specify/sdd-update/` 時，說明是舊版 skill 留下的，可以自行刪除。

## 跨平台的處理

1. `git check-attr eol -- .specify/scripts/bash/common.sh` 不是 `lf` 時，建立 `.specify/.gitattributes`：

   ```text
   # Added by the sdd-init / sdd-update skill; not a Spec Kit file.
   scripts/bash/*.sh text eol=lf
   ```

   檔案已存在時不修改，回報要加入的第二行。
2. `git add --chmod=+x -- ".specify/scripts/bash/*.sh"`

## README

- 兩個 skill 的 README（繁體中文）：用途、用法、前置需求、停止的情況、做了什麼、`.specify/.gitattributes` 是自己建立的、如何取回修改、沒有移除功能。
- Windows 執行 Spec Kit 的腳本需要 Git Bash。
- 根目錄 README 刪除 `remove`、代建 repository、初始 commit 與 `.new` 比對副本的說明。
