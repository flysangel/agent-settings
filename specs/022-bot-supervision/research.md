# Research: bot 監督 SDD 並完成 PR 與合併

**Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

依據：constitution 1.4.0、現有的 `SOUL.md`、`sdd-watch`、`sdd_drive.py` 與測試，以及 Linux 上 Orca 1.4.327、gh 2.45、git 2.43 的說明與實測。
本 spec 沒有 `plan-input.md`。R15 是 2027-01-02 的設計檢討結果，R3、R10 與 R14 已配合更新；R16 是另一家審查之後的補充。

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
  重新交付時如何判斷哪些檔案還沒進入 `main`，見 R15。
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
- **Rationale**: FR-007、FR-008。工作說明與 `finish` 的 `pushed` 檢查仍在；執行者以 URL push 時不會更新 `refs/remotes`，所以另外比對遠端，並在自己 push 之前記錄要 push 的 commit（R16）。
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

- **Decision**: 以 spec 與階段（`plan`、`tasks`、`implement`、`test`、`check`、`ci`、`merge`）為一個卡點，`intervene` 最多接受 2 次，第三次拒絕並要求提問；維護者回覆這個卡點的提問後才重新計算（R15）。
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
- **Decision**: CI 的 `test` job 以 `pytest-xdist` 平行執行（`--with pytest-xdist`、`-n auto`）。測試內容與兩個平台的範圍不變，兩個平台使用同一指令；`cross-platform-produce` 與 `cross-platform` job 不變。本機指令仍是 `uv run --with pytest pytest`。
- **Rationale**: 本功能的測試在 Windows 上要啟動大量 git，逐項執行超過一小時（commit 45b3410）。`pytest-xdist` 與 pytest 相同，只在執行測試時由 `uv run --with` 提供，腳本的 `dependencies` 仍是 `[]`（原則 VII）。平行執行時測試分散在多個程序、順序不固定，所以測試不得依賴執行順序或共用可寫入的狀態。
- **Alternatives considered**: 維持逐項執行：Windows 的回饋超過一小時。只在 Windows 平行：兩個平台的執行方式不同，只在其中一邊出現的失敗難以比對。減少測試或在 Windows 略過：違反原則 II 與 FR-018。

## R14. 實作時的決定

- **`source-dirty` 在 `handover` 檢查**：其他指令只用專案路徑找紀錄，不讀取維護者目錄。維護者提交後重新執行 `handover`，帶入的才是新的 commit。
- **未完成的 spec**：維護者的 commit 與 `origin/main` 內的 spec，扣除任一邊的 `tasks.md` 已全部勾選的。已在維護者的分支做完而未合併的 spec 不重做；
  它出現在 `main` 時以 `not-handed-over-spec` 詢問。
- **帶入的 Spec Kit 檔案**：`.specify/` 內已入庫的檔案與兩家的 `speckit-*` skill。執行紀錄的資料夾本來就不入庫。
- **文件分支以 git 的底層指令產生**：在暫存的 index 建立 commit，再切換分支。中斷時不會留下未提交的檔案，內容與交付的 commit 逐位元組相同。
- **重新交付後的文件**：逐檔比較內容，不以 `handover` 之後發生過什麼事件判斷。派工、文件 PR 的合併與 spec 曾經合併都不代表文件已處理完（R15）。
- **對照檢查的漏項也登記介入**：`sdd-drive` 附加任務後會自行繼續，不登記就不會出現在 PR 說明與回報，也沒有次數上限。多做、與規格牴觸或需求有疑義的先提問，
  因為 `SOUL.md` 只允許直接處理單純的漏做。
- **修補中的 PR**：`status` 的 `pr` 只用於沒有待做步驟的 PR。否則 `intervene --repair-task` 之後會停在 `pr`，無法進行 R10 的修補。
- **沒有 CI 檢查的 PR**：`ci` 在交付後 10 分鐘內是 `pending`，之後是 `fail`；全部略過也不算通過。
- **`judge` 與 `confirm` 綁定本地分支的 commit**：`pull-request` 條件要求本地、遠端與 PR 相同，所以等於 PR 的 commit。
- **機密在 push 之前檢查**：push 到公開的 repo 之後才由門檻發現就太晚。
- **機密逐一檢查每個 commit**：後一個 commit 刪除的行仍留在被 push 的歷史中。範圍是 `origin/main` 沒有的 commit；合併 commit 只計算每個上層都沒有的行，
  否則併入 `main` 時會把已公開的內容當成新增。行號以加入該行的 commit 為準，所以目前的檔案可能已沒有該行。
- **回報的範圍**：最近一次結案回報之後的所有事件，不以 `stop` 分界（R15）。`stop` 本身不送回報，以它分界會漏掉沒有回報過的介入（SC-006）。
- **每個決定都指明 spec**：`decision` 提問必須帶交付範圍內的 `--spec`，門檻、PR 說明與回報直接以事件記錄的 spec 判斷（R15）。
- **`decisions` 的確認只涵蓋維護者看過的決定**：採用與介入不一定產生 commit，只比對 commit 不夠；提問之後才出現的決定，維護者也沒有看過。
  以提問時記下的決定清單判斷（R15）。失效的確認不列入 PR 說明。
- **`mergeable` 由 `UNKNOWN` 算出時喚醒**：CI 先結束而 GitHub 尚未算出時，門檻是 `pending`，之後沒有其他變化會喚醒 bot。只用於有交付紀錄的 PR，
  沒有交付紀錄的專案維持 021 的行為。
- **更新既有的 PR 使用 `gh api`**：部分版本的 `gh pr edit` 會因 GitHub 停用舊版 projects 而失敗。
- **執行者不在 `orca agent list` 中**：視為 `worker-ended`，由 bot 確認後才放棄步驟；關閉對話後清單不再列出它。
- **紀錄時就拒絕信箱與本機路徑**：紀錄只能附加，寫入後才在回報時拒絕會使回報永遠無法產生。
- **選項編號**：`--recommended` 與事件的 `recommended`、`option` 都是從 1 開始的編號。
- **交付範圍以外的 spec**：以 `spec-change` 提問，因為範圍只有維護者能決定，不能在 3 分鐘後自行採用。維護者同意後重新交付；commit 相同時把新的 spec 併入範圍。

## R15. 事實在寫入時記錄，不由事件順序反推

**起因**：T044 到 T053 的對照檢查中，T045、T047、T048、T050、T052 都是以「最近一次某種事件」反推範圍而出錯，T049 是相同範圍的規則沒有共用。
逐項修補只移動界線。重新檢查整個設計後，在暫存副本另外重現了下列 12 個缺口。維護者於 2027-01-02 決定做小型重整，不修改 spec 與 constitution。

| 缺口 | 目前的行為 | 需求 |
|---|---|---|
| 1 | 文件 PR 合併後，維護者再改同一檔案並重新交付，得到 `docs-conflict` | FR-003 |
| 2 | 維護者把文件改回舊版並重新交付，`docs` 輸出 `needed: false`，以錯的版本實作 | FR-003 |
| 3 | 維護者刪除已併入的文件並重新交付，被忽略；撤回的 spec 仍會實作 | FR-003 |
| 4 | 已合併的 spec 在 `main` 重新有未完成的任務時，文件的修改不會併入，回報寫「已合併」，`report --final` 也接受 | FR-003、FR-015 |
| 5 | 實作中的 spec 被維護者修改，仍以舊版通過門檻並合併，沒有提示 | FR-013 |
| 6 | 回答同一 spec 的無關提問會使卡點次數歸零；反過來，卡點的提問沒有帶 `--spec` 時，回覆後仍不能再修補 | FR-011 |
| 7 | 維護者被詢問之後 bot 才採用的需求決定，也被 `decisions` 的確認涵蓋 | FR-009、SC-002 |
| 8 | 對 `plan-input` 的回覆出現在 `checklists` 的 `status.answer`，反之亦然，可能被當成同意 | FR-013、SC-003 |
| 9 | spec 合併後 `stop` 再交付，結案回報沒有它的 PR 與介入 | FR-016、SC-006 |
| 10 | 每次重新交付都重新計算一小時，總回報可以一直延後 | FR-015 |
| 11 | clone 重建後 `sdd-drive` 的步驟編號重新從 1 開始，新步驟對應到舊的執行者，顯示 `worker-ended` | Edge Case「執行者消失」 |
| 12 | 有待回覆的紅線時，直接執行 `merge` 仍會合併；只有 `status` 會擋 | FR-013、SC-003 |

缺口 11 與 12 不是順序造成，而是識別碼不唯一與門檻沒有檢查，一併處理。

**原則**：能從 git、`sdd-drive` 或 GitHub 直接讀取的就直接讀取；之後無法讀取的，在寫入事件時記錄。事件順序只用於本來就是先後的問題：
監督是否進行中、目前的 `wait`、最後一次交付，以及哪些事件已在結案回報中。

### 文件是否已在 `main`（缺口 1 到 4、T052）

- **Decision**: 對每個文件做三方比較。「共同版本」是維護者與 `main` 最後一致的內容：預設取維護者的 commit 與 `origin/main` 的分岔點；
  已合併的文件 PR 帶入過該檔案，且合併 commit 不在分岔點的歷史中時，改取該 PR 帶入的內容。有多個這樣的 PR 時取最後合併的。

  | 維護者的版本 | `main` 的版本 | 結果 |
  |---|---|---|
  | 等於 `main`，或等於共同版本 | 任意 | 不需要併入 |
  | 不同於兩者 | `main` 在共同版本之後曾有相同內容 | 不需要併入；`main` 已收到並繼續修改 |
  | 不同於兩者 | 等於共同版本 | 併入 |
  | 不同於兩者，或已刪除 | 其他情況 | `docs-conflict` |

  刪除一律是 `docs-conflict`，與 R3 相同。檔案不存在也是一種版本。
  只比較交付範圍內「在 `origin/main` 還沒全部完成任務、也不在進行中」的 spec，以及不屬於任何 spec 的文件。進行中是指 clone 有該 spec 的分支，或它有未合併的 PR。
  `delivery` 因此記錄文件 PR 帶入的檔案，`merge` 記錄合併 commit。
- **Rationale**: 只記「有一個文件 PR 合併過」不知道它帶入了什麼。只刪除這個判斷也不夠：實測新增的文件可以併入，修改過的文件因為仍與舊的分岔點比較而變成 `docs-conflict`。
  記錄物件編號而不是 commit，因為舊的 commit 在 clone 中可能已被 git 清除。
- **Alternatives considered**: 只修 T052：缺口 1 到 4 仍在。要求維護者重新交付前先合併 `main`：增加維護者的步驟，與 SC-001 牴觸。
  直接以維護者的版本覆蓋 `main`：會捨棄其他人在 `main` 的修改。
- **撤回的 spec**：刪除要由維護者處理。重新交付時，既不在維護者的 commit、也不在 `origin/main` 的 spec 從範圍移除，commit 相同也寫入新的 `handover`；否則永遠不能結案。

### spec 是否已合併（缺口 4）

- **Decision**: 以 `sdd-drive` 的狀態是 `done`、clone 沒有該 spec 的分支、沒有它的未合併 PR 三項判斷，`status`、回報與結案共用。不看是否曾有 `merge` 事件。
- **Alternatives considered**: 在 `merge` 之後找有沒有新的 `handover`：仍是順序，`main` 直接新增任務時看不出來。
- **影響**: 重新開啟的 spec，以前的自行決定與卡點次數仍會計入，所以可能再請維護者確認一次。這是較安全的一側，不另外處理。

### 實作中的 spec 被修改（缺口 5，維護者的決定）

- **Decision**: 視為紅線 `spec-change`：保留 PR、不合併，詢問要依新版重做還是以舊版合併。
  - **判斷**：對進行中的 spec，逐一取它的文件的「最新版本」：上一節的比較中，維護者的版本不同於共同版本與 `main` 時取維護者的，否則取 `origin/main` 的。`main` 已收到並繼續修改的（上表第二列）也取 `origin/main` 的。
    最新版本不同於分支頂端，也不同於分支與 `origin/main` 的分岔點時，就是被修改。只改 `main` 而沒有重新交付也會發現。
  - **時機**：`status` 在沒有執行中的步驟時以 `spec-changed` 提出，不中斷正在執行的步驟；門檻另有 `spec-version`，在 `merge` 取得遠端之後再檢查一次。
  - **重做**：`redo` 把最新版本逐位元組提交到該 spec 的分支，並移除 `plan.md` 與 `tasks.md`，由 `sdd-drive` 從 plan 開始。既有的程式與 PR 保留。
    門檻的 `protected` 不計入與最新版本相同的檔案，因為那是維護者的修改，不是意外改動。
    重做之後維護者又改回原來的版本時，分支與最新版本不同，由 `protected` 擋下並詢問。
  - **以舊版合併**：`confirm --condition spec-version`。只涵蓋提問時的版本，維護者再次修改就要重新詢問。合併後新版不自動併入 `main`，
    `merge` 事件記下沒有實作的檔案，回報會列出；要實作時由維護者提出新的 spec 或重新開啟任務。
- **Rationale**: 規格屬於維護者，bot 不能選擇版本。把新版併入 `main` 而沒有實作，會讓 `main` 的 spec 與程式不符而看不出來。
- **Alternatives considered**: 合併後再把新版併入 `main`：任務都已勾選，`sdd-drive` 仍判定完成，新版永遠不會實作。一律重做：可能浪費已完成的工作。
  請維護者自己提交到 clone 的分支：多一個手動步驟，也要求維護者操作 bot 的目錄。

### 決定屬於哪份 spec（T045、T047、T049 的規則）

- **Decision**: `decision` 提問必須帶 `--spec`，且在交付範圍內。影響整個專案或文件 PR 的事項，記在進行中的 spec；沒有時記在下一份。範圍是空的時候改用紅線 `merge-confirmation`。
  刪除以最近一次 spec 合併為分界的規則。
- **Alternatives considered**: 在 `adopt` 時由腳本推定：bot 提問時就知道答案，推定仍可能錯。

### 卡點次數（缺口 6）

- **Decision**: 紅線 `usage-or-repeated-failure` 必須帶 `--spec`，因卡點達上限而提問時再帶 `--stage`。只有 `spec` 與 `stage` 都相同的這種提問得到回覆，該卡點才重新計算。用量的提問不帶 `--stage`，不影響次數。
- **Alternatives considered**: 該 spec 任何紅線的回覆都歸零：確認 checklist 與修補失敗無關。

### 維護者確認了什麼（缺口 7、8）

- **Decision**: `ask` 在提問中記下當時的事實：`merge-confirmation` 記錄該 spec 的自行決定，`spec-change` 記錄被修改的文件版本，並附在給維護者的文字後。
  `confirm` 必須以 `--question` 指出已回覆的提問，只涵蓋提問記下的內容。`status.answer` 只輸出與目前 `action` 相同種類的回覆。
- **Rationale**: 維護者只能同意看過的內容。以確認的先後判斷，會把詢問期間才採用的決定算進去。
- **Alternatives considered**: `confirm` 時由 bot 列出涵蓋的事件：仍依賴 bot 的說法。提問期間禁止採用其他提問的推薦答案：會違反 FR-012。

### 回報、步驟與合併（缺口 9 到 12、T053）

- **回報範圍**：最近一次 `kind: final` 的 `report` 之後的所有事件。已停止而從未結案的 spec 也會列出，寧可多列也不遺漏。
- **每小時**：從這次監督中最近一次回報起算；還沒有回報時從這次監督的第一個 `handover` 起算。停止之後再交付是新的監督。
- **執行者**：`dispatch` 記錄步驟的 `started_at`，與編號一起比對。
- **待回覆的提問**：門檻新增 `questions`，任何提問待回覆時是 `pending`，`merge` 因此拒絕。已在 GitHub 合併的 PR 仍可完成清理。
- **PR 說明**：`merge` 在門檻通過後、合併之前，重新產生說明，不同就更新；更新失敗時不合併。PR 已在 GitHub 合併時也更新，再完成清理。
  Alternatives considered：把說明是否最新列為門檻條件：bot 要多執行一次 `deliver`，而腳本自己就能更新。

### 實作時的補充

- **已合併的 spec 另外看 `origin/main`**：重新交付後、`sync` 之前，clone 的檔案還是舊的，`sdd-drive` 仍是 `done`；只看它會讓 `report --final` 在這段時間通過。
  既有基準的 spec（clone 重建，或維護者自行完成）在 `sdd-drive` 測試一次之前不是 `done`，所以也還不算已合併。
- **`check.py` 的喚醒紀錄也加上步驟的 `started_at`**：否則重建 clone 後，編號相同的新步驟結束時，會被當成已喚醒過。
- **PR 說明每個條件只列最近一次有效的確認**：重新詢問後，先前的確認可能同時有效，全部列出只會重複。
- **文件 PR 開啟後已沒有文件要併入**（維護者撤回，或自行併入 `main`）：`status` 是 `pr`，由 `content` 判斷，因為 `docs` 與 `deliver` 都沒有可做的事。
- **最新版本也比較分支開始時就有的文件**：在維護者的 commit 與 `main` 都已刪除的文件，不在兩者的清單中，只比較兩者會看不出來。
- **交付中的 spec 被撤回**：它離開交付範圍，但 PR 仍在，所以仍算進行中，以 `spec-changed` 詢問；`redo` 因為沒有 `spec.md` 而拒絕。

### 相容性

022 尚未合併，也沒有已部署的紀錄，所以直接改 `v: 1` 的欄位，不加轉換。開發期間產生的舊紀錄會以 `records-unreadable` 拒絕，由維護者移走後重新交付。

**沒有選擇的整體方案**：只修 T052 與 T053，改動較少，但其他界線仍會出錯。改用資料庫或另存一份狀態檔：要處理與紀錄不一致的情況，只附加的紀錄加上完整的欄位已足夠。

## R16. 另一家審查後的修正

**起因**：PR 開啟後由另一家模型審查，提出 8 項問題。逐項在暫存副本確認後（A7 的 Windows 部分只由程式推論），再以「交付狀態 × 重新交付的變更」逐格走 `status` 的動作，找出同類的缺口。

| 編號 | 問題 | 需求 |
|---|---|---|
| A1 | 文件 PR 的 `content` 只比對交付的 commit，不看 `origin/main`：與 `main` 衝突、spec 已在 `main` 完成、`main` 收到後又還原時仍會合併 | FR-003、FR-009 |
| A2 | 文件分支還沒有交付時重新交付新的 commit，`docs` 與 `sync` 都是 `busy` | FR-003 |
| A3 | CI 結束之前就能判斷 `platforms`，之後略過的平台仍通過 | FR-009、FR-018 |
| A4 | 執行者以 URL push 了同一個 commit 時，`deliver` 視為自己先前 push 的，沒有列為紅線 | FR-007、FR-013 |
| A5 | 進行中而未交付的 spec 離開交付範圍後，`status` 是 `sync`，`sync` 是 `busy` | FR-013 |
| A6 | 以舊版合併的確認，在同一份 spec 重新開啟後仍然有效 | FR-013、SC-003 |
| A7 | `check.py` 在 Windows 啟動子程序的方式與 `supervise.py` 不同；多個專案同時寫入 `state.json` 時會互相覆蓋 | FR-018 |
| A8 | `check.py` 把沒有檢查、全部略過與全部通過視為相同 | FR-014 |
| B1 | 文件與 `main` 衝突、維護者合併並重新交付後，文件分支仍從舊的 `main` 分出，PR 在 GitHub 仍有衝突 | FR-003 |
| B2 | 文件 PR 的內容全部撤回後，`content` 永遠不通過；維護者關閉 PR 後，`docs`、`sync` 與 `deliver` 仍都不能繼續 | FR-003 |
| B3 | 進行中的 spec 由維護者自行完成，或只做到一半就撤回時，沒有可繼續的動作；停止再交付也無法恢復 | FR-013 |
| B4 | 唯一的 spec 撤回後，`status` 停在 `blocked`，不能結案 | FR-015 |
| B5 | 判斷 `platforms` 之後才出現的檢查被略過，仍以先前的判斷通過 | FR-009、FR-018 |
| B6 | 對舊 commit 的提問得到同意後，可用來確認新的 commit | FR-009、SC-002 |
| B7 | checklist 或 `plan-input.md` 改變後，或 spec 重新開啟後，`status.answer` 仍是先前的回覆 | FR-013、SC-003 |

### 文件 PR（A1、A2、B1、B2）

- **Decision**:
  - `content` 使用與 `docs` 相同的 `documents`，不另寫規則。PR 對 `main` 的每一項差異必須是目前要併入的版本，或 `main` 已有相同內容；有 `docs-conflict` 時不通過並列出路徑。
  - `main` 在分岔後改過同一份文件而還沒有 PR 的內容時，`content` 也不通過：GitHub 會合併兩邊的改動，結果不是維護者的版本。規則與 `docs` 判斷是否需要新 commit 共用（`moved_on_main`）。
  - 還沒有交付的文件分支可以離開，`docs` 與 `sync` 不再因它而是 `busy`。分支保留，新的 commit 從最新的 `main` 建立自己的分支。
  - 文件分支需要新的 commit，而 `origin/main` 已前進時，新的 commit 以原分支與 `origin/main` 為上層，內容是 `origin/main` 加上要併入的文件。不改寫歷史，也不 force push。
  - 內容全部撤回時 PR 保留（FR-010），請維護者關閉它或重新交付。PR 已關閉，且目前要併入的文件與它交付的不同時，`docs` 記錄 `closed` 並繼續；文件相同表示維護者不接受，仍以 `pr-closed` 告知。
- **Alternatives considered**: bot 自行關閉文件 PR：與 FR-010 的保留 PR 不符。把撤回的文件分支改成沒有差異再合併：`main` 會多出沒有意義的合併，也依賴 GitHub 對空 PR 的行為。

### 進行中的 spec 不再需要（A5、B3、B4）

- **Decision**: 進行中以 clone 的分支與未合併的 PR 判斷，不限於交付範圍。它離開交付範圍，或已在 `origin/main` 完成時，與被修改相同，以 `spec-changed` 詢問，並有兩種選擇：
  - **繼續**：`confirm --condition spec-version`，這份 spec 視同在範圍內，直到合併。
  - **放下**：`drop`。commit 保留在 clone 的 `refs/agent-settings/put-aside/`，不捨棄；刪除自己 push 的遠端分支，回到 `main`。PR 由維護者先關閉，bot 不關閉。
  - 已在 `origin/main` 完成而分支沒有自己的 commit 時，沒有可放下的內容，不算進行中。
  - `sdd-drive` 要求對 `main` 上已完成的 spec 測試或對照檢查時照常執行，不以 `not-handed-over-spec` 詢問；是否完成仍只由它判定。
  - 交付範圍是空的、沒有進行中的工作而 `sdd-drive` 回報 `no-specs` 時，是 `final-report`。
- **Rationale**: 沒有 `drop` 時，唯一的出路是繼續；若 `main` 已刪除或完成該 spec，PR 會有衝突而無法合併。是否丟下已完成的工作只有維護者能決定。
- **Alternatives considered**: 自動切回 `main`：分支留下後，之後的文件與結案都被它擋住，也沒有詢問維護者。請維護者刪除 clone 的分支：要求他操作 bot 的目錄。
- **仍要維護者處理的情況**：維護者在自己的分支完成而未合併的 spec，以 `not-handed-over-spec` 詢問；重新交付不會加入已完成的 spec，要把它合併到 `main` 才能繼續。

### 判斷與確認只對應當時的內容（A3、A6、B5 到 B7）

- **Decision**:
  - `platforms` 在 `ci` 通過之前是 `pending`，`judge` 也拒絕。判斷時記錄 GitHub 對該 commit 的檢查與結果，兩者改變就必須重新判斷。
  - `merge-confirmation` 與 `protected-or-diverged` 的提問記錄分支頂端，`confirm` 要求它等於目前的 commit。
  - `checklist` 與 `plan-input` 的提問記錄 clone 中這些檔案的版本，`status.answer` 只輸出版本相同的回覆。
  - `spec-change`、`checklist` 與 `plan-input` 的提問，以及 `spec-version` 的確認，只在同一次實作有效：該 spec 合併或放下之後，先前的都不再使用，檔案內容相同時也一樣。
- **Rationale**: 沿用 R15 的做法，在提問或判斷時記下事實。一次實作何時結束本來就是先後問題，所以使用 `merge` 與 `closed` 事件。
- **Alternatives considered**: 只改 `SKILL.md` 的順序，讓 bot 等 CI 結束再判斷：腳本仍接受過早的判斷。由腳本要求固定的平台名稱：每個專案不同。

### 只有 bot 能 push（A4）

- **Decision**: `deliver` 在 push 之前寫入 `push` 事件。遠端分支只能是上次交付或上次準備 push 的 commit，即使它等於本地的 commit 也一樣。不同時是紅線 `protected-or-diverged`；
  維護者接受而且遠端等於本地時，以 `confirm --condition pushed` 繼續，否則由維護者處理遠端分支。
- **Rationale**: 事件在 push 之前寫入，所以中斷後重新執行仍認得自己的 push。內容雖然相同，執行者違反規定仍應讓維護者知道。
- **Alternatives considered**: push 後才記錄：中斷時會把自己的 push 當成執行者的。

### check.py（A7、A8）

- **Decision**: 使用 `supervise.run` 啟動子程序，逾時維持 45 秒。讀取、修改與寫入 `state.json` 的期間持有 `supervise.Lock`，檢查專案的期間不持有；取得不到時結束碼是 1，下次再檢查。
  在 Windows，另一個檢查正在讀取或取代 `state.json` 時會有短暫的 `PermissionError`，讀取與取代都重試，最多 2 秒。讀取仍失敗時不當成沒有紀錄，不寫入並以 1 結束；取代仍失敗時照舊拋出。其他系統不重試。
  有交付紀錄的 PR 另外區分沒有檢查、全部略過與通過；沒有交付紀錄的專案維持原有的比對值。
- **Rationale**: 啟動方式只實作一次，兩個平台才會相同。實際影響取決於 Windows 上的指令是否只有 `.cmd`；`uv` 與 `gh` 通常是執行檔，所以沒有實機驗證前不認定會失敗。

### 實作時的補充

- **文件分支的內容沒變也可能要新的 commit**：維護者合併 `main` 後仍採用自己的版本時，要併入的內容與分支相同，但 `main` 改過同一份文件，PR 仍有衝突。
  所以 `main` 在分岔後改過要併入的文件時，也以兩者為上層建立新的 commit。
- **保留 commit 與刪除本地分支是同一次 ref 更新**：有保留的 ref 而沒有分支，就表示只差事件沒有寫入；`drop` 重新執行或下一次 `handover` 會補上。
  分開執行時，中斷後無法分辨這個 ref 是這次還是更早留下的。
- **`push` 事件接受上次交付之後的每一筆**：連續中斷時，遠端可能停在較早記錄的 commit；只接受最後一筆會把自己的 push 當成別人的。
- **沒有自己 commit 的舊 spec 分支由 `sync` 移除**：維護者在 `main` 完成剛開始的 spec 後，`sdd-drive` 可能再對它執行步驟；舊分支會讓步驟從舊的 commit 開始，或因分岔而被拒絕。沒有遺失內容。
- **放下後以完全相同的任務重新開始**：`sdd-drive` 依 `tasks.md` 的內容記得先前的對照檢查，勾選後可能直接視為完成。門檻的 `tests` 要求測試屬於目前的 commit，所以仍不會合併，由修補任務補上測試。
- **維護者與 `main` 各自修改進行中的 spec**：依維護者的版本 `redo` 後，PR 與 `main` 有衝突，是紅線；維護者讓 `main` 採用相同版本後就能合併。

事件格式新增欄位，仍是 `v: 1`；相容性與 R15 相同。
