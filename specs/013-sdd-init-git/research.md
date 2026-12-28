# Research: sdd-init 補上 git repository 的建立

git 的行為以 2.43.0 在 Linux 的暫存目錄實際執行確認；標為「待 CI 確認」的部分還沒有在 Windows 驗證。

## R1. 如何判定專案是否在 repository 內

**Decision**: 三種狀態，在導入成功之後、`git init` 之前判定：

1. `git rev-parse --git-dir` 成功：**inside**。
2. 失敗，且以下全部成立：**none**。
   - 以 `LC_ALL=C` 執行時，stderr 以 `fatal: not a git repository (or any` 開頭；
   - 專案目錄與每一層上層目錄都沒有名為 `.git` 的項目，而且每一層都能檢查；
   - 環境變數沒有設定 `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE`、`GIT_OBJECT_DIRECTORY`、`GIT_COMMON_DIR`。
3. 其他情況：**unknown**，不建立 repository，回報原因。

**Rationale**:
- git 的結束碼不能區分原因：不在 repository 內、擁有者不符、`.git` 檔案損壞都是 128，只有訊息不同。
- 只看訊息也不夠：`.git` 是空目錄時 git 同樣回報 `not a git repository (or any of the parent directories)`；
  跨檔案系統或設定 `GIT_CEILING_DIRECTORIES` 時 git 會提早停止尋找。檢查上層目錄可補上這些情況。
- 只看目錄也不夠：bare repository 沒有 `.git`。
- 兩種證據都成立才建立；誤判為 unknown 的代價只是維護者自行處理，誤判為 none 則會在 repository 內再建一個。

**Alternatives considered**: 沿用 `is_git_work_tree`（把擁有者不符當成不在 repository 內，違反 FR-006）；
只檢查 `.git`（漏掉 bare repository 與環境變數）。

## R2. 哪些檔案放入初始 commit

**Decision**: 紀錄內 `origin` 為 `speckit` 或 `sdd-init`、是一般檔案（不是 symlink）且雜湊與紀錄相同的檔案，加上紀錄本身。
以明確路徑和 `git --literal-pathspecs add` 加入，`.sh` 用 `--chmod=+x`。不使用 `git add -A`、`git add .` 或 `git commit -a`。

- 雜湊不同的檔案不加入，逐一列出。
- `origin` 為 `sdd-update` 的比對副本不是 `/sdd-init` 建立的，不加入。
- 被維護者的 ignore 規則排除的檔案不加入，逐一列出，也不使用 `-f`。先以 `git check-ignore -z --stdin` 找出，
  因為 `git add` 遇到被忽略的路徑時會以 1 結束，無法與真正的失敗區分。
- 紀錄本身被忽略時視為初始 commit 失敗：沒有紀錄的 commit 不符合 FR-002，而且 clone 後無法更新或移除。

**Rationale**: 紀錄是 spec 指定的唯一依據；明確路徑讓維護者的檔案沒有機會進入 index。忽略規則屬於維護者的 git 設定，
以 `-f` 加入等於繞過它（FR-007）。

**Alternatives considered**: 官方 extension 的 `git add .`（維護者已否決，可能提交機密）；
`git commit -- <路徑>`（仍需先加入未追蹤的檔案，沒有好處）。

## R3. 如何記錄 repository 由 `/sdd-init` 建立

**Decision**: 導入紀錄新增選用欄位 `repository_created: true`，只在為真時寫出；`schema` 維持 1。
`git init` 成功後、commit 之前寫入，所以它包含在初始 commit 內。

**Rationale**: 移除時本來就會讀紀錄；不存在就等於 false，所以既有紀錄不需轉換，也不會多出異動。現有的讀取程式忽略不認得的欄位，
不需提高 `schema`。`sdd-update` 以新的 `Record` 改寫紀錄，必須明確帶過這個欄位，否則更新一次就遺失。

**Alternatives considered**: 寫入 `.git/config`（修改 git 設定，clone 後也會遺失）；由第一個 commit 的訊息推斷
（維護者可改寫歷史，也可能撞名）；提高 `schema`（舊版 skill 會拒絕讀取，沒有對應的好處）。

## R4. 步驟順序與失敗後的狀態

**Decision**: 完成導入（紀錄為 `complete`）→ 判定狀態 → `git init` → 加入 `.sh` → 寫入紀錄
（`repository_created` 與 `staged_executable`）→ 加入其餘檔案與紀錄 → `git commit`。任何一步失敗就停止，不還原、不重試。

**Rationale**:
- 導入先完整結束，之後的失敗都不影響導入的檔案（FR-008）。
- 紀錄必須在加入 index 前是最終內容，否則 commit 後工作區不乾淨。
- commit 失敗時檔案留在 index，內容正是初始 commit 應有的，維護者排除原因後只需執行一次 `git commit`。
- 失敗後再次執行 `/sdd-init` 時專案已在 repository 內，依 FR-005 不 commit，因此回報必須直接給出 git 指令，不能說「再執行一次」。

**Alternatives considered**: 失敗時刪除 `.git`（刪除使用者目錄內的 repository 風險較高，也與「都保留」牴觸）；
失敗時清空 index（維護者要自行重選檔案與設定執行權限）。

## R5. 使用維護者的 git 設定

**Decision**: `git init` 不帶 `-b` 或 `--template`；`git commit -m` 不帶 `--no-verify`、`--no-gpg-sign`、`--author`。
唯一的附加設定是單次指令的 `-c user.useConfigOnly=true`，不寫入任何設定檔。

**Rationale**: 沒有設定 email 時，git 會嘗試以使用者名稱與主機名稱組出一個；是否成功取決於主機名稱，兩個平台甚至兩台機器的結果都不同，
成功時還會把主機名稱寫進歷史。`useConfigOnly` 讓「沒有設定身分」一律失敗並回報，符合 spec 的 Edge Case 與 FR-015。
它只停用推測：設定檔與 `GIT_AUTHOR_*`、`GIT_COMMITTER_*` 環境變數提供的身分照常使用（已實測）。

**已知限制**: 維護者自己的 pre-commit hook 若把其他檔案加入 index，那些檔案會進入 commit。那是維護者的設定，FR-007 不允許繞過。

## R6. commit 訊息

**Decision**: `chore: add Spec Kit <版本> with sdd-init`，不加 attribution 行。

**Rationale**: 腳本的輸出都是英文；ASCII 不受 `i18n.commitEncoding` 影響，兩個平台相同；
Conventional Commits 格式較容易通過維護者的 commit-msg hook。commit 由腳本產生，內容不是 Claude 撰寫的。

**Alternatives considered**: 繁體中文訊息（與維護者的習慣一致，但在非 UTF-8 的 commit 編碼設定下可能變成亂碼）。

## R7. 結束碼

**Decision**: 新增結束碼 **5**：導入已完成，但建立 repository 或初始 commit 失敗。unknown 狀態為 0。

**Rationale**: 結束碼 1 在 003 的意思是「可能部分寫入，再次執行會補齊」，在這裡是錯的指示。
unknown 時導入成功，不建立 repository 是規定的行為而不是失敗，與 003 在 repository 外的結束碼一致。

**Alternatives considered**: 以 0 結束並警告（SKILL.md 依結束碼決定是否走失敗流程，SC-005 會落空）。

## R8. 先前已導入、仍不在 repository 內的專案

**Decision**: 「已完整導入」與「補齊缺檔」兩條路徑結束時都進入同一個步驟。已完整導入時不連線、不執行官方工具。
狀態為 inside 時完全走 003 的邏輯，包括「維護者後來自行 `git init`」的補登執行權限。

**Rationale**: spec 的 Edge Case 要求補上；共用步驟使兩條路徑的結果與回報相同。

## R9. 移除

**Decision**: 003 的刪除規則不變。紀錄有 `repository_created` 時多兩件事：

- 回報 repository 與 commit 都被保留，以及刪除尚未提交。
- 取消加入 index 的範圍由「`.sh`」擴大為「這次刪除的所有檔案與紀錄」，條件仍是在 index 且不在 `HEAD`。

**Rationale**: 初始 commit 失敗後，`/sdd-init` 加入的所有檔案都留在 index；只取消 `.sh` 會留下指向已刪除檔案的項目，
維護者下次 commit 會把已移除的檔案提交進去。初始 commit 成功時這些檔案都在 `HEAD`，這個步驟不做任何事。

## R10. 測試

**Decision**: 以暫存目錄與真正的 git 測試，不模擬 git 的輸出。git 設定以 `GIT_CONFIG_GLOBAL` 指向測試自己的檔案。

- 擁有者不符：Linux 的 git 提供 `GIT_TEST_ASSUME_DIFFERENT_OWNER=1`（已實測）；Windows 是否有效待 CI 確認，
  無效時改以損壞的 `.git` 檔案覆蓋同一個 unknown 分支。
- commit 失敗：不設定身分、`commit.gpgSign` 配上不存在的 `gpg.program`、`init.templateDir` 內放會拒絕的 `pre-commit` hook。
- `git init` 失敗：以既有的測試替換方式讓 `git` 函式對 `init` 回傳失敗。
- 跨平台：既有的 e2e 改由 `/sdd-init` 的初始 commit 產生 bundle，由另一個平台 clone 後執行 Spec Kit 腳本，涵蓋 FR-004。

## R11. 實作時的決定

- `unknown` 的原因不含本機路徑（git 自己的錯誤文字除外），讓兩個平台的輸出格式相同。
- 移除時先刪除導入紀錄，再取消加入 index：紀錄此時已不在工作目錄，`git rm --cached` 不會因內容不同而拒絕。
- 寫入紀錄失敗時刪除暫存檔 `sdd-init.json.tmp`，避免依 stderr 指令執行 `git add .specify` 時把它提交進去。
- 測試用的假官方工具把 `.sh` 設為可執行，與真正的工具相同；否則在 Linux 上初始 commit 後工作區會顯示模式差異。
- 既有測試中需要「不在任何 repository 內」的情境，改以替換狀態判定維持；`tests/integration/test_sdd_update_real.py`
  的比對專案改為先 `git init`，因為測試環境沒有 git 身分。
