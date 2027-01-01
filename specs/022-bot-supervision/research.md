# Research: bot 監督 SDD 並完成 PR 與合併

**Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

依據：constitution 1.4.0、現有的 `SOUL.md`、`sdd-watch`、`sdd_drive.py` 與測試，以及 Linux 上 Orca 1.4.327、gh 2.45、git 2.43 的說明與實測。
本 spec 沒有 `plan-input.md`。

## 查證結果

| 問題 | 結果 | 依據 |
|---|---|---|
| clone 的 `pushurl` 設成無效位址時 | `git push origin` 失敗；直接指定 URL 仍可 push | 暫存 repo 實測 |
| 以 URL push 後的 `refs/remotes` | 不更新，要再 `fetch` | 同上 |
| 從維護者的目錄 `git fetch <路徑> HEAD` | 該目錄（含 `.git`）的檔案大小與修改時間都不變 | 同上 |
| 刪除遠端分支時確認它沒有變動 | `--force-with-lease=<ref>:<sha>` 可用於刪除 | 同上 |
| 合併時確認 PR 的內容沒有變動 | `gh pr merge --match-head-commit <sha>` | gh 說明 |
| 專案預設的合併方式 | `gh repo view --json viewerDefaultMergeMethod` | 在本 repo 執行 |
| 定期檢查 | `orca automations create --bot … --trigger "*/3 * * * *" --precheck … --runs-in chat`；precheck 預設 60 秒逾時，可調整 | Orca 說明 |
| 派工與執行狀態 | `orca agent launch --agent --model --worktree path:… --prompt`；`orca agent list` 的狀態是 `working`、`blocked`、`waiting`、`done` | Orca 說明 |
| `sdd-drive` 判定完成的依據 | 對照檢查通過且 `tasks.md` 沒有再變。之後只改程式時仍是 `done`，但測試紀錄的 `head` 不同 | `sdd_drive.py` 的 `done`、`phase_by_files` |

沒有查證：precheck 的環境是否找得到 `orca` 指令、Windows 上的 Orca 行為。設計在查不到時仍能運作（R8），並列入 [quickstart.md](./quickstart.md) 的人工驗收。

## R1. 可檢查的規則寫成腳本

- **Decision**: 在 `sdd-watch` 新增 `supervise.py`。期限、次數、紅線、合併門檻、push、PR、合併、紀錄與回報的素材由它處理；
  bot 負責派工、需要理解內容的判斷與對話。`check.py` 仍是 precheck，讀取同一份紀錄。
- **Rationale**: SC-002、SC-003 與 SC-006 要求次數為 0，只靠文字規則無法保證，也無法在 CI 測試（FR-018）。
  合併只能經由重新檢查門檻的指令，3 分鐘由時鐘判斷，結案回報由紀錄產生。
- **Alternatives considered**: 只改 `SOUL.md` 與 `SKILL.md`：無法自動驗證。整個流程由常駐程式執行：介入與漏項需要判斷，也違反監督分層（原則 VIII）。
  把 PR 與合併放進 `sdd-drive`：原則 VIII 規定它只負責判定與驗收。

## R2. 專用工作目錄是獨立的 clone

- **Decision**: 在專案主要工作目錄旁建立 `<資料夾名稱>-bot`，從 `origin` 的 URL clone，長期保留。clone 的 git 設定記錄來源；
  同名資料夾已存在而沒有這個標記時停止。主要工作目錄以 `git worktree list` 的第一項決定，同一專案的各個 worktree 得到同一個 clone。
- **Rationale**: 維護者的目錄與 `.git` 都不變（FR-004、SC-005）。clone 可以切換到 `main`，不受維護者正在使用哪個分支影響。
  `.specify/sdd-drive/` 也各自獨立，不會與維護者執行的 `/sdd-drive` 互相佔用。
- **Alternatives considered**: git worktree：共用分支與 `refs/remotes`，維護者已切換到 `main` 或 spec 分支時無法再切換，bot 清理分支也會改到維護者的 repo。
  放在 bot 的資料夾內：Claude 會讀取上層資料夾的 `CLAUDE.md`，執行者會得到 bot 的身分與規則。
- **影響**: 新的 clone 沒有 `sdd-drive` 的紀錄，已完成的 spec 視為既有基準，開始前會先測試一次。未入庫的本機檔案不會出現在 clone。

## R3. 文件先併入 `main`

- **Decision**: 交付時記下維護者目前的 commit。從最新的 `main` 建立 `docs/sdd-<短 sha>`，只帶入該 commit 中自分岔點後改過的下列檔案：
  constitution、`specs/` 內未完成 spec 的 `spec.md`、`checklists/` 與 `plan-input.md`，以及 Spec Kit 的檔案。沒有差異就不開 PR。
  `main` 同時改過同一檔案而內容不同、文件有刪除，或這些檔案在維護者目錄有未提交的變更時，停下來等維護者。
- **Rationale**: FR-003 與 US1 情境 1。只讀取已 commit 的內容，不替維護者提交。文件 PR 的內容必須與該 commit 逐位元組相同，所以改動 spec 是預期的，不是意外改動。
- **Alternatives considered**: 直接合併維護者的分支：可能帶入未完成的程式。由維護者自己先合併：不符合 US1。

## R4. bot 直接使用 `sdd_drive.py`

- **Decision**: bot 在 clone 內執行 `status`、`start`、`finish`、`test`、`abandon`，不再啟動 `/sdd-drive` 的 session。每個步驟以 `orca agent launch` 開一個 Claude，
  `prompt` 原樣使用 `start` 的輸出，結束後由 bot 以執行者的 `SDD-REPORT` 執行 `finish`。
- **Rationale**: 原則 VIII：bot 派工，`sdd-drive` 判定；019 的介面就是為此設計（FR-001）。bot 知道每個步驟的執行者，才能確認它已停止再放棄步驟（Edge Case）。
  全部使用 Claude 依 spec 的 Assumptions；模型沿用 `sdd-drive` 的預設分工。
- **Alternatives considered**: 維持 `/sdd-drive` session：該 skill 規定放棄步驟與停止後重啟都要維護者，與 SC-001 衝突。
  `orca orchestration worker-start`：會在工作說明前後加上自己的回報規則，`prompt` 不再是原文。

## R5. 只有 bot 能 push

- **Decision**: clone 的 `remote.origin.pushurl` 設為無效位址，`supervise.py` 以 URL push 指定的分支，之後 `fetch`。push 前以 `ls-remote` 比對遠端分支與上次交付的 commit，不同就停止。
  全域 `CLAUDE.md` 改寫同一條 push 規則：加上 bot 監督的例外，並寫明執行步驟的 agent 不得 push。
- **Rationale**: FR-007、FR-008。工作說明與 `finish` 的 `pushed` 檢查仍在；執行者以 URL push 時不會更新 `refs/remotes`，所以另外比對遠端。
  仍是一條規則，文件結構（Git 段三條、各一個預期）不變。
- **限制**: 執行者使用相同的帳號，這不是權限隔離；繞過時會在交付前被發現並列為紅線。

## R6. 合併門檻

- **Decision**: 見 [contracts/merge-gate.md](./contracts/merge-gate.md)。能從 `sdd-drive` 紀錄、git 與 GitHub 得知的由腳本判斷；除錯殘留、驗收事項、風險與 CI 平台由 bot 逐項判斷並附理由，結果綁定 commit，內容一變就失效。
  查不到或尚未判斷都視為沒有通過。測試與 CI 不能由維護者的確認代替。
- **Rationale**: FR-009、FR-010、SC-002。測試紀錄的 `head` 必須等於 PR 的 commit，避免完成之後的改動沒有經過測試。
  沒有任何 CI 檢查時不能算通過。
- **Alternatives considered**: 使用 GitHub 的 auto-merge：需要 repo 設定，也不知道規格方面的條件。

## R7. 高風險改動在 025 之前的處理

- **Decision**: bot 判斷風險為 `high` 時（契約、機密、跨平台、資料遷移、缺乏測試保護或無法判斷），保留 PR 等維護者確認，並記錄「尚無另一家驗證」。對照檢查本來就在全新的 session 進行。
- **Rationale**: constitution 原則 VIII 要求高風險實作由另一家驗證，不能使用時由同一家全新 session 驗證、記錄原因並等維護者確認。本 spec 只用 Claude，屬於後者。
  這比 FR-009 更嚴格而不牴觸；`specs/025-cross-vendor-verification` 之後以跨家驗證取代這項等待。
- **Alternatives considered**: 只等待缺乏測試保護的改動：025 完成前會違反 constitution。

## R8. 定期檢查與喚醒

- **Decision**: 每 3 分鐘執行一次 precheck，只在 [contracts/cli.md](./contracts/cli.md) 列出的情況喚醒。執行者結束由 `orca agent list` 得知；指令不可用時視為不知道，改由 30 分鐘沒有進展時喚醒。
  「沒有進展」以 HEAD、未提交檔案與任務數在 30 分鐘內都沒有變化判斷；測試執行期間沒有這些變化，仍以開始時間判斷。
  automation 在交付的對話中執行。沒有交付紀錄的專案維持 021 的行為。
- **Rationale**: FR-014 與 Edge Case。implement 常超過 30 分鐘，以開始時間判斷會把有進展的步驟當成卡住。維護者的回覆與 bot 的檢查在同一個對話，bot 採用推薦答案前看得到回覆。
- **Alternatives considered**: 每 3 分鐘都喚醒模型：沒有變化時也耗用量。

## R9. 提問、期限與紅線

- **Decision**: 提問前以 `ask` 登記背景、選項、推薦答案與種類。六類紅線在腳本中固定，`adopt` 一律拒絕；其他問題滿 180 秒才接受，所以實際在 3 到 6 分鐘之間採用。
  `ask` 與發問是該回合最後的動作；`adopt` 前先看對話中有沒有回覆。bot 以文字列出選項，不使用互動式提問工具。
- **Rationale**: FR-012、FR-013、SC-003。互動式提問工具會佔住對話直到有人回答，3 分鐘規則就無法執行；這屬於全域規則「工具不能用時才用文字」。
- **Alternatives considered**: 每題建立一次性的 automation：多一個需要清理的對象，每 3 分鐘的檢查已足夠。

## R10. 自動修補

- **Decision**: 以 spec 與階段（`plan`、`tasks`、`implement`、`test`、`check`、`ci`、`merge`）為一個卡點，`intervene` 最多接受 2 次，第三次拒絕並要求提問；維護者回覆後才重新計算。
  需要改程式時，以 `--repair-task` 在 `tasks.md` 結尾附加未完成的任務並 commit，由 `sdd-drive` 重新判定為 implement、test、check。對照檢查的漏項已由該步驟附加，以 `intervene --stage check` 登記（不加 `--repair-task`）後進行下一步，同樣最多 2 次。
- **Rationale**: FR-011、US3 情境 3。修補仍經過測試與對照檢查，完成與否不由 bot 認定（FR-001）。
  「連續失敗 2 次」依 US3 情境 3 解讀為修補 2 次後仍失敗。步驟成功不重新計數，避免測試與 CI 之間反覆循環。
- **Alternatives considered**: bot 直接修改程式並 commit：`sdd-drive` 仍顯示 `done`，改動沒有經過對照檢查。

## R11. 紀錄與回報

- **Decision**: 每個專案一份只附加的 JSON Lines，放在 bot 的 `skills/sdd-watch/records/`；目前狀態由事件推得。格式見 [data-model.md](./data-model.md)。
  每小時與結案回報、PR 說明由紀錄產生。對外文字符合機密、信箱或本機路徑的樣式時拒絕，不代為遮蔽。
- **Rationale**: FR-005、FR-015 到 FR-017、SC-006。只附加的格式中斷時最多損失最後一行。遮蔽後的文字可能失去意義，由 bot 改寫較清楚。
  機密樣式使用已部署的 `sdd-grill`，不另存一份。
- **Alternatives considered**: 記在 Orca 的 item：沒有結構，無法檢查是否遺漏。

## R12. 合併與清理

- **Decision**: 依專案預設方式合併並指定 commit。確認 PR 為 `MERGED` 後，刪除遠端與本地的 spec 分支，`main` 只以 fast-forward 更新。中途中斷時重新執行會從實際狀態接續。
  預設分支不是 `main` 時拒絕接管。
- **Rationale**: FR-002、FR-006、SC-004。squash 合併後 git 看不出分支已合併，所以以 PR 的狀態與 commit 判斷。spec 以 `main` 為準，不增加設定。
- **Alternatives considered**: `gh pr merge --delete-branch`：會同時切換本地分支，中斷時難以判斷做到哪裡。

## R13. 測試

- **Decision**: 以暫存的 bare repo 作為 `origin`，實際執行 git；`gh`、`orca` 與時鐘以測試替身取代；`sdd_drive.py` 的紀錄使用真正的程式產生。既有的部署與內容測試配合更新。
- **Rationale**: FR-018。push、分支與目錄隔離是主要風險，必須以真正的 git 驗證；GitHub 與 Orca 無法在 CI 使用。實際監督一個專案列為人工驗收。

## R14. 實作時的決定

- **`source-dirty` 在 `handover` 檢查**：其他指令只用專案路徑找紀錄，不讀取維護者目錄。維護者提交後重新執行 `handover`，帶入的才是新的 commit。
- **未完成的 spec**：維護者的 commit 與 `origin/main` 內的 spec，扣除任一邊的 `tasks.md` 已全部勾選的。已在維護者的分支做完而未合併的 spec 不重做；
  它出現在 `main` 時以 `not-handed-over-spec` 詢問。
- **帶入的 Spec Kit 檔案**：`.specify/` 內已入庫的檔案與兩家的 `speckit-*` skill。執行紀錄的資料夾本來就不入庫。
- **文件分支以 git 的底層指令產生**：在暫存的 index 建立 commit，再切換分支。中斷時不會留下未提交的檔案，內容與交付的 commit 逐位元組相同。
- **重新交付後的文件**：在一份 spec 進行中重新交付時，文件等該 spec 合併後才併入，所以派工不代表文件已處理完。不再併入的只有：文件 PR 已在這次交付後合併、
  spec 在這次交付後派過工或已合併，以及 `main` 自分岔點後曾有相同內容的檔案。最後一項讓 `main` 之後的修改不會被當成衝突。
- **對照檢查的漏項也登記介入**：`sdd-drive` 附加任務後會自行繼續，不登記就不會出現在 PR 說明與回報，也沒有次數上限。多做、與規格牴觸或需求有疑義的先提問，
  因為 `SOUL.md` 只允許直接處理單純的漏做。
- **修補中的 PR**：`status` 的 `pr` 只用於沒有待做步驟的 PR。否則 `intervene --repair-task` 之後會停在 `pr`，無法進行 R10 的修補。
- **沒有 CI 檢查的 PR**：`ci` 在交付後 10 分鐘內是 `pending`，之後是 `fail`；全部略過也不算通過。
- **`judge` 與 `confirm` 綁定本地分支的 commit**：`pull-request` 條件要求本地、遠端與 PR 相同，所以等於 PR 的 commit。
- **機密在 push 之前檢查**：push 到公開的 repo 之後才由門檻發現就太晚。
- **機密逐一檢查每個 commit**：後一個 commit 刪除的行仍留在被 push 的歷史中。範圍是 `origin/main` 沒有的 commit；合併 commit 只計算每個上層都沒有的行，
  否則併入 `main` 時會把已公開的內容當成新增。行號以加入該行的 commit 為準，所以目前的檔案可能已沒有該行。
- **回報包含停止之前的事件**：停止再交付時，之前的交付、介入與採用若屬於目前交付範圍的 spec，或屬於停止時仍未合併的 PR，仍列入回報（SC-006）。
  以停止當時是否未合併來判斷，所以該 PR 在這次監督中合併後仍會出現。沒有指明 spec 的採用只計算最近一次 spec 合併之後的，與門檻的 `decisions` 相同。
- **未指明 spec 的決定以 spec 的合併為分界**：文件 PR 合併時 spec 還沒有實作，以它為分界會使之前的決定不屬於任何 spec，門檻就不會請維護者確認。
  門檻、PR 說明與回報使用同一個範圍。
- **`decisions` 的確認只涵蓋它之前的決定**：採用與介入不一定產生 commit，只比對 commit 會使維護者沒有看過的決定也算已確認。以事件的 `id` 判斷先後，
  不改變紀錄的格式。失效的確認不列入 PR 說明；其他條件的結果只由 commit 決定，維持原規則。
- **`mergeable` 由 `UNKNOWN` 算出時喚醒**：CI 先結束而 GitHub 尚未算出時，門檻是 `pending`，之後沒有其他變化會喚醒 bot。只用於有交付紀錄的 PR，
  沒有交付紀錄的專案維持 021 的行為。
- **更新既有的 PR 使用 `gh api`**：部分版本的 `gh pr edit` 會因 GitHub 停用舊版 projects 而失敗。
- **執行者不在 `orca agent list` 中**：視為 `worker-ended`，由 bot 確認後才放棄步驟；關閉對話後清單不再列出它。
- **紀錄時就拒絕信箱與本機路徑**：紀錄只能附加，寫入後才在回報時拒絕會使回報永遠無法產生。
- **選項編號**：`--recommended` 與事件的 `recommended`、`option` 都是從 1 開始的編號。
- **交付範圍以外的 spec**：以 `spec-change` 提問，因為範圍只有維護者能決定，不能在 3 分鐘後自行採用。維護者同意後重新交付；commit 相同時把新的 spec 併入範圍。
