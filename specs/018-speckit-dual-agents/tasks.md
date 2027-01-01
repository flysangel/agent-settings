---

description: "Spec Kit 同時導入 Claude 與 agy 的任務清單"
---

# Tasks: Spec Kit 同時導入 Claude 與 agy

**Input**: `/specs/018-speckit-dual-agents/` 的 plan.md、spec.md、research.md、data-model.md、contracts/、quickstart.md

**Tests**: 包含。FR-012 與 constitution 原則 II 要求自動測試在 Windows 與 Linux 的 CI 上通過。

**Organization**: 依 user story 分組。每個 story 內先寫測試（此時應為失敗），再實作。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 與同一段內其他 [P] 任務改不同的檔案、互不相依，可同時執行
- **[Story]**: 所屬 user story（US1、US2、US3）
- 訊息文字一律照 [contracts/cli.md](./contracts/cli.md)，不在此重抄

## 拆分決定

- 不設 Setup 階段：沒有新模組、相依套件或設定要建立（plan.md 的 Structure Decision），直接從共用基礎開始。
- `run_official` 的參數改變會讓兩個 script 與三個單元測試檔同時受影響，因此呼叫端的配合修改全部放在
  Foundational，讓各 user story 從可通過的狀態開始。
- 兩家產生與檢查、紀錄範圍、同位置檢查、還原都放在 `sdd_init.py`（plan.md），同檔任務依序執行；
  平行化只用在不同檔案上。
- `/sdd-update` 在 Foundational 就改用兩家產出；「只有 Claude 且已是最新版也補上 agy」的判定屬於 US2。

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 兩個指令共用的產生、紀錄、檢查與還原

- [X] T001 在 `tests/conftest.py` 讓假的官方產出支援第三個參數 `integration`（`claude`、`agy`）：`claude` 步驟寫入只列 `claude` 的 `.specify/integration.json` 與 `claude.manifest.json`；`agy` 步驟新增與 Claude 同名的 `.agents/skills/speckit-*/SKILL.md` 與 `agy.manifest.json`，只改寫 `integration.json`。涵蓋 `write_fake_official_output`、`fake_versioned_official`、`write_versioned_official_output`，並新增把專案改成「只有 Claude 的舊專案」的 helper（刪除 agy 的檔案與紀錄項目，`init_options` 改回舊格式）
- [X] T002 在 `claude/skills/sdd-init/scripts/sdd_init.py` 將 `run_official_tool` 改為 `(version, dest, integration)`（指令見 contracts/cli.md「官方工具」，research.md R1），新增共用的兩步產生函式與寫入前的並存檢查（data-model.md「暫存產出」、research.md R2）、「無法並存」的例外與回報（結束碼 4），並讓 `cmd_init` 使用它
- [X] T003 在 `claude/skills/sdd-init/scripts/sdd_init.py` 讓 `Record` 帶導入範圍並讀寫兩種格式（data-model.md `導入紀錄.init_options`），新的導入為兩家、寫回時保留原範圍；`is_recordable_path`、`is_recordable_dir` 與錯誤訊息加入 `.agents/` 的範圍（data-model.md `導入紀錄.entries[].path`、`導入紀錄.created_dirs`）；範圍只有 Claude 時（被中斷的舊導入、補回缺少的檔案）`cmd_init` 只執行 `claude` 步驟
- [X] T004 在 `claude/skills/sdd-init/scripts/sdd_init.py` 新增共用函式，找出要寫入的兩個路徑解析符號連結後指向同一位置的情況（data-model.md「寫入前的衝突」、research.md R7），供兩個 script 使用
- [X] T005 在 `claude/skills/sdd-init/scripts/sdd_init.py` 新增共用的還原機制（data-model.md「還原的範圍」、research.md R5）：寫入前把將被取代或刪除的檔案備份到專案外的暫存目錄並記下 index 項目；還原建立的檔案與目錄、被取代或刪除的檔案、index，紀錄最後還原；回傳無法還原的路徑
- [X] T006 [P] 在 `claude/skills/sdd-update/scripts/sdd_update.py` 改用 `sdd_init.py` 的兩步產生函式與無法並存的回報（`nothing` 用 `changed`），更新完成的紀錄範圍為兩家、`applying` 紀錄保留原範圍
- [X] T007 [P] 在 `tests/unit/test_sdd_init.py` 讓 `Runner.official` 接受 `integration`，並調整因兩家產出與紀錄格式而改變的既有預期（呼叫次數、檔案清單、數量）
- [X] T008 [P] 在 `tests/unit/test_sdd_init_git.py` 讓 `Init.official` 接受 `integration`，並調整初始 commit 的檔案清單與數量等既有預期
- [X] T009 [P] 在 `tests/unit/test_sdd_update.py` 讓假的官方工具（含 `UpdateRunner.official` 與直接傳入的 lambda）接受 `integration`，並調整因兩家產出而改變的既有預期

**Checkpoint**: `uv run --with pytest pytest -m "not network"` 通過

---

## Phase 3: User Story 1 - 導入一次，兩家都能用 (Priority: P1) 🎯 MVP

**Goal**: `/sdd-init` 一次導入兩家，失敗時不留下一部分

**Independent Test**: 在空的專案執行 `/sdd-init`，兩家的 `speckit-*` skill 名稱相同；再執行一次沒有任何異動（quickstart.md 第 2、4 節）

### Tests for User Story 1

- [X] T010 [P] [US1] 在 `tests/unit/test_sdd_init.py` 加入測試：導入兩家與重複執行；沒有 agy 仍導入兩家；各種無法並存的情況結束碼 4 且專案沒有異動；兩路徑同一位置；既有的 agy skill 略過；只有 Claude 的紀錄可讀且輸出 `Agy:` 一行；各寫入步驟注入失敗後專案與 index 和執行前相同（把原本驗證留下 `applying` 的測試改為驗證還原，另以不被攔截的例外模擬強制結束後由下次執行完成）；還原失敗時列出路徑
- [X] T011 [P] [US1] 在 `tests/unit/test_sdd_init_git.py` 加入測試：初始 commit 包含兩家；commit 之前失敗時列出的 `git add` 指令依範圍不同；結束碼 5 不還原
- [X] T012 [P] [US1] 在 `tests/integration/test_sdd_init_real.py` 用真實官方工具驗證：兩家 skill 名稱集合相同且不為空、`integration.json` 列出兩家、`PATH` 上沒有 agy 時仍可導入、重複執行沒有異動
- [X] T013 [P] [US1] 在 `tests/e2e/test_cross_platform.py` 驗證在一個平台導入並提交後，另一個平台 clone 的兩家檔案都可用
- [X] T014 [P] [US1] 在 `tests/unit/test_sdd_init_skill.py` 加入 `SKILL.md` 與 README 的檢查（contracts/skill.md 的 `sdd-init` 與共通各列）

### Implementation for User Story 1

- [X] T015 [US1] 在 `claude/skills/sdd-init/scripts/sdd_init.py` 把同位置檢查與還原接到 `_apply_init` 與 `_stage_only`（寫入失敗與 `KeyboardInterrupt`，訊息見 contracts/cli.md「寫入失敗」）；加入範圍只有 Claude 時的 `Agy:` 一行、依範圍決定結束碼 5 的 `git add` 指令，並更新模組 docstring
- [X] T016 [P] [US1] 依 contracts/skill.md 更新 `claude/skills/sdd-init/SKILL.md`（英文）
- [X] T017 [P] [US1] 依 contracts/skill.md 更新 `claude/skills/sdd-init/README.md`（繁體中文，含移除兩家的說明）

**Checkpoint**: US1 可單獨驗收

---

## Phase 4: User Story 2 - 更新時補上 agy (Priority: P1)

**Goal**: `/sdd-update` 一起更新兩家，並為只有 Claude 的專案補上 agy

**Independent Test**: 在只導入過 Claude 且已是最新版的專案執行 `/sdd-update`，agy 的 skill 已補上，constitution 與 specs 沒有改變（quickstart.md 第 3 節）

### Tests for User Story 2

- [X] T018 [P] [US2] 在 `tests/unit/test_sdd_update.py` 加入測試：data-model.md「更新的判定」各列；補上 agy 後再執行沒有異動；版本有變時多出的 `Agy:` 行；專案較新時不補並說明；改過的檔案與維護者自己的同名 agy skill 保留並附比對副本；無法並存與同位置時沒有異動；各寫入步驟注入失敗後完全還原（改寫原本驗證留下 `applying` 的測試）；被強制結束的補上作業下次完成
- [X] T019 [P] [US2] 在 `tests/integration/test_sdd_update_real.py` 用真實官方工具驗證：只有 Claude 的舊版與最新版專案都補上 agy，結果的 agy 檔案與直接導入相同
- [X] T020 [P] [US2] 在 `tests/e2e/test_cross_platform_update.py` 驗證在一個平台更新並補上 agy 後，另一個平台 clone 的兩家檔案都可用
- [X] T021 [P] [US2] 在 `tests/unit/test_sdd_update_skill.py` 加入 `SKILL.md` 與 README 的檢查（contracts/skill.md 的 `sdd-update` 與共通各列）

### Implementation for User Story 2

- [X] T022 [US2] 在 `claude/skills/sdd-update/scripts/sdd_update.py` 依 data-model.md「更新的判定」改寫 `decide` 與 `cmd_update`（含 research.md R6 被中斷的補上作業），並加入 contracts/cli.md「sdd_update.py」的摘要行與 `Agy:` 行
- [X] T023 [US2] 在 `claude/skills/sdd-update/scripts/sdd_update.py` 於 `make_plan`／`apply_update` 接上 `sdd_init.py` 的同位置檢查與還原（含比對副本、舊副本、刪除的檔案與目錄、index），輸出「寫入失敗」訊息
- [ ] T024 [P] [US2] 依 contracts/skill.md 更新 `claude/skills/sdd-update/SKILL.md`（英文）
- [ ] T025 [P] [US2] 依 contracts/skill.md 更新 `claude/skills/sdd-update/README.md`（繁體中文）

**Checkpoint**: US1 與 US2 皆可單獨驗收

---

## Phase 5: User Story 3 - 一併移除 (Priority: P3)

**Goal**: `/sdd-init remove` 移除兩家由本專案導入且未被改過的檔案

**Independent Test**: 導入兩家後改動一個檔案再移除，只留下改過的檔案與 specs（quickstart.md 第 2 節後半）

### Tests for User Story 3

- [ ] T026 [P] [US3] 在 `tests/unit/test_sdd_init.py` 加入移除測試：兩家都刪除；改過的 agy 檔案列為 `kept`；維護者自己的 `.agents/skills/` 內容保留且不出現在輸出；空的 `.agents` 目錄刪除；超出範圍的紀錄拒絕且訊息列出 `.agents/skills/speckit-*/`
- [ ] T027 [P] [US3] 在 `tests/integration/test_sdd_init_real.py` 用真實官方工具驗證導入兩家後移除，專案回到導入前的檔案狀態

### Implementation for User Story 3

- [ ] T028 [P] [US3] 在 `claude/skills/sdd-init/scripts/sdd_init.py` 更新 `cmd_remove` 拒絕超出範圍紀錄的訊息，並修正移除流程中未涵蓋 `.agents/` 的部分（data-model.md「移除」）

**Checkpoint**: 三個 user story 皆可單獨驗收

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T029 [P] 在 `README.md` 的「在專案導入 Spec Kit」一節說明導入、更新與移除同時涵蓋 Claude 與 agy，不需要安裝 agy

---

## Dependencies & Execution Order

- **Foundational (Phase 2)**: T001 → T002 → T003 → T004 → T005；T006～T009 在 T001、T003 完成後同時執行。阻擋所有 user story。
- **US1 (Phase 3)**: 依賴 Phase 2。
- **US2 (Phase 4)**: 依賴 Phase 2（共用的檢查與還原在 `sdd_init.py`），不依賴 US1 的實作。
- **US3 (Phase 5)**: 依賴 Phase 2；與 US1 改同樣的檔案，排在 US1 之後。
- **Polish (Phase 6)**: 依賴各 user story 完成。
- T022 → T023（同一檔案）。

## Parallel Examples

- Phase 2：T006、T007、T008、T009
- US1：T010～T014 同時；完成後 T015，再 T016、T017 同時
- US2：T018～T021 同時；完成後 T022 → T023，再 T024、T025 同時
- US3：T026、T027 同時；T028

## Implementation Strategy

1. **MVP**: Phase 2 + US1，新導入的專案兩家都能用。
2. 加上 US2，現有只有 Claude 的專案可補上 agy。
3. 加上 US3 與 Polish。

三者都完成後才合併：只有 US1 時，現有專案無法補上 agy。

## Notes

- 完整驗證是 `uv run --with pytest pytest`（含需要網路的測試）。
- 需要維護者或 push 才能完成的項目：
  - push 後確認 `ubuntu-latest` 與 `windows-latest` 的 CI 都通過（FR-012；Windows 沒有在本機實測）。
  - 依 quickstart.md 第 5 節在有 agy 與帳號的機器確認 agy 列出全部 `speckit-*` skill。
  - 部署新版 skill 後，在本 repo 執行 `/sdd-update` 補上 `.agents/skills/speckit-*`（research.md R9），不手動建立。
