# Data Model: agy 的全域設定與部署

未列出的部分維持 [001](../001-deploy-tool/data-model.md) 與 [016](../016-rename-agent-settings/data-model.md) 的 data-model。

## 部分（part）

| 欄位 | Claude | agy |
|---|---|---|
| 來源 | `claude/` 全部 | `agy/plugins/` 全部，加上由 `claude/CLAUDE.md` 對應的規則檔 |
| 目標資料夾 | `~/.claude/` | `~/.gemini/config/` |
| 安裝紀錄 | `~/.claude/.agent-settings/` | `~/.gemini/config/.agent-settings/` |
| 輸出的路徑前綴 | 無 | `~/.gemini/config/` |
| 啟用條件（安裝、更新） | 一律 | `PATH` 上有 `agy` |
| 舊名稱的遷移 | 依 016 | 不適用，沒有舊安裝 |

- `manifest.json`、`backups/`、`discarded/` 的格式與 `schema`（1）不變，兩部分各自獨立。
- 來源排除 `.gitkeep` 與 `__pycache__`；`agy/README.md` 不在來源內。

## 部署到 agy 的檔案

位置相對於 `~/.gemini/config/plugins/agent-settings/`：

| 檔案 | 來源 | 內容 |
|---|---|---|
| `plugin.json` | `agy/plugins/agent-settings/plugin.json` | `name`、`version`、`description` |
| `hooks.json` | `agy/plugins/agent-settings/hooks.json` | push 攔截的 `PreToolUse` hook |
| `hooks/block_push.py` | `agy/plugins/agent-settings/hooks/block_push.py` | 判斷並回覆是否攔截 |
| `rules/AGENTS.md` | `claude/CLAUDE.md` | 共用偏好，內容逐位元組相同 |

規則：`agy/plugins/agent-settings/rules/AGENTS.md` MUST NOT 存在於 repo，否則同一個目標有兩個來源；`deploy.py` 遇到時以錯誤停止。

## 執行順序

| 步驟 | 安裝、更新 | 移除 |
|---|---|---|
| 1 | 檢查新舊名稱並存（016） | 同左 |
| 2 | 規劃每個啟用的部分；沒有 agy 時記下略過 | 規劃每個有安裝紀錄的部分 |
| 3 | 任一部分有衝突且沒有 `--replace`：列出全部衝突，結束碼 2，不寫入 | 同左 |
| 4 | 遷移舊名稱（016） | 無 |
| 5 | 依序套用 Claude、agy | 依序移除 Claude、agy |

## agy 部分的狀態

| 有 `agy` | 有安裝紀錄 | 安裝、更新 | 移除 |
|---|---|---|---|
| 否 | 否 | 略過並說明 | 沒有可移除的內容 |
| 否 | 是 | 略過並說明，已部署的檔案不動 | 移除 |
| 是 | 否 | 部署 | 沒有可移除的內容 |
| 是 | 是 | 更新；紀錄為 `applying` 時依 001 完成 | 移除 |

第 5 步在 Claude 完成後、agy 完成前中斷時，再執行一次：Claude 沒有異動，agy 依自己的紀錄繼續。

## 呼叫者的身分

| `AGENT_SETTINGS_WORKER` | `rootConversationId` 與 `conversationId` | 身分 | push |
|---|---|---|---|
| `1` | 任何 | worker | 攔截 |
| 其他或沒有 | 兩者都有且不同 | worker（subagent） | 攔截 |
| 其他或沒有 | 相同，或缺少任一個 | 維護者直接使用 | 不攔截 |
