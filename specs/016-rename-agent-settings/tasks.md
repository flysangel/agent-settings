---
description: "Task list for 016-rename-agent-settings"
---

# Tasks: 專案改名為 agent-settings 並調整結構

**Input**: `specs/016-rename-agent-settings/` 的 plan.md、spec.md、research.md、data-model.md、contracts/cli.md、quickstart.md

**Tests**: 需要。FR-014 要求兩個平台的 CI 都有通過的自動測試。

**Organization**: 依 user story 分階段。`home/` 改名為 `claude/` 是所有 story 的前提（測試與 `deploy.py` 都讀這個目錄），
因此放在 Foundational；User Story 3 只剩 `agy/`、`orca/` 與結構檢查。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 與同一組相鄰的 [P] 任務改不同的檔案、彼此沒有相依，可以同時執行
- **[Story]**: US1（遷移）、US2（新安裝）、US3（結構）

## Phase 1: Setup

沒有需要的工作：沿用既有的專案結構、測試指令與 CI（plan.md Technical Context）。

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 把 `home/` 改名為 `claude/`（research R1），檔案內容不變。這個階段不改任何舊名稱 claude-settings。

- [X] T001 以 `git mv home claude` 搬移整個目錄（不修改其中任何檔案的內容），並把 `tools/deploy.py` 的預設來源 `"home"` 改為 `"claude"`，模組 docstring 的 `home/` 一併改為 `claude/`
- [X] T002 [P] 把 `tests/conftest.py` 中指向 repo 來源的路徑改為 `claude`：`SDD_INIT_PY`、`SDD_UPDATE_PY`、`SDD_GRILL_PY`、`SDD_REBUILD_PY` 與 `Env.source`（`tmp_path / "repo" / "claude"`）；`Env.home` 與其他暫存家目錄的 `"home"` 不改
- [X] T003 [P] 把指向 repo `home/` 的路徑與 docstring 改為 `claude`：`tests/unit/test_sdd_drive.py`、`tests/unit/test_sdd_drive_batches.py`、`tests/unit/test_sdd_drive_checklists.py`、`tests/unit/test_sdd_drive_plan_input.py`、`tests/unit/test_sdd_drive_skill.py`（含 `git ls-files` 的參數與預期清單）；檢查絕對路徑的 regex 中的 `/home/` 不改
- [X] T004 [P] 把指向 repo `home/` 的路徑與 docstring 改為 `claude`：`tests/unit/test_claude_md.py`（第 98 行的 `"/home/"` 不改）、`tests/unit/test_deploy.py`（`__pycache__` 測試的來源路徑）、`tests/unit/test_sdd_grill.py`、`tests/unit/test_sdd_grill_skill.py`、`tests/unit/test_sdd_init.py`、`tests/unit/test_sdd_init_skill.py`、`tests/unit/test_sdd_rebuild.py`、`tests/unit/test_sdd_rebuild_skill.py`、`tests/unit/test_sdd_update.py`、`tests/unit/test_sdd_update_skill.py`
- [X] T005 [P] 把 `tests/e2e/_common.py` 的 `make_source_repo` 與 `commit_change` 使用的 `home` 目錄改為 `claude`（`HOME_FILES` 名稱指安裝內容，可保留）

**Checkpoint**: `uv run --with pytest pytest` 通過，行為與改名前相同。

---

## Phase 3: User Story 1 - 既有安裝更新後自動改用新名稱 (Priority: P1) 🎯 MVP

**Goal**: 舊名稱的安裝紀錄、備份與本機 clone 在更新時遷移到新名稱；有衝突或新舊並存時停止且不寫入。

**Independent Test**: 在舊名稱且有一份備份的安裝上更新，成功且沒有衝突，之後移除能還原原檔。

### Tests for User Story 1

先寫測試，實作前應失敗。舊安裝的狀態依 research R13 建立：先安裝，再把紀錄與 clone 改回舊名稱。

- [X] T006 [US1] 在 `tests/conftest.py` 把 `Env.state` 改為 `.agent-settings`（data-model.md「安裝紀錄」），新增舊名稱的路徑屬性，以及建立舊安裝的輔助函式：安裝後把安裝紀錄改回 `~/.claude/.claude-settings/`；另可在 `env.home / ".claude-settings"` 建立有 `.git` 與指定 `origin` 的舊 clone
- [X] T007 [P] [US1] 在 `tests/unit/test_deploy.py` 把既有的 `.claude-settings` 字串改為 `.agent-settings`，並新增測試：遷移兩項與兩行 `migrated`、摘要 `Migrated. Files are already up to date.`、再執行為 `Already up to date.`；遷移後 `remove` 還原備份；手動改過檔案時結束碼 2 且不遷移，加 `--replace` 才遷移；各種新舊並存（含 `--replace` 與 `remove`）結束碼 2 且沒有異動；非目錄或沒有 `.git` 的同名項目不視為舊安裝；manifest 損毀仍整個搬移；中斷後只剩安裝紀錄待遷移；舊後綴暫存檔被清除；`origin` 為舊預設值才改寫、自訂值保留；clone 改名失敗時結束碼 1 且 `~/.claude` 沒有異動；`remove` 舊安裝時不改名、不搬 clone（research R4–R9、data-model.md「遷移狀態」、contracts/cli.md）
- [X] T008 [P] [US1] 在 `tests/e2e/_common.py` 把 `CLAUDE_SETTINGS_REPO` 改為 `AGENT_SETTINGS_REPO`，新增把已安裝的家目錄改回舊名稱（`.claude-settings` clone 與 `.claude/.claude-settings` 紀錄）的輔助函式
- [X] T009 [P] [US1] 在 `tests/e2e/test_setup_sh.py` 把既有斷言改用新名稱，並以 T008 的輔助函式新增測試：只有舊 clone 時更新它並遷移（兩行 `migrated`、沒有 `conflict`、之後 `remove` 還原備份）；新舊 clone 或紀錄並存時結束碼 2、輸出 contracts/cli.md 的訊息且不執行 git（例如舊 clone 沒有拉到新 commit）
- [X] T010 [P] [US1] 在 `tests/e2e/test_setup_ps1.py` 做與 T009 相同的修改與新增（同時驗證 Windows 能搬移執行中的 clone，research R13）

### Implementation for User Story 1

- [X] T011 [US1] 在 `tools/deploy.py` 改用新名稱：`STATE_DIR = ".agent-settings"`、暫存檔後綴 `.agent-settings-tmp`、docstring；保留舊名稱常數（舊紀錄目錄、舊 clone 目錄、舊後綴、新舊預設 `origin` URL）供偵測舊安裝使用（research R3）
- [X] T012 [US1] 在 `tools/deploy.py` 加入舊安裝偵測與新舊並存檢查（data-model.md「遷移狀態」、research R6）：安裝與移除都先檢查，並存時依 contracts/cli.md 輸出 `conflict` 行（路徑以 `~` 與 `/` 表示）並回傳 2，不提示 `--replace`；clone 位置由 `target.parent` 推得；`remove` 直接使用找到的那一份安裝紀錄，不遷移（research R9）
- [X] T013 [US1] 在 `tools/deploy.py` 的 `install` 加入遷移（research R4、R5、R7、R8、R10）：在檔案衝突檢查之後、任何寫入與 `Already up to date.` 判斷之前執行；先取得 `repo_commit`；舊 clone 的 `origin`（以 `git config --get remote.origin.url` 讀原始值）為舊預設值才改寫，再以 `os.rename` 改名，失敗時依 contracts/cli.md 輸出錯誤、回傳 1；接著刪除紀錄中各檔案與 manifest 旁的舊後綴暫存檔，再改名安裝紀錄目錄，之後的流程使用新位置；每項輸出 `migrated` 行，沒有其他異動時摘要為 `Migrated. Files are already up to date.`
- [X] T014 [P] [US1] 修改 `tools/setup.sh`（contracts/cli.md「一行指令」）：檢查指令後、任何 git 指令前檢查兩組新舊路徑並存（結束碼 2）；依表格選擇舊或新 clone 並執行其中的 `deploy.py`；改用新的預設 URL、`AGENT_SETTINGS_REPO`、`~/.agent-settings` 與註解中的新指令
- [X] T015 [P] [US1] 修改 `tools/setup.ps1`，行為與訊息和 T014 相同；函式改名為 `Invoke-AgentSettingsSetup`

**Checkpoint**: User Story 1 的測試全部通過。

---

## Phase 4: User Story 2 - 以新名稱安裝 (Priority: P2)

**Goal**: 新機器以新名稱的指令安裝，內容與改名前相同，不產生舊名稱的資料夾。

**Independent Test**: 在空的家目錄安裝，只出現 `~/.agent-settings` 與 `~/.claude/.agent-settings`。

- [X] T016 [P] [US2] 在 `tests/e2e/test_setup_sh.py` 的新安裝測試加上斷言：家目錄與 `~/.claude` 內沒有 `.claude-settings`，安裝的檔案與來源逐位元組相同
- [X] T017 [P] [US2] 在 `tests/e2e/test_setup_ps1.py` 加上與 T016 相同的斷言
- [X] T018 [P] [US2] 更新 `README.md`：標題、指令、路徑改用 agent-settings，`home/` 改為 `claude/`（含連結），說明 `claude/`、`agy/`、`orca/` 的分工，新增「從舊名稱 claude-settings 更新」一節（執行一次新指令即可、終端機不要停在舊 clone 內、新舊並存時的處理）；舊名稱只出現在這一節（research R12）

**Checkpoint**: User Story 1 與 2 都可獨立驗證。

---

## Phase 5: User Story 3 - 依對象整理的專案內容 (Priority: P3)

**Goal**: Claude、agy、Orca bot 各有自己的位置；沒有內容的對象不影響安裝。

**Independent Test**: 三個目錄都存在，Claude 的內容全部在 `claude/`，安裝只寫入 `claude/` 的內容。

- [X] T019 [P] [US3] 新增 `agy/README.md`（繁體中文）：這個目錄放 agy（Antigravity）的設定，內容尚未提供、目前不安裝（research R2）
- [X] T020 [P] [US3] 新增 `orca/README.md`（繁體中文）：這個目錄放 Orca bot 的設定，內容尚未提供、目前不安裝
- [X] T021 [P] [US3] 新增 `tests/unit/test_repo_layout.py`：`claude/CLAUDE.md`、`claude/skills/`、`agy/README.md`、`orca/README.md` 存在，沒有 `home/`；以暫存家目錄用 repo 實際的 `claude/` 安裝，安裝的檔案與 `claude/` 相同（排除 `deploy.py` 忽略的名稱），沒有任何 `agy/`、`orca/` 的內容

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T022 在 `tests/unit/test_repo_layout.py` 新增 FR-001 的檢查：`README.md`、`tools/`、`claude/`、`agy/`、`orca/` 的追蹤檔案中，`claude-settings`（含 `CLAUDE_SETTINGS`）只出現在 `README.md` 的舊名稱更新一節與 `tools/` 偵測舊安裝的程式
- [X] T023 執行 `uv run --with pytest pytest` 與 quickstart.md「檢查 repo 內容」的三項檢查（`home`→`claude` 全為 `R100`、既有 spec 沒有異動、舊名稱位置正確），修正 `tools/`、`tests/` 或 `README.md` 中發現的問題

---

## Dependencies & Execution Order

- Phase 2：T001 先完成；T002–T005 改不同檔案，可同時執行。
- US1：T006 → T007；T008 → T009、T010。T007、T008 可同時，T009、T010 可同時。實作 T011 → T012 → T013（同一個檔案），之後 T014、T015 可同時。
- US2：依賴 US1（名稱與 setup 腳本）；T016–T018 可同時。
- US3：只依賴 Phase 2；T019–T021 可同時。
- Polish：依賴全部 story；T022 → T023。

## Parallel Example: User Story 1

```text
T007 tests/unit/test_deploy.py      同時   T008 tests/e2e/_common.py
T009 tests/e2e/test_setup_sh.py     同時   T010 tests/e2e/test_setup_ps1.py
T014 tools/setup.sh                 同時   T015 tools/setup.ps1
```

## Implementation Strategy

- **MVP**: Phase 2 + US1。既有機器能繼續更新是最重要的部分。
- 之後依序加上 US2（文件與新安裝的驗證）、US3（結構）、Polish。
- 全部 story 在同一個 PR 合併：只合併 US1 時 README 仍寫舊指令。

## Notes

以下需要維護者或 push 之後才能完成，不是任務：

- push 後確認 CI 的 `test` job 在 `ubuntu-latest` 與 `windows-latest` 都通過（FR-014；`test_setup_ps1.py` 只能在 Windows 驗證）。
- 人工試跑 quickstart.md「在暫存家目錄試跑」的情境（選做，自動測試已涵蓋）。
- PR 合併後立即在 GitHub 把 repo 改名為 `agent-settings`，兩者之間不要在任何機器更新（research R7）。
- 改名後在每台舊機器執行一次新指令，確認有兩行 `migrated` 且沒有 `conflict`（quickstart.md「合併後」）。
