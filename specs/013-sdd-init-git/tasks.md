---

description: "013 sdd-init 補上 git repository 的建立：任務清單"
---

# Tasks: sdd-init 補上 git repository 的建立

**Input**: `specs/013-sdd-init-git/` 的設計文件

**Prerequisites**: [plan.md](./plan.md)、[spec.md](./spec.md)、[research.md](./research.md)、
[data-model.md](./data-model.md)、[contracts/cli.md](./contracts/cli.md)、[contracts/skill.md](./contracts/skill.md)、
[quickstart.md](./quickstart.md)

**Tests**: 要寫。FR-015 與 constitution II 要求自動測試。測試和它驗證的實作放在同一個任務，讓每個 commit 的測試都通過。

**Organization**: 依 user story 分組。不需要 Setup 階段：沒有新的相依套件、資料夾或 CI 設定。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可與同一階段的其他 [P] 任務同時進行（改不同檔案，且互不相依）
- **[Story]**: 所屬的 user story（US1、US2、US3）

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 紀錄欄位與狀態判定。這一階段不改變任何指令的行為。

- [X] T001 在 `home/skills/sdd-init/scripts/sdd_init.py` 的 `Record`、`serialize_record`、`load_record` 加入欄位 `data-model.md` `Record.repository_created`；在 `home/skills/sdd-update/scripts/sdd_update.py` 改寫紀錄的兩處 `S.Record(...)`（`applying` 與 `complete`）帶過它；測試寫在新檔 `tests/unit/test_sdd_init_git.py`（讀寫、沒有欄位的紀錄重新寫出時位元組不變、非 boolean 視為無法解析）與 `tests/unit/test_sdd_update.py`（更新後欄位仍在）
- [X] T002 在 `home/skills/sdd-init/scripts/sdd_init.py` 新增判定 `data-model.md`「Repository 狀態」（`inside`、`none`、`unknown` 加一行原因）的函式，依 `research.md` R1，先不接到指令；在 `tests/unit/test_sdd_init_git.py` 以真正的 git 測試三種狀態（根目錄、子目錄、worktree、尚無 commit、bare、`GIT_DIR` 等環境變數、空的 `.git` 目錄、內容損壞的 `.git` 檔案、擁有者不符依 `research.md` R10）

**Checkpoint**: 既有行為不變，全部測試通過。

---

## Phase 3: User Story 1 - 在全新目錄一個指令完成導入與版本控制 (Priority: P1) 🎯 MVP

**Goal**: 在不屬於任何 repository 的目錄執行 `/sdd-init`，得到已導入且有初始 commit 的 repository。

**Independent Test**: `quickstart.md` 情境 1、2、5。

- [X] T003 [US1] 在 `home/skills/sdd-init/scripts/sdd_init.py` 的新導入與補齊缺檔路徑（`_apply_init`）接上建立 repository 與初始 commit：依 `research.md` R2、R4、R5、R6 與 `data-model.md`「初始 commit」的分類（被修改、被忽略、加入）、`.sh` 為 100755、寫入 `data-model.md` `Record.repository_created`；輸出依 `contracts/cli.md`「init 的輸出」（`excluded`、各種 `Git:` 行、未提交檔案的提醒、bare repository 保留原訊息、`unknown` 不建立且結束碼 0）；建立 repository 後任一步失敗先以結束碼 5 停止。同一個 commit 內更新 `tests/unit/test_sdd_init.py` 中「不在 git 內」的既有預期、讓 `tests/conftest.py` 的 `make_project` 在不建立 repository 時也有測試自己的 git 身分，並在 `tests/unit/test_sdd_init_git.py` 加入本故事的驗收情境 1–4、被修改與被忽略的檔案、`core.hooksPath` 或預設分支等維護者設定照常生效
- [X] T004 [US1] 依 `research.md` R8 與 `contracts/cli.md`「先前已完整導入」，讓 `home/skills/sdd-init/scripts/sdd_init.py` 的已完整導入路徑在狀態為 `none` 時補上 repository 與初始 commit、`unknown` 時只回報原因，兩者都不連線、不執行官方工具；在 `tests/unit/test_sdd_init_git.py` 測試這兩種情況與重複執行零異動（FR-010）
- [X] T005 [US1] 依 `contracts/cli.md`「結束碼」與「失敗時的 stderr」完成 `home/skills/sdd-init/scripts/sdd_init.py` 的失敗回報（`git init`、`git add`、`writing the record`、`git commit` 四個步驟，紀錄被忽略視為失敗，沒有身分時的提示，各步驟的下一步指令）；在 `tests/unit/test_sdd_init_git.py` 依 `research.md` R10 測試各種失敗、已完成的部分都保留、照 stderr 的指令執行可得到同樣的初始 commit，以及導入本身失敗時不建立 repository
- [X] T006 [P] [US1] 在 `tests/integration/test_sdd_init_real.py` 新增以官方工具在空目錄完成導入與初始 commit 的測試（git 身分由測試的環境變數提供）：一個 commit、工作區乾淨、`.sh` 為 100755、commit 的檔案等於紀錄的檔案加紀錄、再次執行沒有異動
- [X] T007 [P] [US1] 修改 `tests/e2e/test_cross_platform.py` 的 `test_produce_bundle`：不先 `git init`，由 `/sdd-init` 的初始 commit 產生 bundle（git 身分由該檔案設定的環境變數提供），保留既有的模式與換行斷言（FR-004）

**Checkpoint**: US1 可獨立使用。

---

## Phase 4: User Story 2 - 既有 repository 不受影響 (Priority: P1)

**Goal**: 已在 repository 內或無法確定時，不建立 repository、commit 或分支。

**Independent Test**: `quickstart.md` 情境 3、4。

- [X] T008 [US2] 在 `tests/unit/test_sdd_init_git.py` 以整個 `init` 指令測試本故事的三個驗收情境：根目錄、子目錄、worktree、尚無 commit 的 repository 與 bare repository 的 commit、分支、`.git` 都不增加且輸出與 003 相同；`unknown` 時結束碼 0、回報原因、不建立。若測試失敗，修正 `home/skills/sdd-init/scripts/sdd_init.py`

**Checkpoint**: US1 與 US2 都成立。

---

## Phase 5: User Story 3 - 移除時保留版本歷史 (Priority: P2)

**Goal**: 移除後 repository 與所有 commit 保留，回報說明。

**Independent Test**: `quickstart.md` 情境 6。

- [X] T009 [US3] 依 `research.md` R9 與 `contracts/cli.md`「remove 的輸出」修改 `home/skills/sdd-init/scripts/sdd_init.py` 的 `cmd_remove`：`data-model.md` `Record.repository_created` 為 true 時，取消加入 index 的範圍擴大到這次刪除的檔案與紀錄，並輸出 `Git:` 一行；在 `tests/unit/test_sdd_init_git.py` 測試有維護者 commit 時移除後 commit 全部保留、初始 commit 失敗後移除不在 index 留下項目、沒有刪除任何檔案時的訊息

**Checkpoint**: 三個 user story 都成立。

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 文件（FR-014）。

- [X] T010 [P] 依 `contracts/skill.md` 修改 `home/skills/sdd-init/SKILL.md`（英文）與 `home/skills/sdd-init/README.md`（繁體中文），並在 `tests/unit/test_sdd_init_skill.py` 加入對應的內容檢查
- [X] T011 [P] 依 `contracts/skill.md`「README.md」修改 `README.md`：「在專案導入 Spec Kit」一節說明新行為、新增涵蓋 spec 七個階段的流程對照表，並說明不安裝官方 git extension 的原因

---

## Dependencies & Execution Order

- T001 → T002 → T003 → T004 → T005。T001 必須早於 T003，否則中間的 commit 會讓 `sdd-update` 遺失欄位（plan.md）。
- T006、T007 在 T005 之後，兩者可同時進行。
- T008（US2）在 T005 之後；T009（US3）在 T008 之後。兩者與前面的任務共用 `tests/unit/test_sdd_init_git.py`，所以依序。
- T010、T011 在 T009 之後，兩者可同時進行。

## Parallel Example: User Story 1

```text
T006  tests/integration/test_sdd_init_real.py
T007  tests/e2e/test_cross_platform.py
```

US2 與 US3 各只有一個任務，沒有可同時進行的部分。

## Implementation Strategy

1. MVP：T001–T005。狀態判定在 T002 完成，所以 MVP 就不會在既有 repository 內再建一個。
2. 接著 T006–T007 驗證真正的官方工具與跨平台，T008 驗收 US2，T009 完成 US3，最後 T010–T011。
3. 每個任務完成時執行 `uv run --with pytest pytest`，通過後 commit。

## Notes

以下需要維護者或 push 之後才能完成，不列為任務：

- push 後確認 CI 的 `test` 與 `cross-platform` job 在 Linux 與 Windows 都通過（FR-015）。
- `research.md` R10 待 CI 確認：`GIT_TEST_ASSUME_DIFFERENT_OWNER` 在 Windows 是否有效；無效時改以損壞的 `.git` 檔案涵蓋 `unknown`。
- 部署後在 Claude Code 的空目錄輸入 `/sdd-init`，確認 Claude 只執行一次腳本、不自行執行 git 指令（`quickstart.md`「在 Claude Code 內」）。

---

## Phase 7: Convergence

- [ ] T012 在 `home/skills/sdd-init/scripts/sdd_init.py` 的 `_apply_init` 重建 `Record` 時帶過既有紀錄的 `repository_created`（目前補齊缺檔會把它改回 false，之後 `remove` 不再說明 repository 被保留，初始 commit 失敗後留在 index 的檔案也不會全部取消）；在 `tests/unit/test_sdd_init_git.py` 測試：由 `/sdd-init` 建立 repository 後刪除一個導入的檔案、再次執行 `init` 補齊，欄位仍為 true，且 `remove` 輸出 `contracts/cli.md`「remove 的輸出」的 `Git:` 一行 per FR-011、`data-model.md` `Record.repository_created` (partial)
