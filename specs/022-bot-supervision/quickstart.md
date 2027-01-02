# Quickstart: 驗證 bot 監督

介面見 [contracts/cli.md](./contracts/cli.md)，門檻見 [contracts/merge-gate.md](./contracts/merge-gate.md)，內容見 [contracts/bot-content.md](./contracts/bot-content.md)。

## 自動測試

需要 `git`、`uv`；整合測試需要網路。不需要 Orca，也不會使用真正的 GitHub 帳號。

```text
uv run --with pytest pytest
uv run --with pytest pytest tests/unit/test_supervise.py tests/unit/test_supervise_git.py tests/unit/test_orca_bot.py tests/unit/test_claude_md.py
```

預期全部通過，並在 CI 的 Linux 與 Windows 都通過。

| 情境 | 預期 | 需求 |
|---|---|---|
| 維護者目錄有未提交的變更時接手 | 該目錄與 `.git` 都沒有變化；影響要帶入的文件時拒絕 | FR-004、FR-013 |
| 文件不在 `main` | 建立只含這些文件的分支；`main` 也改過時拒絕 | FR-003 |
| 文件 PR 合併後再次新增、修改、改回或刪除文件並重新交付 | 前三種再以文件 PR 併入；刪除時拒絕 | FR-003 |
| 實作中的 spec 被維護者修改 | 不合併並提問；重做時從 plan 開始，以舊版合併時回報列出沒有實作的文件 | FR-013 |
| 有待回覆的提問時執行 `merge` | 拒絕 | FR-013 |
| 每一種交付狀態下重新交付各種變更，再依 `status` 的動作進行 | 走到結案，或停在要維護者處理的紅線；沒有一直被拒絕的動作 | FR-003、FR-013 |
| 文件 PR 開啟後 `main` 改變 | 不把衝突、已完成或已還原的文件併入 | FR-003、FR-009 |
| 進行中的 spec 被撤回或已由維護者完成 | 詢問繼續或放下；放下時保留 commit | FR-013 |
| CI 結束前判斷平台，或判斷後出現新的檢查 | 拒絕或重新判斷 | FR-009、FR-018 |
| 執行者直接 push 到遠端 | 交付時停止 | FR-007 |
| 前一個 PR 未合併 | 不提供下一份 spec | FR-002 |
| 在 clone 執行 `git push origin` | 失敗；`deliver` 成功 | FR-007 |
| 每一項門檻分別不通過、查不到或 commit 已改變 | 不合併 | FR-009、FR-010 |
| 每一種紅線，時間經過一天 | `adopt` 拒絕 | FR-013 |
| 一般提問在 179 秒與 180 秒 | 前者拒絕，後者採用 | FR-012 |
| 同一卡點第三次介入 | 拒絕；只有維護者回覆這個卡點的提問後才重新計算 | FR-011 |
| 含 `scope: requirement` 的自行決定 | 門檻不通過，維護者確認後通過；提問之後才有的決定要重新確認 | FR-009 |
| squash、merge、rebase 三種合併方式，以及每一步中斷後重跑 | 分支清理完成，`main` 是最新的，沒有重複的 PR | FR-006 |
| 一小時、結案 | 回報含全部介入與其他選項，包括停止之前的；未完成時拒絕結案；重新交付不延後總回報 | FR-015、FR-016 |
| 文字含機密、信箱或本機路徑 | 拒絕，輸出不含該值 | FR-017 |
| 有進展而超過 30 分鐘的步驟 | 不喚醒；沒有進展時喚醒一次 | FR-014 |

## 人工驗收

會使用模型用量，並在 GitHub 建立 PR。先部署本專案，再準備一個測試專案：預設分支是 `main`、有在 Linux 與 Windows 執行測試的 CI、兩份低風險的小型 spec 已 commit 但未進入 `main`。

1. 在維護者目錄留下一個與文件無關的未提交變更並記下 `git status`，把專案交給 Project Supervisor。首次在新的目錄啟動 Claude 時，可能需要信任該資料夾。
   預期依序合併文件 PR 與兩個 spec 的 PR，base 都是 `main`；過程中不需要輸入；維護者目錄的狀態不變（US1、SC-001、SC-005）。
2. 在一份 spec 的 checklist 留下未勾選的項目後交付，超過 3 分鐘不回覆。
   預期 bot 提醒一次並持續等待，沒有開始 implement（US2）。
3. 步驟執行中關閉執行者的對話。
   預期 bot 確認它已停止後放棄該步驟並重新派工，回報中有這次介入（US3）。
4. 監督超過一小時。
   預期每小時一次總回報，其他時間沒有訊息；結案後 automation 已移除（US4）。
5. 查看 automation 的執行紀錄，確認 precheck 能取得執行者的狀態（不是 `worker-unknown`）。
6. 在 Windows 重複第 1 步，確認 clone 的位置與行為相同（FR-018）。
