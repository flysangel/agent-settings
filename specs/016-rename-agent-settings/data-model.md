# Data Model: 專案改名為 agent-settings 並調整結構

未列出的部分維持 [001 的 data-model](../001-deploy-tool/data-model.md)。

## 對象

| 對象 | repo 目錄 | 安裝位置 | 本功能提供的內容 |
|---|---|---|---|
| Claude | `claude/`（原 `home/`） | `~/.claude/` | 原有的全部檔案，內容不變 |
| agy | `agy/` | 由後續功能決定 | 只有 `README.md`，不安裝 |
| Orca bot | `orca/` | 由後續功能決定 | 只有 `README.md`，不安裝 |

## 安裝紀錄

| | 舊 | 新 |
|---|---|---|
| 目錄 | `~/.claude/.claude-settings/` | `~/.claude/.agent-settings/` |

- 內含 `manifest.json`、`backups/`、`discarded/`；格式與 `schema`（1）不變，路徑都是相對的，搬移目錄時不需要改寫內容。
- 是目錄才視為舊的安裝紀錄。其中的 manifest 遺失或損毀時仍整個搬移（備份不遺失），歸屬判斷依 001 當成沒有紀錄。

## 本機 clone

| | 舊 | 新 |
|---|---|---|
| 目錄 | `~/.claude-settings/` | `~/.agent-settings/` |
| 預設 `origin` | `https://github.com/flysangel/claude-settings.git` | `https://github.com/flysangel/agent-settings.git` |

- 內有 `.git` 才視為舊的 clone。
- `origin` 只在等於舊預設值時改成新預設值。

## 遷移狀態

安裝紀錄與 clone 各自獨立判斷：

| 舊 | 新（任何東西） | 狀態 | 更新時 | 移除時 |
|---|---|---|---|---|
| 無 | 無 | 沒有安裝 | 以新名稱建立 | 沒有可移除的內容 |
| 無 | 有 | 已是新名稱 | 照常 | 照常 |
| 有 | 無 | 待遷移 | 沒有衝突時改名 | 直接使用舊的，不改名 |
| 有 | 有 | 並存 | 停止，結束碼 2 | 停止，結束碼 2 |

「已是新名稱」的 clone 路徑沒有 `.git` 時，setup 腳本依 001 以結束碼 1 停止。

更新時的狀態轉移（每一步中斷後，再次執行都從該列繼續）：

| clone | 安裝紀錄 | 下一步 |
|---|---|---|
| 舊 | 舊 | 改 `origin`、clone 改名 |
| 新 | 舊 | 清除舊暫存檔、安裝紀錄改名 |
| 新 | 新 | 照既有流程安裝；`applying` 的紀錄依 001 完成 |

缺少其中一項（例如 clone 已被維護者刪除）時，只處理存在的那一項。
