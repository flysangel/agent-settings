# Contract: bot 的規則、skill 與全域規則

取代 [021 的內容規定](../../021-orca-bot-deploy/contracts/bot-content.md)中與下文不同的部分；[底稿](../../021-orca-bot-deploy/contracts/soul-baseline.md)仍是 `SOUL.md` 的基礎，下表以外逐字保留。

## SOUL.md

| 位置 | 調整 | 依據 |
|---|---|---|
| 照 `sdd-drive` skill 的規範操作 | bot 直接使用 `sdd_drive.py` 判定與驗收並派工；步驟與 spec 是否完成只依它的結果 | FR-001、原則 VIII |
| 一個 Spec 一個 PR | 先以獨立的 PR 併入文件；依編號一次一份，前一份合併後從最新的 `main` 開始 | FR-002、FR-003、FR-006 |
| 保持工作區乾淨 | 在專用工作目錄進行，不更動管理者的目錄 | FR-004、FR-005 |
| 新增一項 | 只有 bot push 與合併；執行步驟的 agent 不得 push | FR-007 |
| 紅線 | 加上 checklist 有未勾選的項目、`plan-input.md` 有尚未套用或無法判讀的項目；管理者未提交的改動限定為會受影響的 | FR-013 |
| 紅線 | 實作中的 spec 被管理者修改時停止並保留 PR，詢問依新版重做或以舊版合併 | FR-013、research R15 |
| 合併門檻第 4 項 | 加上高風險的範圍，以及在跨家驗證提供之前等管理者確認 | research R7 |
| 合併門檻第 5 項 | 自行決定需求取捨或規格邊界時保留 PR；其他技術決定照常合併 | FR-009 |
| 切回主分支更新 | 指專用工作目錄 | FR-004 |
| 追蹤節奏 | 「毫無進展」的定義、以文字提問、紀錄與回報由 `supervise.py` 產生 | FR-014 到 FR-016 |

021 的其他規定（不含 `Never` 段落、對話 ID、路徑、信箱、特定專案）不變。

## skills/sdd-watch

- `SKILL.md`（英文）：依 `supervise.py status` 的 `action` 說明每一步。必須包含：
  1. 接手：`handover`，再建立每 3 分鐘的 automation（precheck 為 `check.py`，逾時 120 秒，在目前的對話執行）。交付即為開始範圍內所有 spec 的授權，不再逐份詢問。
  2. 派工：`start` → `orca agent launch`（`--agent claude`，工作目錄是 clone，`prompt` 原樣）→ `dispatch` → 結束該回合。啟動的回覆遺失時以 `--retry-launch` 重送，不另開一個。
  3. 驗收：執行者結束後讀取 `SDD-REPORT`，執行 `finish`，以輸出為準。沒有報告時先確認執行者已停止，再 `abandon` 並重新派工。
     `gaps-found` 先看 `findings`：單純漏做以 `intervene --stage check` 登記後繼續，其他的先提問或列為紅線；超過 2 次時是紅線。
  4. 用量用完：能得知重置時間時 `wait`，不計為失敗；無法自動恢復時是紅線。
  5. `--ignore-checklists` 與 `keep-plan` 只在維護者明確決定後使用；不勾選 checklist，不修改 `plan-input.md`。
  6. 執行者留下未提交的變更：檢查沒有機密與受保護的檔案後，由 bot commit 到 spec 分支並登記介入，不捨棄。
  7. 合併只使用 `merge`，不直接使用 `gh pr merge` 或 `git push`。
  8. `adopt` 前先確認對話中沒有維護者的回覆。之後才收到的不同意見，等目前的步驟結束再處理。
  9. 沒有需要處理的事項時回 `NO_REPLY`。
  10. 結案回報送出後移除 automation；clone 保留。
  11. `spec-changed`：以紅線 `spec-change` 提問並說明哪些文件被修改。維護者選擇重做時 `redo`，選擇以舊版合併時 `confirm --condition spec-version`；不自行選擇。
      spec 已不再需要時改問繼續或放下；選擇放下時先請維護者關閉 PR，再 `drop`。`main` 已刪除或完成該 spec 時，建議放下並說明繼續會有衝突。
  12. 提問的 `--spec` 與 `--stage`：`decision` 一律指明 spec，影響整個專案的記在進行中或下一份；`limit` 之後的提問帶該卡點的 `--stage`，用量的提問不帶。
  13. `confirm` 帶維護者已回覆的提問編號；沒有對應的提問時先提問。
  14. `platforms` 在 CI 通過後才判斷。文件 PR 的內容全部撤回時，請維護者關閉 PR。`not-handed-over-spec` 若是維護者已完成的 spec，說明要先合併到 `main`。
- `README.md`：繁體中文簡述，包含 clone 的位置與紀錄的位置。
- `scripts/supervise.py`、`scripts/check.py`：`dependencies = []`，只用標準函式庫。

## claude/CLAUDE.md

Git 段的第三條改為（預期同步調整，仍是一條規則與一個預期）：

```markdown
- 只在我明確要求時才 push。例外：交給 Project Supervisor 監督的專案，由它依合併門檻 push 與合併；執行步驟的 agent 一律不 push。
  預期：一般對話 commit 後遠端沒有變化；監督中的專案只有 bot 會 push。
```

agy 的共用偏好由同一份檔案產生，不另外修改。
