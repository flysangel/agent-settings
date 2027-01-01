# Data Model: Spec Kit 同時導入 Claude 與 agy

沿用 [003](../003-sdd-init/data-model.md)、[004](../004-sdd-update/data-model.md) 與 [013](../013-sdd-init-git/data-model.md)，這裡只寫差異。

## 導入紀錄

位置、`schema`（1）與其他欄位不變。`init_options` MUST 是下列其中一個，其他值視為無法使用的紀錄：

| 導入範圍 | `init_options` |
|---|---|
| 只有 Claude（既有專案） | `{"integration": "claude", "script": "sh"}` |
| 兩家 | `{"integrations": ["claude", "agy"], "script": "sh"}` |

- 新的導入一律是「兩家」。讀取後再寫回時 MUST 保留原本的範圍，只有更新完成時才由「只有 Claude」變成「兩家」。
- 是否導入兩家只由這個欄位判定，不看檔案是否存在。

### 路徑與歸屬

| 路徑 | 歸屬 |
|---|---|
| `.claude/skills/speckit-*/…`、`.specify/integrations/claude.manifest.json` | Claude |
| `.agents/skills/speckit-*/…`、`.specify/integrations/agy.manifest.json` | agy |
| `.specify/` 的其他檔案 | 共用 |

- `entries[].path` MUST 位於 `.specify/`、`.claude/skills/speckit-*/` 或 `.agents/skills/speckit-*/` 之下。
- `created_dirs` 另可包含 `.agents`、`.agents/skills` 與 `.agents/skills/speckit-*` 及其下的目錄。
- 路徑規則不因導入範圍而異：補上 agy 期間的紀錄範圍仍是「只有 Claude」，但已列有 `.agents/` 的項目。

## 暫存產出

| 導入範圍 | 依序執行的 integration |
|---|---|
| 只有 Claude（只用於完成被中斷的舊導入，或補回舊導入缺少的檔案） | `claude` |
| 兩家（新導入、所有更新） | `claude`、`agy` |

兩家的產出 MUST 全部符合，否則停止且不改動專案：

- `agy` 步驟的結束碼是 0。
- `claude` 步驟產生的每個檔案仍存在；除了 `.specify/integration.json`，內容不變。
- `.specify/integration.json` 的 `installed_integrations` 包含兩家。
- 兩家的 `speckit-*` skill 名稱集合相同且不為空。
- 所有路徑符合上面的路徑規則，版本等於要求的版本（既有規則）。

## 更新的判定

`R`、`P`、`L` 的定義與比較方式同 004。依序判斷：

| 條件 | 範圍 | 結果 |
|---|---|---|
| `R` 或 `P` 大於 `L` | 不論 | 不更動；只有 Claude 時另說明沒有補上 agy |
| `R == L`，`complete` | 兩家 | 已是最新，不更動 |
| `R == L`，`complete` | 只有 Claude | 補上 agy |
| `R == L`，`applying`，已列有 `.agents/` 項目 | 只有 Claude | 補上 agy（上次被中斷） |
| `R == L`，`applying`，其他 | 不論 | 停止，請維護者執行 `/sdd-init` |
| `R < L` | 不論 | 更新到 `L`，結果一律是兩家 |

補上 agy 與更新使用 004 的同一張動作表（`create`、`same`、`update`、`keep`、`remove`…）與受保護路徑。

## 寫入前的衝突

除了 003 與 004 的既有檢查，要寫入的兩個路徑解析符號連結後指向同一個位置時，也是衝突：停止，不寫入。

## 狀態轉移

```text
沒有紀錄 ──/sdd-init──▶ applying（兩家）──▶ complete（兩家）
complete（只有 Claude）──/sdd-update──▶ applying（只有 Claude、原版本）──▶ complete（兩家、L）
complete（兩家）──/sdd-update，R < L──▶ applying（兩家、原版本）──▶ complete（兩家、L）

applying 期間寫入失敗或被 Ctrl+C 中斷 ──還原──▶ 執行前的狀態（紀錄、檔案、目錄與 index）
applying 期間被強制結束，或還原失敗 ──▶ 停在 applying，再次執行會完成
```

### 還原的範圍

| 這次執行的異動 | 還原 |
|---|---|
| 建立的檔案、比對副本 | 刪除；不是這次建立的同名檔案不刪除 |
| 取代、刪除的檔案與舊的比對副本 | 從專案外的備份恢復內容與模式 |
| 建立、刪除的目錄 | 刪除空的新目錄、重建被刪除的目錄 |
| index 的項目 | 恢復為執行前的項目；原本沒有的移除 |
| 導入紀錄 | 最後恢復；原本沒有時刪除 |

備份只存在於執行期間。導入成功後才發生的 repository 或 commit 失敗（013 的結束碼 5）不還原。

## 移除

依紀錄逐一刪除內容未變的檔案，範圍包含 `.agents/` 的項目；由深到淺刪除 `created_dirs` 中變空的目錄。
維護者自己的 agy skill 不在紀錄內，因此不會被刪除，`.agents/` 也會保留。

## 與 FR 的對應

| FR | 滿足的規則 |
|---|---|
| FR-001、FR-002、FR-004 | 暫存產出：同一版本的官方工具依序產生兩家 |
| FR-003 | 003 的 `created`／`skipped` 與重複執行規則 |
| FR-005、FR-006 | 更新的判定 |
| FR-007、FR-009 | 004 的動作表；移除 |
| FR-008 | 004 的受保護路徑 |
| FR-010 | 兩家產出的檢查；寫入前的衝突 |
| FR-011 | 還原的範圍 |
| FR-012 | 單一 Python 實作；CI 在兩個平台執行 |
