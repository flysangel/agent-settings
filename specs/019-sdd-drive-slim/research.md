# Research: sdd-drive 瘦身為判定與驗收

實測日期 2027-01-01，Linux，Claude Code 2.1.358、agy 1.6.7，都在暫存目錄進行。Windows 沒有實測（見 R1 的限制）。

## Plan input 逐項對照

| 標籤 | 項目 | 處理 |
|---|---|---|
| not-a-constraint | 兩家的 subagent 能否再開 subagent 尚未驗證，要在 plan 階段實測 | **採用**。已實測，兩家都可以，而且能同時執行，見 R1 |

已與 constitution 及 spec 比對，沒有衝突：原則 VIII 允許步驟由 subagent 執行；FR-019 已規定不能分派時改為依序執行，
所以無論實測結果為何都有對應的行為。

## R1. 兩家的 subagent 能否再開 subagent（實測）

**作法**：主 agent 只開一個 subagent，由它在同一則訊息再開三個；每個各自寫下開始時間、等待 6 秒、寫下結束時間。

| | 第二層能開 subagent | 三個任務的開始時間差 | 每個任務的長度 | 結論 |
|---|---|---|---|---|
| Claude（`claude -p`，sonnet） | 是 | 1.5 秒內 | 6 秒 | 執行時間重疊，真的同時執行 |
| agy（`agy -p`，預設模型） | 是（`invoke_subagent`） | 0.6 秒內 | 6 秒 | 執行時間重疊，真的同時執行 |

另外實測「主 agent 只轉達檔案位置，由 subagent 讀取工作說明並使用專案內的 skill」：

| | 讀取被 git 忽略的 `.specify/sdd-drive/brief.md` | 使用專案的 skill |
|---|---|---|
| Claude | 可以 | 以 skill 工具使用 `.claude/skills/` |
| agy | 可以 | 讀取 `.agents/skills/<name>/SKILL.md` 後照做 |

**額外發現**：工作說明沒有提到分支時，Claude 的 subagent 依使用者全域的 `CLAUDE.md` 自行建立並切換到新分支。
因此工作說明必須寫明目前分支與不得切換，驗收也必須檢查分支（R5）。

**Decision**: implement 的執行者直接以自己的 subagent 平行執行 `[P]` 任務；工作說明同時寫明「沒有開 subagent 的工具，或開啟失敗時，改為依序執行」。

**限制**：只測了同時 3 個、無頭模式、略過權限確認。沒有測 5 個、互動模式的權限確認，以及 Windows。
這些情況下若不能分派，依序執行的規定仍讓結果相同（FR-019）。

## R2. 介面：登記、交付、回報

**Decision**: 移除 `run`、`watch`、`cancel`、`finalize`、`brief`、`batch-start`、`batch-end` 與內部的 `_drive`，
改為 `start`、`finish`、`abandon`；保留 `status`、`test`、`keep-plan`、`clear`。完整介面見 [contracts/cli.md](./contracts/cli.md)。

- `start` 登記步驟並寫出工作說明；`finish` 驗收並記錄；`abandon` 放棄。三者都是很快結束的指令，不啟動模型、不留下行程（FR-001、FR-002）。
- 由**協調者**（主 session 或 bot）呼叫這些指令，執行者只做工作說明內的事，不呼叫 `sdd_drive.py`。
- `start` 回傳步驟編號 `id`，`finish` 與 `abandon` 必須帶同一個 `--id`。已被放棄的舊執行者遲來的回報因此不會結束別的步驟。
- 執行者的回報以參數傳入 `finish`，不用 stdin 的 JSON。

**Rationale**: 三種執行者都能照同一份文字工作並回覆文字，這是唯一的共同能力；結構化輸出與 session ID 只有 `claude -p` 才有。
驗收只依檔案、git 與 `start` 時的快照，執行者是誰不影響判定（FR-003、SC-001）。
參數在 bash 與 PowerShell 都能以同樣方式書寫，heredoc 不行。

**Alternatives considered**:

- 保留 `run` 並讓它支援 agy：違反 FR-002。
- 執行者自己呼叫 `finish`：執行者等於自己登記結果，而且驗收會在它結束前執行，之後的改動檢查不到。
- 執行者把回報寫成檔案：多一個可能過期或缺漏的檔案，協調者反正會收到回覆文字。

## R3. 工作說明的交付

**Decision**: `start` 把工作說明寫到 `.specify/sdd-drive/brief.md`（不入庫），並在輸出的 `prompt` 附上一段短文字，
協調者原樣交給執行者：讀取該檔、確認步驟編號相符、照做。步驟結束或放棄時刪除該檔。

**Rationale**: 協調者不需要複製數 KB 的文字，不會改寫內容，也不耗用主 session 的上下文。R1 已實測兩家都能讀取。
步驟編號避免執行者讀到後來步驟的說明。

**Alternatives considered**: 在 JSON 內回傳全文：協調者必須逐字重打，容易走樣。讓執行者以指令取得：多一個執行者需要的指令，與 R2 的分工不符。

**內容的調整**（相對於舊版的 `brief`）：

- 不再提到子 session；說明這是維護者以 `/sdd-drive` 或交給 bot 啟動的工作，所以可以直接開始。
- 依 `--agent` 寫出該家的 skill 位置（`.claude/skills/` 或 `.agents/skills/`）：有 skill 工具就用它，沒有就讀取 SKILL.md 並完整照做。
- 寫明目前分支，並說明這條規定優先於任何 `CLAUDE.md` 或 `AGENTS.md` 的分支規定（R1 的發現）。
- 結尾回報改為固定的純文字欄位（見 [data-model.md](./data-model.md)）。
- 受保護的範圍列出兩家的 Spec Kit 檔案。

## R4. 快照要存成檔案

**Decision**: `start` 把驗收需要的開始狀態寫到 `.specify/sdd-drive/open-step.json`，`finish` 與 `abandon` 讀取後刪除。
先寫快照，再寫 `state.json`；`state.json` 是否有未結束的步驟才是依據，多出來的快照會被忽略並在下次 `start` 覆蓋。

- 對照檢查需要原本的 `tasks.md`：只存長度與雜湊。新內容的前段雜湊相符，就是在原內容之後附加，不需要保存內容。
- 路徑與 ref 名稱若符合機密樣式，以 `(not shown) <雜湊>` 保存（原則 V）。
- 有未結束的步驟但快照遺失、無法讀取或編號不符：`finish` 以 `snapshot-unreadable` 拒絕，只能 `abandon`。不能在沒有依據時判定通過（SC-002）。

**Rationale**: 舊版由常駐的 driver 在記憶體保存這些資料；現在 `start` 與 `finish` 是兩個行程。

**已知限制**：執行者與 `sdd-drive` 是同一個使用者，蓄意改寫快照或紀錄無法防止。工作說明禁止改動該資料夾，
格式檢查能發現損壞。本功能防的是謊報與誤改，不是惡意攻擊。

**Alternatives considered**: 全部改由 git 重新推算：無法得知開始時的遠端 ref，也不支援非 git 專案（008）。

## R5. 驗收規則

**Decision**: 沿用 008、009、014、015 的檢查，調整如下。規則表見 [contracts/cli.md](./contracts/cli.md)。

- 新增 `branch-changed`：結束時的分支與開始時不同就失敗。commit 落在別的分支時，其他檢查都會看錯對象。
- 受保護檔案加入 `.agents/skills/speckit-*`、`.specify/integrations/`、`.specify/workflows/`、`.specify/integration.json`
  與 `.specify/init-options.json`（FR-009「兩家的 Spec Kit 檔案」）。忽略 `__pycache__`：執行官方腳本就可能產生它。
- 一次列出全部不符合之處（`problems`），不再只列第一個。維護者一次就能看到全部。
- 執行者自己回報失敗，或步驟被放棄時，也檢查並列出受保護檔案、分支與 push 的問題；結果仍分別是 `failed` 與 `abandoned`。
- 對照檢查仍要求執行者說明 `converged` 或 `tasks-appended`，但以檔案為準（008 的規定不變）。

## R6. 未結束的步驟

**Decision**: `state.json` 中 `outcome: null` 的嘗試就是未結束的步驟，沒有時間限制，也不偵測執行者是否存活。

- `start`、`test`、`keep-plan`、`clear` 都以 `step-open` 拒絕，並附上 `open_step`（agent、模型、理由、開始時間、spec、步驟）。
- `abandon --id <n>` 記為 `abandoned`，不計失敗，不動任何檔案，只列出未提交的變更。
- 作業系統層級的鎖保留，但只在單一指令執行期間持有，用來避免兩個 `start` 同時通過。拿不到鎖時為 `locked`（通常是 `test` 正在執行）。
- `test` 由腳本自己執行並等到結束，沒有另一個執行者，所以不登記為未結束的步驟；它的紀錄是指令、結束碼、HEAD 與時間。

**skill 的行為**：再次輸入 `/sdd-drive` 時若有未結束的步驟，顯示由誰、何時開始，並以選項詢問維護者：確定執行者已停止而放棄並接續，或維持佔用。
skill 不自行判斷執行者是否已停止（FR-015 要求明確放棄）。US2 情境 2 的「接續」因此多一次確認，這是 FR-013 的直接結果。

**用量上限**：執行者因用量上限或 API 錯誤而沒有回報時，協調者不呼叫 `finish`，步驟維持未結束，回報後停止。

## R7. 下一步的判定：沒有通過驗收的步驟要重做

**Decision**: 維持 008 依檔案判定的規則，加上一條：某份 spec 最近一次嘗試是 `failed`、`verify-failed` 或 `abandoned` 時，下一步仍是同一個步驟。例外：

| 最近一次的步驟 | 改依檔案判定的情況 |
|---|---|
| plan | 已有產生好的 `tasks.md` |
| tasks | 已有任務勾選 |
| implement | 無 |
| check | 一律依檔案判定：沒有成功的檢查紀錄就不會被視為完成 |

spec 已依紀錄判定完成時不適用這條規則。

**Rationale**: 只看檔案時，plan 若改動了 constitution 而驗收失敗，`plan.md` 仍然存在，再次執行就會跳到 tasks，等於沒通過驗收也能往下（違反 FR-012）。
008 US4 情境 3 也規定從失敗的步驟重試。新執行者會先檢查現有檔案再接著做，所以多出的成本很小。
例外代表維護者已自行往後做。舊版只對有 `plan-input.md` 的 spec 特別處理中斷的 plan，現在由這一條涵蓋。

**放棄後留下的變更**：開始前有未提交的變更時不開始；唯一的例外是同一份 spec 最近一次嘗試被放棄、工作區的指紋與放棄時相同，而且下一步是 plan、tasks 或 implement。
這些是該步驟自己留下的半成品，US3 情境 2、3 要求可以重新開始且變更仍在。這也是 008 既有的規則。變更之後又有改動時停止。
`test` 不適用這個例外，因為它記錄的是某個 HEAD 的結果。

## R8. 沿用舊版的紀錄

**Decision**: `state.json` 升為 `schema: 2`。讀到 `schema: 1` 時在記憶體中轉換，第一次寫入時才存成新格式；`status` 維持只讀。

- 保留：每次嘗試的結果、`tests`、`baseline`、`baseline_reset`；`plan-inputs.json` 格式不變。已完成的 spec 因此不需要重做（spec Assumptions）。
- `usage-limit`、`api-error`、`interrupted`、`launch-failed` 與沒有結果的嘗試都轉為 `abandoned`：不計失敗，從同一步驟重新開始。session ID 等欄位捨棄，舊 session 不沿用。
- `agent` 一律填 `claude`（舊版只有 Claude）。
- 第一次寫入新格式後，刪除舊版自己建立的 `cancel`、`batches.json` 與 `plan-handover.json`。
- 舊 driver 仍在執行或等待時會持有同一個鎖，所以 `start` 會得到 `locked`，不會同時有兩個執行者（SC-003）；鎖釋放後才轉換。

轉換只讀需要的欄位，轉換後以新格式的規則完整檢查一次；不合格時為 `state-unreadable`，不改動檔案。

**Alternatives considered**: 維持 `schema: 1` 並讓多餘欄位為空：必須永遠保留已移除功能的欄位與檢查。要求先 `clear`：會失去基準與檢查紀錄，已完成的 spec 都要重做。

## R9. 平行執行

**Decision**: 平行規則只寫在工作說明中，由執行 implement 的 agent 遵守：

- 只有標 `[P]`、相依已完成、且不改同一檔案的任務可以同時執行，任何時刻最多 5 個；其他任務依序執行。
- subagent 只做一個任務、只改指派的檔案、不勾選、不執行會改變狀態的 git 指令；勾選與 commit 由執行者進行（009 FR-005）。
- 有任務失敗時，等執行中的任務結束、提交完成的部分、不再開始新任務，並以失敗回報（009 FR-010）。
- 不能分派時依序執行，不算失敗。
- subagent 的模型不得比執行者更強（009 FR-013）。

**Rationale**: FR-020 移除依用量決定數量與逐批紀錄，`batch-start`、`batch-end` 沒有其他用途。
固定的 5 不需要查詢用量，也就不需要另外啟動模型。改錯檔案、漏勾選或未提交仍由 `finish` 檢查。

**已知的取捨**：上限由執行者遵守，腳本無法得知當下有幾個 subagent。自動測試只能確認工作說明的內容，實際數量依 quickstart 手動驗證。

## R10. 前置條件分兩家檢查

**Decision**: `status` 以 `agents` 列出兩家各缺少哪些 `speckit-*` skill；至少一家完整就不是錯誤。`start --agent` 要求該家完整，
否則 `speckit-incomplete` 並請維護者執行 `/sdd-update`。不再檢查 `claude` 指令是否存在。

**Rationale**: 只導入 Claude 的專案（包括本 repo）仍能照常使用；也不會在做到一半才發現 agy 缺少 skill。腳本不啟動模型，不需要找 `claude`。

## R11. SKILL.md 的範圍

**Decision**: 本功能只在 Claude 部署 `/sdd-drive`；SKILL.md 規定 `--agent` 一律是執行這個 skill 的那一家，且只派自己的 subagent（FR-016）。
介面與工作說明從一開始就支援兩家。把 skill 部署到 agy 與提問工具的差異由 020 處理（spec Assumptions）。

主 session 依編號重複「`status` → `start` → 派 subagent → `finish`」或「`status` → `test`」，直到沒有下一步或需要停止（FR-017）。
協調者只協調，不親自做步驟；沒有 subagent 可用時回報並停止（008 FR-002、FR-014）。

## R12. 實作期間的風險

本 repo 正由**已部署的舊版** sdd-drive 執行。`~/.claude/skills/sdd-drive` 是複製品而不是連結，修改 repo 內的腳本不影響執行中的流程。
因此實作期間 MUST NOT 重新部署；019 完成並合併後再由維護者部署，新版會依 R8 讀取本 repo 的舊紀錄。

## R13. 實作時補充的決定

- **R7 的重做規則多一個前提**：要重做的步驟所依據的檔案必須還在。tasks 需要 `plan.md`，implement 需要 `plan.md` 與 `tasks.md`；缺少時依檔案判定。
  理由：implement 失敗後，維護者依 014 的說明刪除 `plan.md` 與 `tasks.md` 來重做 plan 時，若仍要求重做 implement，流程就無法繼續。判定只會退回較早的步驟，不會略過沒通過的步驟。
- **`abandon` 不需要 `plan-inputs.json` 可讀取**：`clear` 在有未結束的步驟時會拒絕，若 `abandon` 也拒絕，就沒有出路。
- **`start` 的機密檢查也涵蓋 `--model`**：兩者都會寫入紀錄。
- **push 的檢查也看開始時的分支**：執行者可能在 commit 並 push 之後換到別的分支。
- **工作說明一律列出 `plan-input.md` 受保護**，不再只在該檔存在時列出：新增這個檔案同樣會使驗收失敗，執行者必須事先知道。
- **以 `git --no-optional-locks status` 查詢狀態**：一般的 `git status` 會順便更新 `.git/index`，與 `status` 只讀的規定不符。
- **取得鎖時最多等 0.5 秒**：`status` 以短暫試鎖得知是否有人持有，不應讓同時執行的寫入指令誤判為 `locked`。
- **腳本約 2400 行**，多於 plan 估計的 2000 行：增加的是舊紀錄轉換、快照檢查與兩家共用的工作說明。
