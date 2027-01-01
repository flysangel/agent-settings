# Contract: 合併門檻

每項結果是 `pass`、`fail`、`pending`（CI 執行中或 GitHub 尚未算出）或 `needed`（缺少 bot 的判斷）。全部是 `pass` 才合併；查不到的資料不算通過。

## spec 的 PR

| 條件 | FR-009 | 依據 | 維護者可確認 |
|---|---|---|---|
| `complete` | 1 | `sdd-drive` 的狀態是 `done` | 否 |
| `tests` | 2 | 該 spec 最後一筆測試通過，且 `head` 等於 PR 的 commit | 否 |
| `ci` | 2 | 至少一項檢查，且沒有失敗、取消或執行中的檢查 | 否 |
| `platforms` | 2 | bot 判斷：專案支援的平台都有實際執行的檢查；略過的檢查逐項列出 | 否 |
| `pull-request` | 2、FR-006 | base 是 `main`、不是草稿、沒有衝突或未完成的審查要求；本地、遠端與 PR 是同一個 commit | 否 |
| `protected` | 3 | 差異沒有改到下列受保護的檔案 | 是 |
| `secrets` | 3 | 要交付的每一個 commit 新增的行都沒有疑似機密，包括後來刪除的；只輸出檔案與行號 | 是 |
| `leftovers` | 3 | bot 判斷：沒有除錯殘留 | 是 |
| `acceptance` | 4 | bot 判斷：`tasks.md` 的備註沒有需要維護者親自驗收的阻斷事項 | 是 |
| `risk` | 4 | bot 判斷 `low` 才通過；`high` 的範圍見 research R7 | 是 |
| `decisions` | 5 | 該 spec 沒有 `scope: requirement` 的 `adoption` 或 `intervention`；未指明 spec 的，從最近一次 spec 的合併之後計入 | 是 |

受保護的檔案：constitution、所有 `spec.md`、`checklists/`、`plan-input.md`、其他 spec 的資料夾、Spec Kit 的檔案（與 `sdd_drive.py` 的 `PROTECTED_DIRS`、`PROTECTED_FILES` 相同）與兩家的 `speckit-*` skill。

## 文件 PR

- `ci`、`platforms`、`pull-request`、`secrets` 與上表相同。
- `content`：差異只有 research R3 列出的檔案，且與交付的 commit 逐位元組相同。不能由維護者在對話中代替，必須重新交付。

## 結果的處理

| 結果 | 處理 |
|---|---|
| `pending` | 結束該回合，等 `check.py` 喚醒。PR 沒有任何檢查時先 `wait` 10 分鐘，之後仍沒有就視為 `fail` |
| `needed` | bot 檢查差異後執行 `judge` |
| `tests`、`ci` 為 `fail` | 依介入規則修補，最多 2 次；沒有設定 CI 時改問維護者 |
| `pull-request` 為 `fail` | 依原因處理；衝突是紅線 |
| `protected`、`secrets` 為 `fail` | 紅線 `protected-or-diverged` |
| 其他 `fail` | 保留 PR，以 `merge-confirmation` 提問並說明原因 |

- `confirm` 只能用於「可確認」的條件，且綁定 PR 目前的 commit。`decisions` 的確認只涵蓋它之前的自行決定，之後有新的就必須重新確認。確認後由 `merge` 重新檢查其餘條件再合併。
- 合併時指定已檢查的 commit，檢查之後有新的 push 就會失敗。
