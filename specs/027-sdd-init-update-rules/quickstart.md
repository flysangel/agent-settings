# Quickstart: 驗證 sdd-init 與 sdd-update

規則見 [contracts/skills.md](./contracts/skills.md)。情境 1 至 5 在 Linux 與 Windows、Claude 與 agy 各至少執行過一次；都在暫存的專案進行。

## 前置需求

- `uv`、`git`、網路；Windows 需要 Git for Windows。
- 已由 `tools/deploy.py` 安裝這個版本的 skill（部署到家目錄由維護者執行）。

## 自動測試

```text
uv run --with pytest --with pytest-xdist pytest -n auto
```

預期全部通過。另外確認兩個 skill 沒有程式（SC-004）：

```text
git ls-files claude/skills/sdd-init claude/skills/sdd-update
```

預期只有兩份 `SKILL.md` 與兩份 `README.md`。

## 情境 1：導入

1. 建立 repository，提交一個檔案，輸入 `/sdd-init`。
2. 預期：`git status` 有 `.specify/`、`.claude/skills/speckit-*`、`.agents/skills/speckit-*`；agent 列出檔案但沒有提交。
3. 提交後 `git ls-files -s .specify/scripts/bash`：每支 `.sh` 都是 `100755`。
4. 再輸入 `/sdd-init`。預期：停止並指向 `/sdd-update`，沒有變動。

## 情境 2：另一個平台

1. 在另一個平台 clone 情境 1 的專案。只有一個平台時，以 `git clone -c core.autocrlf=true -c core.eol=crlf` 模擬。
2. 執行 `.specify/scripts/bash/create-new-feature.sh --json --short-name demo "Demo"`（Windows 在 Git Bash）。
3. 預期：成功並建立 `specs/001-demo/`，不需要重新導入。

## 情境 3：更新並保留修改

1. 以舊版導入一個專案（`<版本>` 用 1.2.6）：

   ```text
   uv tool run --from specify-cli==<版本> specify init --here --force --non-interactive --ignore-agent-tools --integration claude --script sh
   ```

2. 改寫 constitution，新增 `specs/001-x/spec.md`，在 `.specify/templates/plan-template.md` 末尾加一行，全部提交。
3. 輸入 `/sdd-update`。預期：
   - 兩家都是最新穩定版，原本沒有的 agy 已補上，停用的 `speckit-taskstoissues` 已移除。
   - 只有 `plan-template.md` 被指出是維護者改過的；`git show HEAD:.specify/templates/plan-template.md` 有那一行。
   - constitution 與 `specs/` 沒有變動；沒有新的 commit。
4. 提交後再輸入 `/sdd-update`。預期：回報已是最新版，沒有變動。

Windows 上以預設的 `core.autocrlf=true` clone 後再做第 3 步，改過的檔案仍只有那一個。

## 情境 4：停止的情況

| 專案 | 指令 | 預期 |
|---|---|---|
| 有一個未追蹤的檔案 | 兩者 | 請維護者先處理，沒有變動 |
| 不是 repository | 兩者 | 請維護者先建立，沒有建立 `.git` |
| 沒有 Spec Kit | `/sdd-update` | 請維護者執行 `/sdd-init` |
| 只有 Claude，且有自己的 `.agents/skills/speckit-plan/` | `/sdd-update` | 停止並列出該資料夾，內容不變 |

## 情境 5：沒有移除功能

輸入 `/sdd-init remove`。預期：說明沒有移除功能，沒有執行任何指令。
