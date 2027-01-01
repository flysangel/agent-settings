# Tasks: Orca bot 入庫並部署

**Input**: `specs/021-orca-bot-deploy/` 的 plan.md、spec.md、research.md、data-model.md、contracts/、quickstart.md

**Tests**: spec FR-011 要求自動測試，所以包含測試任務。

**Organization**: 依 user story 分階段。[P] 表示改不同檔案、且不依賴同一階段尚未完成的任務。

## 所有任務的共同要求

- 測試只能以暫存的家目錄部署與執行，MUST NOT 讀寫真正的 `~/.claude`、`~/.gemini`、`~/.orca`；MUST NOT 重新部署。
- 不修改 Spec Kit 的檔案與 CI 設定。Python 只用標準函式庫（pytest 只用於測試），讀寫文字指定 UTF-8。

## Phase 1: Setup

沒有需要的任務：沿用既有的專案結構、相依套件與 CI。

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 找到目標 bot 與測試用的假 bot，三個 user story 都依賴。

- [X] T001 [P] 在 `tools/deploy.py` 加上 bot 部分的基礎（data-model.md「bot 部分」「尋找目標」、research R2）：由 Claude 目標資料夾的上一層推得 `.orca`；讀 `.orca/bots/*/bot.json` 找 `name` 完全等於 `Project Supervisor` 的資料夾，不存在、無法解析或沒有 `name` 者不符合；兩個以上時依 contracts/cli.md「衝突」輸出並以結束碼 2 停止（`--replace` 也一樣，任何部分都不寫入）；掃描 `orca/project-supervisor/`（`source.parent / "orca" / "project-supervisor"`）時，含 data-model.md「bot 資料夾內的檔案」中不由專案管理的路徑就以 `DeployError` 停止
- [X] T002 [P] 在 `tests/conftest.py` 的 `Env` 加上暫存的 bot 來源（`tmp/repo/orca/project-supervisor/` 的小型 `SOUL.md` 與 `skills/sdd-watch/`）、建立假 bot 的輔助函式（`home/.orca/bots/<資料夾>/`，含 `bot.json`，名稱與資料夾可指定）；預設沒有 `.orca`

**Checkpoint**: `uv run --with pytest pytest` 通過。

## Phase 3: User Story 1 - bot 的規則由專案管理 (Priority: P1) MVP

**Goal**: 專案中的身分、規則與 skill 由同一個指令部署到「Project Supervisor」，更新與移除不動記憶。

**Independent Test**: 在有假 bot 的暫存家目錄安裝、改規則後更新、移除；bot 得到專案版本，記憶逐位元組相同。

- [X] T003 [P] [US1] 建立 `orca/project-supervisor/SOUL.md`：取 `contracts/soul-baseline.md` 的 `baseline:start` 與 `baseline:end` 之間的原文，只做 `contracts/bot-content.md`「SOUL.md」表列的調整，其餘逐字保留
- [X] T004 [P] [US1] 依 `contracts/bot-content.md`「skills/sdd-watch」與 research R7 建立 `orca/project-supervisor/skills/sdd-watch/SKILL.md`（英文）與 `orca/project-supervisor/skills/sdd-watch/README.md`（繁體中文簡述）。現有版本在 `~/.orca/bots/project-supervisor/skills/sdd-watch/SKILL.md`，只可讀取作參考（沒有時依契約撰寫）；卡住門檻寫 30 分鐘
- [X] T005 [P] [US1] 依 `contracts/bot-content.md` 的 check.py 表與 data-model.md「check.py 的 state.json」建立 `orca/project-supervisor/skills/sdd-watch/scripts/check.py`（以 `~/.orca/bots/project-supervisor/skills/sdd-watch/scripts/check.py` 為唯讀參考；加上 `dependencies = []` 的 inline metadata；卡住的指紋只喚醒一次，不套用既有的定時重提），在 `.gitignore` 排除 `orca/project-supervisor/skills/sdd-watch/state.json`，並在新的 `tests/unit/test_orca_bot.py` 測試：兩個專案的狀態互不影響、舊格式或損壞的狀態視為沒有紀錄、執行中不喚醒、卡住只喚醒一次、對專案只讀取（以假的子程序輸出，不需要 `gh` 與網路）
- [X] T006 [P] [US1] 在 `tools/deploy.py` 讓找到唯一 bot 時把第三個部分加入安裝與更新（規劃後依 Claude、agy、bot 套用；路徑以 `~/.orca/bots/<資料夾>/` 顯示；安裝紀錄在該資料夾的 `.agent-settings/`，research R3），移除時處理每個有安裝紀錄的 `.orca/bots/<資料夾>/`，不看名稱與數量；更新檔頭的模組說明（依賴 T001）
- [X] T007 [US1] 在 `tests/unit/test_orca_bot.py` 加上入庫內容的檢查（依賴 T003、T004、T005）：沒有機密、信箱、機器路徑、對話 ID、日期；`SOUL.md` 沒有 `Never` 段落；`SKILL.md` 有 `name: sdd-watch` 與 `description`、是英文並有 README
- [X] T008 [US1] 新增 `tests/unit/test_deploy_orca.py`（依賴 T002、T006）：`--replace` 取代既有規則並備份、逐位元組相同；改專案規則後更新；記憶、`state.json`、bot 自己的 skill 與 Orca 的檔案在安裝、更新、`--replace`、移除後都相同；重複執行與中斷後再執行結果相同；移除（含 bot 改名後）只刪本專案檔案並還原備份；重建 bot 後一次 `--replace` 恢復全部；`bot.json` 損壞不失敗；兩個同名 bot 結束碼 2（含 `--replace`）；來源含不管理的路徑時不寫入任何部分
- [X] T009 [US1] 更新 `tests/unit/test_repo_layout.py`（依賴 T003 至 T006）：有假 bot 時安裝本 repo，bot 得到的檔案恰好是 `orca/project-supervisor/` 全部；`orca/README.md` 不部署；修正「nothing of orca/ is installed」的註解
- [X] T010 [US1] 在 `tests/e2e/_common.py` 讓來源 repo 包含 `orca/`（忽略 `__pycache__`），並加上建立假 bot 的輔助函式（依賴 T003 至 T006）
- [X] T011 [P] [US1] 在 `tests/e2e/test_setup_sh.py` 新增有 bot 的安裝（含衝突與 `--replace`）與移除（依賴 T010）
- [X] T012 [P] [US1] 在 `tests/e2e/test_setup_ps1.py` 新增與 T011 相同的情境（依賴 T010）

**Checkpoint**: US1 可獨立測試，`uv run --with pytest pytest` 通過。

## Phase 4: User Story 2 - bot 自行修改的規則不會遺失 (Priority: P1)

**Goal**: bot 修改或刪除已部署的規則時停止並列出差異，取代前一定保留。

**Independent Test**: 部署後改 bot 的規則再更新，結束碼 2、沒有寫入、列出差異；`--replace` 後舊內容仍在。

- [X] T013 [US2] 在 `tools/deploy.py` 加上 data-model.md「檔案的分類」：bot 部分的 `conflict-deleted`（原因 `deleted since install`，`--replace` 時重新建立；`applying` 狀態仍為 `create`；Claude 與 agy 行為不變），以及適用所有部分的備份補充（`backups/` 已有不同內容的原檔時，目前的檔案移到 `discarded/<時間>/`，research R5）
- [X] T014 [US2] 在 `tools/deploy.py` 依 contracts/cli.md「衝突」與 research R4 為安裝、更新時 bot 部分的衝突輸出 `difflib` 差異（依賴 T013）。`SECRET_PATTERNS` 從 `claude/skills/sdd-grill/scripts/sdd_grill.py` 複製一份；比契約多一項限縮：私鑰從 BEGIN 到 END 的每一行都隱藏，因為樣式只認得 BEGIN 行，只隱藏它會讓金鑰內容進入輸出（原則 V）
- [X] T015 [US2] 在 `tests/unit/test_deploy_orca.py` 加上（依賴 T013、T014）：既有規則、修改、刪除時結束碼 2 且三個部分都沒有寫入；只有其他部分衝突時 bot 也不寫入；收回專案後更新成功；安裝紀錄遺失但備份仍在時不遺失內容；差異的方向與格式；疑似機密（含私鑰區塊）被隱藏、非 UTF-8、主控台編碼不支援中文時不失敗；移除的衝突不附差異；`SECRET_PATTERNS` 與 `sdd_grill` 一致

**Checkpoint**: US1 與 US2 的測試通過。

## Phase 5: User Story 3 - 沒有 Orca 也能安裝 (Priority: P2)

**Goal**: 沒有 Orca 或 bot 時略過並說明，其他部分照常完成。

**Independent Test**: 在沒有 `.orca` 的暫存家目錄安裝，結束碼 0 並有 `skipped orca` 一行。

- [X] T016 [US3] 在 `tools/deploy.py` 依 contracts/cli.md「輸出」在安裝與更新時輸出兩種 `skipped   orca (...)` 行（在摘要之前，結束碼不變，不建立任何資料夾）
- [X] T017 [P] [US3] 在 `tests/unit/test_deploy_orca.py` 加上（依賴 T016）：沒有 `.orca`、有 `.orca` 但沒有 bot 各自的說明與結束碼；沒有建立資料夾；之後建立 bot 再更新就補上
- [X] T018 [P] [US3] 依新增的 `skipped` 行更新 `tests/unit/test_deploy.py`、`tests/unit/test_deploy_agy.py`、`tests/e2e/test_setup_sh.py`、`tests/e2e/test_setup_ps1.py` 中對 `skipped` 的斷言（依賴 T016）

**Checkpoint**: 三個 user story 的測試全部通過。

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T019 [P] 改寫 `orca/README.md`（繁體中文）：內容、安裝位置、收回 bot 修改的作法、重建後以 `--replace` 恢復
- [X] T020 [P] 更新根目錄 `README.md`：bot 的內容、安裝位置、略過、衝突與移除；舊名稱 claude-settings 的章節不動
- [X] T021 [P] 更新 `tools/setup.sh` 與 `tools/setup.ps1` 檔頭註解，只改註解
- [X] T022 對照 `specs/021-orca-bot-deploy/quickstart.md`「自動測試」表逐列確認有測試涵蓋，缺少的補在 `tests/unit/test_deploy_orca.py` 或 `tests/unit/test_orca_bot.py`；逐檔確認 `orca/project-supervisor/` 沒有特定專案的名稱；執行 `uv run --with pytest pytest` 全部通過（依賴 T019 至 T021）

## Dependencies & Execution Order

- Phase 2 阻擋所有 user story；T001、T002 可平行。
- US1：T003 至 T006 可平行；T007 依賴 T003 至 T005；T008 依賴 T006；T009、T010 依賴 T003 至 T006；T011、T012 依賴 T010。
- US2：依賴 US1；T013、T014、T015 依序。
- US3：依賴 US1；T016 之後 T017、T018 可平行。與 US2 沒有行為上的依賴，但改相同的檔案，所以排在 US2 之後。
- Polish：所有 user story 之後；T019 至 T021 可平行，T022 最後。

## Parallel Examples

- Foundational：T001、T002 同時進行。
- US1：T003、T004、T005、T006 同時進行；之後 T011、T012 同時進行。
- US2：沒有可平行的任務（T013、T014 改同一檔案，T015 測試兩者）。
- US3：T016 完成後，T017、T018 同時進行。

## Implementation Strategy

- **MVP**: Phase 2 加 US1（T001 至 T012）。此時能部署，但差異與刪除偵測要到 US2，所以 MVP 不部署到真正的 bot。
- 之後依序加入 US2、US3 與文件，全部完成並合併後才部署。

## Notes

- 需要 push 才能完成：確認 GitHub Actions 在 `ubuntu-latest` 與 `windows-latest` 通過（FR-011、原則 II）。
- 需要維護者在合併後操作的人工驗收：`quickstart.md`「以真的 Orca 驗收」，Linux 與 Windows 各一次，含確認 Windows 上 bot 資料夾的實際位置。
- 需要維護者知道：第一次部署會停止並列出 bot 目前精簡版 `SOUL.md` 與專案版本的差異（research R6）。
- 審查 PR 時再看一次 `orca/project-supervisor/` 沒有特定專案的名稱（quickstart.md）。

## Phase 7: Convergence

- [X] T023 CRITICAL：修正 `tools/deploy.py` 的 `apply_install` 與 `plan_install`，讓 `--replace` 在寫入 `applying` 紀錄之後、備份或移到 `discarded/` 之前中斷時，再次執行不會遺失內容。目前 `conflict-foreign` 與 `conflict-modified` 的檔案也把現有內容的 hash 記為 `previous`，再次執行時 `Manifest.owns` 因此成立並分類為 `update`，不加 `--replace` 也會直接覆寫，`backups/` 與 `discarded/` 都沒有副本。修正後，再次執行 MUST 先保留原檔或修改才寫入，或仍視為衝突；已備份後才中斷的情況仍能接續完成，移除時仍能還原原檔。在 `tests/unit/test_deploy_orca.py` 加上既有規則與部署後修改兩種情況的中斷測試，並確認共用此程式的 Claude 部分也不遺失內容 per Constitution III, FR-007, FR-008, SC-002 (partial)

## Phase 8: Convergence

- [X] T024 CRITICAL：修正 `tools/deploy.py` 的 `plan_install`、`apply_install` 與 `apply_remove`，讓專案不再提供、且已不在原處的檔案（分類為 `forget`）不會遺失備份的原檔。目前 `forget` 只把檔案從安裝紀錄移除，不還原 `backups/` 的原檔；之後執行移除時 `backups/` 整個被刪除，原檔永久遺失。已重現兩種情況：以 `--replace` 備份原檔後，bot 刪除該檔案且專案也不再提供，更新後再移除；更新在刪除該檔案之後、還原備份之前中斷，再次執行後移除。修正後，這兩種情況的更新 MUST 還原原檔，移除也 MUST NOT 刪除尚未還原的備份；沒有備份的檔案維持只移除紀錄。在 `tests/unit/test_deploy_orca.py` 加上兩種情況的測試，並確認共用此程式的 Claude 部分也不遺失原檔；同步更新 `specs/021-orca-bot-deploy/data-model.md` 中 `forget` 的說明 per Constitution III, FR-008, SC-002 (partial)

## Phase 9: Convergence

- [ ] T025 修正 `tools/deploy.py` 的 `apply_install`，讓重新建立的檔案（分類為 `create` 或 `conflict-deleted`）只在 `backups/` 確實有原檔時才記錄 `backup`。目前沿用舊紀錄的 `backup: true`，所以原檔不在 `backups/`、檔案也已不在原處時，本工具新寫入的檔案會被 `already_restored` 當成已還原的原檔。已重現：`--replace` 在寫入 `applying` 紀錄之後、備份之前中斷，接著 `SOUL.md` 被刪除，再次執行會建立 `SOUL.md`；之後修改專案規則再更新，會誤報 `not installed by this tool`；執行移除則把本工具部署的 `SOUL.md` 留在原處，安裝紀錄卻已刪除。修正後，這種情況的更新 MUST 直接成功，移除 MUST 刪除該檔；`applying` 紀錄同樣依此記錄，且再次中斷時仍能接續。原檔仍在原處的情況（T023、T024）MUST 維持不刪除、不直接覆寫。在 `tests/unit/test_deploy_orca.py` 加上更新與移除兩種情況的測試，並包含共用此程式的 Claude 部分；同步更新 `specs/021-orca-bot-deploy/data-model.md` 中紀錄有 `backup` 但 `backups/` 沒有該檔的說明 per FR-008 (partial)
