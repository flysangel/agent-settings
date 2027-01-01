# sdd-drive

spec 確認之後，由子 session 依編號一份一份地把每份 spec 做完：plan、tasks、implement，接著由腳本親自執行測試，
最後再開一個子 session 以 Spec Kit 的對照檢查（`speckit-converge`）確認沒有漏做，才開始下一份。過程不等你核可，
只在失敗或中斷時停止並回報。

## 用法

| 指令 | 作用 |
|---|---|
| `/sdd-drive` | 從第一份未完成的 spec 的下一個步驟開始，依序做到全部完成或停止 |

- 只能由維護者在主 session 輸入 `/sdd-drive` 啟動（`disable-model-invocation: true`），Claude 不會主動使用；沒有參數。
- 主 session 只執行腳本、等待與回報，不親自做 plan、tasks、實作或對照檢查；子 session 無法啟動時也不會改為親自做。
- 每個步驟結束時回報一兩行：spec、步驟、結果、要求的模型與實際使用的模型、選擇的理由。

## 前置需求

- 專案已導入 Spec Kit（`/sdd-init`），且有 `speckit-plan`、`speckit-tasks`、`speckit-implement`、`speckit-converge` 這幾個 skill；已有 spec
  （`/sdd-grill` 或 `/sdd-rebuild` 產生）。
- 同時部署 `sdd-grill`：腳本載入它的 Spec Kit 狀態判定與機密樣式。
- 只需要 Claude Code 本身與 `uv`：子 session 是腳本以 `claude -p` 啟動的無頭 session，腳本 `scripts/sdd_drive.py`
  以 `uv run` 執行、只用 Python 標準函式庫。不使用 Orca 或其他協調工具。

## 什麼算「完成」

- 任務全部勾選、測試通過（測試指令取自該 spec 的 plan.md 的 `**Testing**:` 行，由腳本親自執行，不採信子 session 的說法），
  而且對照檢查沒有找到漏做。plan 或 tasks 若只是未填寫的範本，不算已產生。
- **既有的基準**：本 skill 第一次在這個專案寫入紀錄時，任務已經全部勾選的 spec 是既有的基準，只需要測試通過，
  不做對照檢查（你想驗證時可以自己執行 Spec Kit 的對照檢查）。之後若在它的 tasks.md 加了新任務並由本 skill 補做，
  就改為需要測試與對照檢查。

## 技術內容

整個專案的限制寫在 constitution；單一功能的限制與非限制寫在 `specs/<name>/plan-input.md`（由 `/sdd-grill` 或
`/sdd-rebuild` 產生，可以直接修改，不得含密碼、金鑰、權杖等機密值）：

```markdown
# Plan input

- [constraint] 只使用標準函式庫
- [not-a-constraint] 偏好單一執行檔
```

一行一項，以 `[constraint]` 或 `[not-a-constraint]` 開頭；縮排兩個以上空白的下一行接續該項。
可以有空白行、`#` 標題與 `<!-- -->` 註解；其他任何一行都是問題。

- 每個 plan 子 session 收到該檔的全部項目：`[constraint]` 必須遵守，`[not-a-constraint]` 只供參考，並在 research.md
  逐項寫下如何處理。任何子 session 都不得修改這個檔案。
- 限制做不到或互相衝突（含與 constitution、spec 衝突）時不改用其他作法：以失敗停止，寫出是哪一項與原因。
- 沒有這個檔案的 spec，行為不變。

### plan 之後修改或新增項目

已有 plan 的 spec（包括已完成的）若修改或新增了項目，`/sdd-drive` 會停止並列出尚未套用的項目，不算失敗；
只刪除或重新排列不會停止。兩個選擇：

1. **重做 plan**：你刪除該 spec 的 `plan.md` 與 `tasks.md`（若有）、commit，再輸入 `/sdd-drive`。skill 不會替你刪除。
2. **維持原樣**（包括 plan 其實已考慮過）：明確告訴 Claude，它以 `keep-plan --spec <dir>` 記下後繼續。

`plan-input.md` 有無法判讀的行或疑似機密時也會停止（只指出檔案、行號與原因，不顯示內容），須由你修正，
`keep-plan` 不接受。你自己以 `/speckit-plan` 產生的 plan 沒有套用紀錄，所以會停一次。

## 實作前的 checklist

`specs/<name>/checklists/` 內的 checklist 由你審查。開始實作前只要有未勾選的項目（或檔案無法讀取），`/sdd-drive`
就會停止，列出每個 checklist 與未完成數量。這不算失敗，不增加失敗次數，也不會替你勾選。兩個選擇：

1. **審完**：勾選全部項目、commit，再輸入 `/sdd-drive`。
2. **仍要繼續**：看過清單後明確告訴 Claude，它就開始實作。
   實作結束前不要修改 checklist，否則這次實作會被計為失敗。

- 仍要繼續**只有一次有效**：只適用這份 spec 的這一次 `/sdd-drive`；之後再輸入 `/sdd-drive` 而要進入實作時
  （包括中斷後接續與補做漏做的項目），仍有未勾選的項目就會再停止一次。
- 用量上限後的自動接續視為同一次，不重新停止。
- 子 session 不得修改任何 checklist；被改動時以失敗停止並列出檔案。
- 沒有 checklist 或已全部勾選的 spec，行為不變。

## 會在什麼情況停止

- `plan-input.md` 有尚未套用的項目或有問題：見[技術內容](#技術內容)。
- 開始實作前 checklist 有未勾選的項目：見[上一節](#實作前的-checklist)，不算失敗。
- 任何步驟失敗（子 session 回報失敗、檔案狀態不符合它的說法、測試失敗）：停止整個流程，不跳過、不開始後面的 spec；
  回報是哪一份、哪個步驟與原因。需求有矛盾時，子 session 不修改 spec 或 constitution，而是以失敗回報，由你修正。
- 對照檢查找到漏做：漏做的項目已作為未勾選任務附加到 tasks.md 並 commit，流程停止並逐項列出；不自動修正。
  多做的工作（`unrequested`）也會被列出而停止。
- 子 session 沒有回報就結束、API 錯誤（例如未登入）：回報後停止，不算失敗。
- 用量上限沒有重置時間（例如每月的花費上限）、或自動接續之後又遇到用量上限：回報後停止，不算失敗。
- 工作區有你尚未提交的變更：請你先提交或處理，本 skill 不捨棄、不 stash、也不替你 commit。

## 如何接續

再輸入一次 `/sdd-drive`。進度每次都依專案內檔案的實際狀態重新判定，已完成的 spec 與步驟不重做：
失敗的步驟在你修正後重試；被中斷的子 session 以同一個 session 接續（不計入失敗）；對照檢查找到的漏做會先補做，
再重新測試與檢查。同一個專案同時只會有一個流程在執行。

## implement 的平行執行

同一份 spec 中標 `[P]` 的任務，由 implement 子 session 分批交給多個 subagent 同時執行；沒有標 `[P]` 的任務依序執行。
你不需要多下指令。tasks 階段也會在設計允許時，把工作拆成改不同檔案的 `[P]` 任務。

- 每批開始前，腳本以一次極小的 `claude -p`（`haiku`，約 600 個輸入 token）查詢 5 小時用量還剩多少，決定這一批最多幾個：

  | 剩餘用量 | 最多同時執行 |
  |---|---|
  | 80% 以上 | 不設上限 |
  | 50% 至未滿 80% | 5 個 |
  | 30% 至未滿 50% | 2 個 |
  | 未滿 30% | 1 個，不會因用量低而主動停止 |
  | 查不到 | 2 個，回報會註明 |

  只看 5 小時用量，不看 7 天用量。整批結束後才開始下一批，執行中的任務不會因上限降低而中止。
- 會改到同一個檔案的任務不會在同一批。
- subagent 只做一個任務、只改指派的檔案；勾選 tasks.md 與 commit 都由 implement 子 session 進行。
- subagent 的模型依任務性質選擇，不會比 implement 子 session 的模型更強。
- **有任務失敗時**：同批其他任務做完並 commit，不再開始新任務，流程以失敗停止並列出完成與失敗的任務。失敗任務留下的變更放在
  獨立、註明未完成的 commit，由你檢視或還原。修正後再輸入一次 `/sdd-drive`，只做未完成的任務。
- 中斷時不算失敗；接續時已勾選的任務不重做，未勾選的先檢查檔案現況。
- 回報會列出每一批的任務、上限、剩餘用量、各任務的模型與結果，以及標了 `[P]` 卻沒有走批次的任務。

## 用量上限的自動接續

子 session 因**有重置時間**的用量上限中斷時，不算失敗、不計入重試次數。負責等待的 driver 行程（由腳本以脫離終端機的方式啟動）
會等到重置時間再加 2 分鐘，以同一個 session 自動接續一次，你不需要輸入任何指令；你也可以在等待期間要求取消。
代價：driver 在你關閉終端機或離開後仍會在重置時接續一次並消耗用量；它只接續被中斷的那個步驟、結束後不留行程，
結果寫在紀錄裡，下一次 `/sdd-drive` 會先告訴你你不在時發生了什麼。等待期間若工作區有了變更，driver 不會接續。

## git 與 push

- 每份 spec 在名稱等於其資料夾名稱的分支上進行；分支不存在時從目前的 HEAD 建立，所以後一份疊在前一份之上。
  分支已存在且分岔時停止，不合併、不重設。
- commit 由子 session 進行；本 skill 與主 session 都不 commit、不 push。全部完成後請你自己 push，並確認兩個平台的 CI
  與 tasks.md 的 Notes 中需要你親自做的項目。
- 不是 git repository 時仍可執行，但無法依版本紀錄判斷變更，子 session 也不會 commit。

## 模型的選擇

每次開子 session 前，主 session 依該步驟與該 spec 的規模選模型，並寫一句理由：plan 預設 `opus`、tasks 預設 `sonnet`、
implement 依工作性質（機械性的修改用 `sonnet`，需要新設計或先前失敗時用 `opus`）、對照檢查預設 `opus`；
不預設使用最強的模型，同一次流程也不會每個子 session 都用最強的模型。接續時沿用原本的模型。

## 紀錄

- 位置：專案的 `.specify/sdd-drive/`（`state.json`、`batches.json`、`lock`，以及一份固定內容的 `.gitignore`），不入庫。
  `state.json` 是每次嘗試的結果、測試紀錄、失敗次數、可接續的 session 與既有的基準清單；`batches.json` 是平行執行的每一批；子 session 的完整輸出不保存，機密值會被取代。
- 同一資料夾的 `plan-inputs.json` 記錄每份 spec 的 plan 已套用、以及你決定維持原樣的項目，只存雜湊、不含內容。
  它是本機紀錄、不 commit。`clear` 在它可讀取時保留，無法讀取時移除（之後可能再停一次）。
- `plan-handover.json` 是最近一次執行交給 plan 的項目，供回報使用；同樣是本機紀錄，`clear` 會移除。
- 要重設紀錄時請說「清除紀錄」，由腳本的 `clear` 處理；**不要手動刪除這個資料夾**：手動刪除會讓下一次執行重新認定既有的基準，
  可能把本 skill 做過的 spec 誤當成不需要檢查。`clear` 之後沒有任何 spec 是既有的基準，已完成的 spec 會各再測試與對照檢查一次。
- 本 skill 不讀取、不修改 `.specify/sdd-drive-state.json`（另一個工具的檔案）與 `.specify/.gitignore`。
