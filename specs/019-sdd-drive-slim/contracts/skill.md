# Contract: sdd-drive 的 SKILL.md 與 README

取代 [008](../../008-sdd-drive/contracts/skill.md) 與 [009](../../009-sdd-drive-parallel-tasks/contracts/skill.md) 的流程規定。指令見 [cli.md](./cli.md)。

## SKILL.md

英文；frontmatter 維持 `disable-model-invocation: true`，`description` 說明由 subagent 執行步驟、由腳本驗收與測試。

### 規則

1. 只協調：執行腳本、派 subagent、回報。不親自執行任何 `speckit-*` skill，不寫 plan、tasks、程式碼或測試；沒有 subagent 可用時回報並停止。
2. 每次動作前執行 `status`，只依它決定下一步。
3. `--agent` 一律是執行本 skill 的那一家；全程只派自己的 subagent，不啟動另一家，也不以指令啟動任何模型。
4. 每次只有一個步驟、一個執行者。把 `prompt` 原樣交給 subagent，不改寫、不補充。
5. 每次 `start` 前依 `next.hints` 與步驟選模型，並寫一句英文理由（FR-006）。預設：plan、check 用 `opus`；tasks 用 `sonnet`；implement 機械性用 `sonnet`，
   新設計或曾經失敗用 `opus`。不一律使用最強的模型。
6. 執行期間不提問、不等核可；只在停止時與維護者互動，且以選項提問（`AskUserQuestion`）。
7. 不 commit、push、stash、reset 或捨棄變更；不寫入 `.specify/sdd-drive/` 與 `.specify/feature.json`。
8. 把執行者的 `SDD-REPORT` 各行原樣轉成 `finish` 的參數（換行改成空白，超長時截短）。不採信它的說法：結果只看 `finish` 的輸出。
9. `abandon` 只在維護者看過 `open_step` 並明確表示後才執行；不自行判斷執行者已停止。
10. `--ignore-checklists`、`keep-plan`、`clear` 維持 014、015 的條件；仍要繼續只對這一次 `/sdd-drive` 的這份 spec 有效。
11. 沒有列出的 `reason` 或無法解析的輸出：再執行一次 `status`，說明進度後停止。
12. 理由與回報不含機密值；以維護者設定的語言回報。

### 流程

```text
status
├─ next.action = start ─▶ start ─▶ 派一個 subagent（model 相同）並等它結束 ─▶ finish ─┐
├─ next.action = test  ─▶ test（背景執行並等待）──────────────────────────────────────┤
├─ step-open ─▶ 詢問維護者                                        succeeded／passed ─▶ 回到 status
├─ plan-input、checklists、dirty、locked、前置條件 ─▶ 說明後停止       其他結果 ─▶ 停止並回報
└─ none ─▶ 結案回報
```

開始時先說明會處理哪些 spec、從哪一步開始、哪些已完成或是既有基準、各自的失敗次數。

| 情況 | 行為 |
|---|---|
| `step-open`（輸入 `/sdd-drive` 時已存在） | 顯示 agent、模型、spec、步驟、開始時間與理由；以選項詢問：執行者確定已停止，放棄並接續（不計失敗、變更保留）；或維持佔用並停止 |
| `start` 得到 `step-open` 或 `locked` | 另一個流程正在進行，回報後停止 |
| 放棄之後 | 列出 `dirty` 與 `problems`；有 `problems` 時停止，請維護者檢查；否則回到 `status` |
| subagent 沒有 `SDD-REPORT` | 它已正常結束時，請同一個 subagent 補上一次；仍沒有，就視為未結束：不呼叫 `finish`，回報後停止 |
| subagent 因用量上限、API 錯誤或被中止而結束 | 視為未結束，同上；說明這不是失敗，也不會自動接續，處理後再輸入 `/sdd-drive` 並選擇放棄即可接續 |
| `failed`、`verify-failed`、`gaps-found`、測試不通過 | 停止整個流程，不開始後面的步驟或 spec；列出 `failure`、全部 `problems`、`findings` 或測試輸出末段，以及失敗次數 |
| `snapshot-unreadable` | 說明無法驗收，詢問是否放棄 |

結案回報沿用 008：每份 spec 的狀態、停止原因、這次每個步驟的 agent、模型、理由與結果、交給 plan 的項目、下一步；
全部完成時提醒維護者自己 push 並確認兩個平台的 CI。不再有逐批紀錄、實際模型與自動接續的內容。

## README.md（繁體中文）

說明：定位（判定、登記、驗收、測試）、三種執行者使用同一套介面、`/sdd-drive` 的用法、什麼算完成、會在什麼情況停止、
未結束的步驟與放棄、如何接續、平行執行（最多 5 個、不能分派時依序）、權限確認依主 session 的設定、紀錄與舊版紀錄的沿用、移除了哪些功能。
014、015 的章節保留。

repo 根目錄的 `README.md` 更新對應的一節與比較表；不再提到子 session、`claude -p`、自動接續與依用量調整。
