# Contract: 合併門檻

每項結果是 `pass`、`fail`、`pending`（CI 執行中或 GitHub 尚未算出）或 `needed`（缺少 bot 的判斷）。全部是 `pass` 才合併；查不到的資料不算通過。

## spec 的 PR

| 條件 | FR-009 | 依據 | 維護者可確認 |
|---|---|---|---|
| `complete` | 1 | `sdd-drive` 的狀態是 `done` | 否 |
| `tests` | 2 | 該 spec 最後一筆測試通過，且 `head` 等於 PR 的 commit | 否 |
| `ci` | 2 | 至少一項檢查，且沒有失敗、取消或執行中的檢查 | 否 |
| `platforms` | 2 | `ci` 通過之前是 `pending`。之後由 bot 判斷，檢查或結果改變時重新判斷：專案支援的平台都有實際執行的檢查；略過的檢查逐項列出 | 否 |
| `pull-request` | 2、FR-006 | base 是 `main`、不是草稿、沒有衝突或未完成的審查要求；本地、遠端與 PR 是同一個 commit | 否 |
| `protected` | 3 | 差異沒有改到下列受保護的檔案 | 是 |
| `secrets` | 3 | 要交付的每一個 commit 新增的行都沒有疑似機密，包括後來刪除的；只輸出檔案與行號 | 是 |
| `leftovers` | 3 | bot 判斷：沒有除錯殘留 | 是 |
| `acceptance` | 4 | bot 判斷：`tasks.md` 的備註沒有需要維護者親自驗收的阻斷事項 | 是 |
| `risk` | 4 | bot 判斷 `low` 才通過；`high` 的範圍見 research R7 | 是 |
| `decisions` | 5 | 該 spec 沒有 `scope: requirement` 的 `adoption` 或 `intervention` | 是 |
| `spec-version` | 3、FR-013 | 實作期間維護者沒有修改這份 spec 的文件，且它仍在交付範圍、沒有在 `origin/main` 完成（data-model.md §4）；否則是 `fail` 並列出原因與路徑 | 是 |
| `questions` | FR-013 | 沒有待回覆的提問；有時是 `pending` 並列出編號，不分 spec 與種類 | 否 |

受保護的檔案：constitution、所有 `spec.md`、`checklists/`、`plan-input.md`、其他 spec 的資料夾、Spec Kit 的檔案（與 `sdd_drive.py` 的 `PROTECTED_DIRS`、`PROTECTED_FILES` 相同）與兩家的 `speckit-*` skill。
這份 spec 的文件在分支頂端與維護者的最新版本相同時（`redo` 帶入），不算意外改動。

## 文件 PR

- `ci`、`platforms`、`pull-request`、`secrets`、`questions` 與上表相同。
- `content`：對目前的 `origin/main` 重新計算 `docs` 要併入的文件；每一項差異必須與它逐位元組相同，或 `main` 已有相同內容。`main` 在分岔後改過同一份文件而還沒有相同內容，有 `docs-conflict`，或含已撤回、已完成 spec 的文件時是 `fail`。不能由維護者在對話中代替，必須重新交付；全部撤回時由維護者關閉 PR。

## 結果的處理

| 結果 | 處理 |
|---|---|
| `pending` | 結束該回合，等 `check.py` 喚醒。PR 沒有任何檢查時先 `wait` 10 分鐘，之後仍沒有就視為 `fail` |
| `needed` | bot 檢查差異後執行 `judge` |
| `tests`、`ci` 為 `fail` | 依介入規則修補，最多 2 次；沒有設定 CI 時改問維護者 |
| `pull-request` 為 `fail` | 依原因處理；衝突是紅線 |
| `protected`、`secrets` 為 `fail` | 紅線 `protected-or-diverged` |
| `questions` 為 `pending` | 結束該回合，等維護者回覆 |
| `spec-version` 為 `fail` | 紅線 `spec-change`：保留 PR，詢問依新版重做（`redo`）或以舊版合併（`confirm`）；不再需要的 spec 改問繼續（`confirm`）或放下（`drop`） |
| 其他 `fail` | 保留 PR，以 `merge-confirmation` 提問並說明原因 |

- `confirm` 只能用於「可確認」的條件，且綁定 PR 目前的 commit；`spec-version` 改為綁定提問時的情況與這次實作。提問之後 commit 改變時也必須重新提問。
  必須指出維護者已回覆的提問：`protected` 與 `secrets` 用 `protected-or-diverged`，`spec-version` 用 `spec-change`，其餘用 `merge-confirmation`。
  `decisions` 與 `spec-version` 的確認只涵蓋提問時記下的內容，之後有新的決定或修改就必須重新提問。確認後由 `merge` 重新檢查其餘條件再合併。
- 合併時指定已檢查的 commit，檢查之後有新的 push 就會失敗。
