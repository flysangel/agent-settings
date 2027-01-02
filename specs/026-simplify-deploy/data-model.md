# Data Model: 部署工具精簡

## 安裝位置

| 部分 | 安裝位置 | 來源 | 略過條件 |
|---|---|---|---|
| Claude | `~/.claude` | `claude/` | 無 |
| agy | `~/.gemini/config` | `agy/plugins/` → `plugins/`；`claude/CLAUDE.md` → `plugins/agent-settings/rules/AGENTS.md`；`claude/skills/` → `plugins/agent-settings/skills/`（`SKILL.md` 經改寫） | `PATH` 上沒有 `agy` |
| bot | `~/.orca/bots/<資料夾>` | `orca/project-supervisor/` | 沒有名為 `Project Supervisor` 的 bot |

來源中名為 `.gitkeep` 或 `__pycache__` 的檔案與資料夾不部署。

## 安裝清單

位置：`<安裝位置>/.agent-settings/manifest.json`，每處一份。UTF-8、LF。

```json
{
  "entries": [
    {"path": "CLAUDE.md", "sha256": "<上次寫入內容的 SHA-256>"}
  ]
}
```

| 欄位 | 規則 |
|---|---|
| `path` | 相對於安裝位置，以 `/` 分隔，在清單內唯一，依字母排序 |
| `sha256` | 本工具上次寫入、或確認與 repo 相同的內容 |

- 不含絕對路徑、時間或個人資料。
- 讀取時忽略其他欄位。有 `status` 且不是 `complete` 時視為沒有清單（[research.md](./research.md) R7）。
- 不存在、無法解析或缺少必要欄位時視為沒有清單：不能證明任何檔案是自己的。
- 內容沒有改變時不重寫。
- 同一資料夾內的 `backups/` 與 `discarded/` 是舊版留下的，不讀取、不刪除。

## 檔案的分類

每處寫入前，對來源與清單的所有路徑各得出一個結果：

| repo 提供 | 在清單內 | 磁碟上 | 結果 | 輸出 |
|---|---|---|---|---|
| 是 | 否 | 不存在 | 建立 | `created` |
| 是 | 否 | 已存在（不論內容） | **衝突** | `conflict` |
| 是 | 是 | 不存在 | 建立 | `created` |
| 是 | 是 | 等於 repo 版本 | 不動；清單的雜湊不同時補記 | 無 |
| 是 | 是 | 等於清單的雜湊 | 覆蓋 | `updated` |
| 是 | 是 | 都不同 | 覆蓋 | `updated` 加 `modified since install` |
| 否 | 是 | 不存在 | 移出清單 | 無 |
| 否 | 是 | 等於清單的雜湊 | 刪除 | `deleted` |
| 否 | 是 | 不同 | 刪除 | `deleted` 加 `modified since install` |

「已存在」包含失效的 symlink。下列情況也是**衝突**，列出佔用位置的路徑：

- 來源或清單的路徑在磁碟上是資料夾。
- 需要資料夾的位置（含安裝位置本身與它的上層）是檔案；該檔案是本次會刪除的自己的檔案時除外。

## 一處的狀態

```text
檢查 ──有衝突──▶ 停止：這一處不寫入、不刪除，清單不變
  │
  └─沒有衝突──▶ 刪除 → 建立與覆蓋 ──▶ 完成
                 （每個檔案之後存清單；中斷時再執行即接續）
```

先刪除再寫入，repo 把一個檔案改成同名資料夾時才能直接更新。
刪除後空了的上層資料夾一併移除，到安裝位置為止。
