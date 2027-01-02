# Research: sdd-init 與 sdd-update 改為純規則

依據：[spec.md](./spec.md)、`.specify/memory/constitution.md`（2.0.0）、[plan-input.md](./plan-input.md)。
實測日期 2027-01-02，Linux，`specify-cli` 1.5.1（當時的最新穩定版），舊版以 1.2.6 代表；全部在暫存目錄進行。Windows 沒有在本機實測，由 [quickstart.md](./quickstart.md) 驗證。

下文的 `S` 代表 `uv tool run --from specify-cli==<版本> specify`。

## plan-input 逐項對照

| 項目 | 與 constitution、spec 的比對 | 處理 |
|---|---|---|
| [not-a-constraint] 導入與更新使用官方 specify-cli 的 init 與 integration install；確切參數在 plan 階段依當時的官方版本確認 | 沒有衝突，符合原則 I、IX 與 FR-002 | **採用並補充**。導入照做（R2）。更新時只用這兩個指令會讓 agy 停在舊版，所以加上同一個官方工具的 `integration upgrade` 與 `workflow remove`（R3） |

## R1. 取得最新穩定版

- **Decision**: 先執行 `uv tool run --from specify-cli@latest specify --version` 得到版本，之後的指令都以 `specify-cli==<版本>` 固定。
- **Rationale**: uv 的 `@latest` 會重新查詢，預設不選預覽版，不必自己讀 PyPI。固定版本後，同一次執行的每一步一定是同一版，也能回報版本。
  本機 `PATH` 上的 `specify` 是 1.2.6，可見不能直接用它。
- **Alternatives considered**: 每一步都用 `@latest`（中途發布新版時兩家會不同版）；`specify self upgrade`（更動維護者電腦上的安裝）。

## R2. 導入的指令

- **Decision**: 在 repository 的最上層依序執行：
  1. `S init --here --force --non-interactive --ignore-agent-tools --integration claude --script sh`
  2. `S integration install agy --script sh --force`
- **Rationale**: 實測兩步都是結束碼 0，兩家各 9 個 skill，預設 integration 是 `claude`。
  - 第 1 步的 `--force`：目錄只要不是空的，`--non-interactive` 就會拒絕。它會覆蓋同名檔案，所以執行前先確認沒有同名檔案（R4）。
  - 第 2 步的 `--force`：agy 沒有宣告可與其他 integration 並存，不加會被拒絕（`specs/018-speckit-dual-agents/research.md` R1）。
    刻意並存是因為 FR-003 要求兩家都能用。
  - `sh`：唯一不因導入平台而改變產出的選項（`specs/003-sdd-init/research.md` R1）；Windows 由 Git Bash 執行。
- 不需要設定 `PYTHONUTF8`：1.5.1 在 Windows 會自行改用 UTF-8 輸出。
- **Alternatives considered**: 在暫存目錄產生再複製（需要自己的程式，違反 FR-001）；`--script py`（直譯器名稱依導入的電腦而定）。

## R3. 更新的指令

- **Decision**: 依序執行：
  1. 已安裝的每一家：`S integration upgrade <家> --script sh --force`
  2. 還沒有的那一家：`S integration install <家> --script sh --force`
  3. `S workflow remove speckit`（專案有 `.specify/workflows/speckit/` 時才執行）
  4. R2 的 `S init …`
- **Rationale**: 從 1.2.6 更新到 1.5.1 的實測：

  | 做法 | 結果 |
  |---|---|
  | 只用 `init` 加 `integration install agy` | agy 的 skill 停在 1.2.6（回報 `already installed`、`No files were changed`），兩家停用的 `speckit-taskstoissues` 都留著 |
  | `integration upgrade` 兩家 | skill、範本、腳本與版本都更新，停用的 skill 被移除；但 `.specify/workflows/speckit/workflow.yml` 仍是舊版 |
  | 再執行 `init` | `workflow.yml` 仍是舊版：已安裝就略過 |
  | `workflow update` | 略過：`Not installed from a catalog` |
  | 上面的 4 步 | 與全新導入相同，只差時間戳、維護者的檔案與一個空的 `.specify/.workflow-install.lock` |

- 必須先 `upgrade` 再 `init`：`init` 會改寫 Claude 的 manifest，之後就找不到停用的 skill。
- 只有 Claude 或只有 agy 的專案，4 步執行後都是兩家齊全，預設都是 `claude`。
- constitution（已改寫的）、`specs/` 與 `.agents/skills/` 中維護者自己的 skill 都沒有變動；仍在完成後以 git 檢查（FR-006）。
- 官方指令的結束碼不是 0 就停止，不重試、不還原。
- **版本相同且兩家都有時不執行**：再執行只會改寫 3 個檔案的時間戳，並覆蓋維護者的修改，不符合原則 III 的重複執行結果相同。
  專案版本比最新穩定版還新時也停止，不降版。
- **Alternatives considered**: 刪除全部 Spec Kit 檔案再導入（刪除範圍靠規則描述，做錯的影響大）；接受 `workflow.yml` 過期（不符合 US2 情境 1）。

## R4. 開始前的檢查

- **Decision**: 只用 git 與檔案是否存在判斷，任一項不成立就停止，不寫入：
  - 在 git repository 內；之後的指令都在最上層執行。
  - `git status --porcelain --untracked-files=all` 沒有輸出。未追蹤的檔案也算未提交的變更。
  - 導入：沒有 `.specify/`、`.claude/skills/speckit-*`、`.agents/skills/speckit-*`。已有 `.specify/integration.json` 時請維護者改用 `/sdd-update`。
  - 更新：有 `.specify/integration.json`；尚未安裝的那一家沒有 `speckit-*` 資料夾。
- **Rationale**: FR-004 與 Edge Cases。同名檔案的檢查來自原則 III：實測 `install agy --force` 會直接覆蓋維護者自己的
  `.agents/skills/speckit-plan/SKILL.md`。直接看檔案而不看 git，因為被忽略的檔案不會出現在 `git status`，覆蓋後也取不回。
- 更新覆蓋維護者改過的 Spec Kit 檔案不違反原則 III：檔案是 skill 以官方工具建立的，修改已提交，可由 git 取回，spec 也如此要求（US2 情境 3）。

## R5. 指出維護者改過的檔案

- **Decision**: 更新前，把專案以 LF 換行 clone 到專案外的暫存資料夾，在那裡執行官方的 `S integration status --json`，
  記下 `manifests` 各項的 `modified_files`。更新後與 git 的變動清單對照，兩邊都有的就是「改過且被更新」的檔案。
  - clone：`git clone --quiet -c core.autocrlf=false -c core.eol=lf <專案> <暫存資料夾>`，用完刪除這個自己建立的資料夾。
  - `missing_files` 中在專案裡其實存在的檔案，代表它沒有進 git。更新後取不回，所以停止並請維護者先提交或取消忽略。
    `.specify/integration.json` 不在 clone 內時同樣處理。
- **Rationale**: 官方的 manifest 已有每個檔案的雜湊，不需要自己的紀錄（FR-008）。
  - 直接在專案執行會誤判：以 CRLF checkout 的專案（Git for Windows 的預設）有 32 個檔案被列為改過；改在 LF 的 clone 執行，
    正確列出 4 個。兩個平台做法相同。
  - 兩家都有時，`status` 因 agy 未宣告可並存，以結束碼 1 結束並列出 `unsafe-multi-install`。這是預期的，以輸出的 JSON 為準；沒有 JSON 才算失敗。
- **已知限制**: manifest 不含 `.specify/workflows/`，維護者改過它時只會出現在變動清單，不會特別標出。內容仍可從 git 取回。
- **Alternatives considered**: 以 git 比較「上次更新的 commit」與現在（維護者把更新與自己的修改放在同一個 commit 時會漏掉）。

## R6. 另一個平台不必重新導入

- **Decision**: 導入與更新的官方指令完成後，兩個平台都做兩件事：
  1. `git check-attr eol -- .specify/scripts/bash/common.sh` 的結果不是 `lf`，且沒有 `.specify/.gitattributes` 時，建立它；
     內容見 [contracts/skills.md](./contracts/skills.md)。已有這個檔案就不改，回報要加入的那一行。
  2. `git add --chmod=+x -- ".specify/scripts/bash/*.sh"`，把執行權限記進 index。
- **Rationale**: FR-010、SC-005。Windows 無法在檔案系統記錄執行權限，而 `core.autocrlf=true` 的 clone 會把 `.sh` 變成 CRLF。
  實測：在 `core.fileMode=false` 且 `.sh` 沒有執行權限的 repository 做完並提交，以 CRLF 設定 clone 後，`.sh` 是 LF、index 是 100755，
  `create-new-feature.sh` 與 `setup-plan.sh` 都能直接執行。已是 100755 時再執行沒有變動。
- 加引號是為了讓 git 自己展開 `*`，各種 shell 的結果相同。
- 加入暫存區不是提交，符合 FR-005；只記錄檔案模式不算修改 Spec Kit 的檔案（原則 I）。
- **與 FR-008、原則 I 的關係**: `.specify/.gitattributes` 是唯一由 skill 自己建立的檔案，不是 Spec Kit 的檔案。
  原則 I 要求分得清楚哪些檔案是自己建立的，FR-008 禁止逐專案的紀錄；以檔案開頭的註解與 skill 的 README 標明，兩者都滿足。
- **Alternatives considered**: 寫進根目錄的 `.gitattributes`（那是維護者的檔案）；請維護者自己處理（違反 SC-005）。

## R7. 完成後的回報

- **Decision**: 以 `git status --porcelain --untracked-files=all` 列出全部變動，不用 `git diff`，因為 `.sh` 已在暫存區。更新另外列出：
  - R5 的交集，以及查看差異的 `git diff HEAD -- <檔案>`。取回舊內容的方式是 `git show HEAD:<檔案>`；由維護者決定，agent 不執行。
  - `git status --porcelain --untracked-files=all -- .specify/memory/constitution.md specs` 有輸出時，指出檔案並提醒還原。
- 導入與更新後，`git check-ignore` 顯示兩家的 skill 或 `.specify/integration.json` 被忽略時，提醒它們不會進 git，另一個平台就用不到。
- 實作時補充（T015 實測）：在 `core.autocrlf=true` 的 clone 更新後，`git status` 會把只有換行不同、內容沒變的範本也標成修改。
  這些檔案仍列出，另以 `git diff HEAD --numstat` 分辨並註明只有換行不同；真正改過的檔案仍由 R5 判斷，不受影響。
- `.specify/.workflow-install.lock` 是官方工具留下的空檔案，照常列出；agent 不刪除。

## R8. 沒有程式，也不新增測試（原則 II、IX）

- **Decision**: 刪除兩支腳本（1455 行與 570 行）與它們的測試。不寫檢查規則用詞的測試，也不以測試重跑官方指令。
- **Rationale**: 依原則 IX 的三項條件：
  - 無法復原：要求乾淨的工作區，所有變動都能以 git 還原。
  - 不能依賴執行者的說法：結果由 git 的差異呈現，維護者自己看。
  - 不喚醒模型：只在維護者輸入指令時執行。

  三項都不符合，所以 MUST 是規則。原則 II 禁止測試 Markdown 的用詞，而重跑官方指令只是在測試 Spec Kit。
- 兩個平台的行為由 [quickstart.md](./quickstart.md) 驗證。

## R9. 受影響的測試與 CI

- **Decision**:
  - 刪除 `tests/unit/test_sdd_init.py`、`test_sdd_init_git.py`、`test_sdd_init_skill.py`、`test_sdd_update.py`、`test_sdd_update_skill.py`，
    `tests/integration/` 的兩個檔案，以及 `tests/e2e/test_cross_platform.py`、`test_cross_platform_update.py`。
  - `tests/unit/test_sdd_skills_agents.py`：檢查用詞的項目不再涵蓋這兩個 skill；「兩家都得到五個 skill」仍涵蓋五個（FR-011）。
  - `tests/conftest.py`：刪除只供上述測試使用的輔助函式與 `network` 標記（確認沒有其他測試使用後）；`make_project`、`git_run`、`real_run_env` 等共用的保留。
  - `.github/workflows/ci.yml`：刪除 `cross-platform-produce` 與 `cross-platform`，它們只測試這兩支腳本；保留兩個平台的 `test`。
- **Rationale**: 被測的程式不存在了。已確認 `main` 沒有 branch protection，唯一的 ruleset 是停用的，刪除 job 不會卡住合併。
- 其餘 skill 檢查用詞的測試由 028、029 等 spec 處理，不在本次範圍。

## R10. skill 的形式

- **Decision**: 各留 `SKILL.md`（英文）與 `README.md`（繁體中文）。
  - 保留 `disable-model-invocation: true` 與「Before you start」：agy 沒有限制由人啟動的設定，只能靠規則。
  - 刪除「Agent differences」：兩個 skill 都不問問題，只會停止並說明。
  - 兩者都不接受參數；輸入 `remove` 時說明沒有移除功能，以 git 還原或自行刪除（FR-007）。
- 兩份都寫出完整步驟，不互相引用：共用的只有幾行，而兩家安裝的路徑不同。

## R11. 既有專案與文件

- **Decision**: 舊工具留下的 `.specify/sdd-init.json` 與 `.specify/sdd-update/` 不再有用途。`/sdd-update` 不讀也不刪，存在時回報維護者可自行刪除。
  本 repo 自己的 `.specify/sdd-init.json` 在實作時刪除；它是本專案工具的檔案，不是 Spec Kit 的。
- 更新根目錄 `README.md` 的導入與更新兩節及現況說明，以及 `claude/skills/sdd-grill/README.md` 提到 `.specify/sdd-init.json` 的那一句。
- `claude/CLAUDE.md` 不改（spec 的 Assumptions）。`specs/003`、`004`、`013`、`018` 不改；本 spec 已寫明取代不同的行為。
