---

description: "Task list for 014-tech-placement"
---

# Tasks: 技術限制放到正確的文件

**Input**: `specs/014-tech-placement/` 的 plan.md、spec.md、research.md、data-model.md、contracts/、quickstart.md

**Prerequisites**: 已完成 plan

**Tests**: 需要（FR-019、constitution 原則 II）。腳本與它的測試放在同一項任務，讓每項任務完成時 `uv run --with pytest pytest` 都通過。

**Organization**: 依 user story 分組。沒有 Setup 階段：沿用現有的專案結構、依賴與 CI，沒有要初始化的檔案。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 修改的檔案與同一批的其他任務不同，且彼此沒有依賴，可以同時執行
- **[Story]**: 對應 spec.md 的 user story
- 欄位規則一律以 [data-model.md](./data-model.md) 為準，任務中以「節號 + 欄位」引用

---

## Phase 2: Foundational（阻擋所有 user story）

**Purpose**: 三支腳本共用的 `plan-input.md` 格式函式（research.md R3）

- [X] T001 在 `home/skills/sdd-grill/scripts/sdd_grill.py` 新增供三支腳本使用的函式，並在新檔 `tests/unit/test_sdd_plan_input.py` 測試：依 [contracts/plan-input.md](./contracts/plan-input.md) 產生與解析文字；讀取某個 spec 資料夾的項目或問題（data-model.md §2 的問題代碼）；計算 data-model.md §2 的項目雜湊；比對一組 spec 與預期項目並回傳 [contracts/cli.md](./contracts/cli.md) `verify` 的 `plan-input` failures；先檢查全部檔案再寫入、回傳 `written`／`unchanged`／`conflicts` 的寫檔函式（cli.md `plan-input` 的表格，T003 與 T011 共用，理由：兩個指令的行為相同）。疑似機密的測試字串在執行時組成

**Checkpoint**: 格式函式可用；US1、US2、US3 的腳本工作可以開始

---

## Phase 3: User Story 1 - 說出的技術內容放到正確的文件 (Priority: P1) 🎯 MVP

**Goal**: `/sdd-grill` 把技術內容分類，整個專案的限制進 constitution，其餘存成 `plan-input.md`

**Independent Test**: 一次討論中的一項整個專案限制、一項單一功能限制與一項偏好都在正確位置，新 spec 沒有提到它們（quickstart.md 情境 1）

- [X] T002 [P] [US1] 在 `home/skills/sdd-grill/scripts/sdd_grill.py` 把進度升為 schema 2、以 `technical` 取代 `for_plan`，實作 data-model.md §1 的 `technical[].item`、`technical[].constraint`、`technical[].scope`、`technical[].principle`、`technical[].features`，以及 §1 的 confirmed 條件與同一功能內不得重複的規則（research.md R4、R5；cli.md `save`、`check`）；更新 `tests/unit/test_sdd_grill.py` 的進度 helper 與案例
- [X] T003 [US1] 在 `home/skills/sdd-grill/scripts/sdd_grill.py` 新增 `plan-input` 指令，並讓 `verify`、`focus` 檢查 `plan-input.md`、`specs[]` 輸出 `plan_input`（cli.md `sdd_grill.py`）；`sdd_rebuild.py` 以自己組的結構呼叫 `verify_generated`，該函式 MUST NOT 因此要求 `technical`；在 `tests/unit/test_sdd_grill.py` 加測試
- [X] T004 [P] [US1] 依 [contracts/skill.md](./contracts/skill.md)「sdd-grill SKILL.md」第 1–9 點修改 `home/skills/sdd-grill/SKILL.md`（英文；進度欄位表照 data-model.md §1 的 `technical[].item`、`technical[].constraint`、`technical[].scope`、`technical[].principle`、`technical[].features`），並在 `tests/unit/test_sdd_grill_skill.py` 更新與新增內容檢查
- [X] T005 [P] [US1] 更新 `home/skills/sdd-grill/README.md`（繁體中文）：技術內容的去處、`plan-input.md` 的格式與修改方式、更新前進行中的進度不能接續（contracts/skill.md「README」）

**Checkpoint**: `/sdd-grill` 可獨立驗收

---

## Phase 4: User Story 2 - plan 依照保存的技術內容產生 (Priority: P1)

**Goal**: `/sdd-drive` 把 `plan-input.md` 交給 plan，限制做不到時停止，之後的修改不會被默默略過

**Independent Test**: 以手寫的 `plan-input.md` 即可測試，不需要 US1 的 `/sdd-grill`（quickstart.md 情境 2–4、6）

- [X] T006 [P] [US2] 在 `home/skills/sdd-drive/scripts/sdd_drive.py` 讓有項目的 spec 的 plan work brief 增加 contracts/skill.md「work brief」一節、`plan-input.md` 列入受保護檔案且各階段加上不得修改、`run`／`watch` 的 `attempts[]` 新增 `plan_input`（research.md R6、R7；cli.md）；沒有該檔時 brief 與現在逐字相同。在新檔 `tests/unit/test_sdd_drive_plan_input.py` 測試，需要時修改 `tests/unit/fixtures/sdd_drive/fake_claude.py`，受影響的既有案例改在 `tests/unit/test_sdd_drive.py`
- [X] T007 [US2] 在 `home/skills/sdd-drive/scripts/sdd_drive.py` 新增套用紀錄 `.specify/sdd-drive/plan-inputs.json`：data-model.md §3 的 `specs` 鍵、`applied`、`kept`，持有 lock 才寫入；plan 回報完成且 plan.md 已填寫時記錄 `applied`（research.md R10）；第一次寫入時記下基準 spec 的現有項目；無法讀取時回 `state-unreadable`；`clear` 保留可讀取的紀錄檔（cli.md「其他」）。測試加在 `tests/unit/test_sdd_drive_plan_input.py`，自己的檔案清單改在 `tests/unit/test_sdd_drive.py`
- [X] T008 [US2] 在 `home/skills/sdd-drive/scripts/sdd_drive.py` 實作停止與選擇：`status` 的 `plan_inputs` 與 `next.action: plan-input`（含順序與 `leftovers`）、`run`／`test` 回 `not-next`、新指令 `keep-plan --spec <dir>`（data-model.md §3 `kept`）、中斷的 plan 仍為 `resume`、自動接續前的 `skipped-changed`（cli.md `status`、`keep-plan`；research.md R8–R11）。測試加在 `tests/unit/test_sdd_drive_plan_input.py`，`status` 的既有案例改在 `tests/unit/test_sdd_drive.py`
- [X] T009 [P] [US2] 依 contracts/skill.md「sdd-drive SKILL.md」第 1–6 點修改 `home/skills/sdd-drive/SKILL.md`（英文），並在 `tests/unit/test_sdd_drive_skill.py` 加內容檢查
- [X] T010 [P] [US2] 更新 `home/skills/sdd-drive/README.md`（繁體中文）：技術內容的去處、`plan-input.md` 的格式與修改方式、停止時的兩個選擇、`keep-plan` 與 `plan-inputs.json`（contracts/skill.md「README」）

**Checkpoint**: 有 `plan-input.md` 的 spec 可由 `/sdd-drive` 正確處理

---

## Phase 5: User Story 3 - 重生舊專案時決定技術內容的去留 (Priority: P2)

**Goal**: `/sdd-rebuild` 列出舊 spec 的技術內容，由維護者決定是否沿用

**Independent Test**: 舊 spec 含兩項技術內容，沿用一項、不沿用一項（quickstart.md 情境 5）

- [X] T011 [P] [US3] 在 `home/skills/sdd-rebuild/scripts/sdd_rebuild.py` 把進度升為 schema 3，實作 data-model.md §4 的 `technical[].id`、`technical[].item`、`technical[].constraint`、`technical[].scope`、`technical[].sources`、`technical[].decision`、`technical[].principle`、`technical[].features` 與 §4 表格下的全部規則；把舊的 `specs/<name>/plan-input.md` 當作種類 `plan-input` 的文件讀取（不受排除規則影響）；`preview` 的錯誤與摘要、`save` 的 `frozen`、`plan-input` 指令、`verify`／`focus` 的檢查（重用 T001 的函式；cli.md `sdd_rebuild.py`、research.md R12）。舊的 `plan-input.md` 遮蔽後無法判讀時視為含有項目、MUST 列在某個 `sources`，理由：無法確認沒有技術內容時不可默默略過（SC-006）。同步把 `tests/conftest.py` 的 `keep_all_progress` 改為 schema 3，並更新 `tests/unit/test_sdd_rebuild.py`、`tests/unit/test_sdd_rebuild_scan.py`
- [X] T012 [P] [US3] 依 contracts/skill.md「sdd-rebuild SKILL.md」第 1–7 點修改 `home/skills/sdd-rebuild/SKILL.md`（英文；進度欄位照 data-model.md §4 的 `technical[].id`、`technical[].item`、`technical[].constraint`、`technical[].scope`、`technical[].sources`、`technical[].decision`、`technical[].principle`、`technical[].features`），並在 `tests/unit/test_sdd_rebuild_skill.py` 更新與新增內容檢查
- [X] T013 [P] [US3] 更新 `home/skills/sdd-rebuild/README.md`（繁體中文）：技術內容的去留與去處、`plan-input.md` 的格式與修改方式、更新前進行中的進度不能接續（contracts/skill.md「README」）

**Checkpoint**: 三個 user story 都可獨立運作

---

## Phase 6: Polish

- [X] T014 [P] 在根目錄 `README.md` 三個 skill 的段落各補一句技術內容的去處（contracts/skill.md「README」）

---

## Dependencies & Execution Order

- **T001** 先完成，其他腳本任務都依賴它（plan.md「實作順序的限制」）。
- **US1**: T002 → T003（同一個檔案）。T004、T005 與它們互不相依。
- **US2**: T006 → T007 → T008（同一支腳本與測試檔）。T009、T010 與它們互不相依。只依賴 T001。
- **US3**: T011、T012、T013 互不相依。只依賴 T001。
- **T014** 在三個 story 完成後。
- SKILL.md 與 README 任務的依據是 contracts/，不需等腳本完成；同一個 story 的腳本與 SKILL.md 要在同一個階段完成。
- 每項任務提交前執行 `uv run --with pytest pytest`。`FR-018`：任何任務都不修改既有的 spec 與 Spec Kit 的檔案。

## Parallel Examples

```text
# T001 完成後，各 story 的第一批可以同時執行
T002, T004, T005          # US1
T006, T009, T010          # US2
T011, T012, T013          # US3
# 之後依序：T003；T007 → T008；最後 T014
```

## Implementation Strategy

- **MVP**: T001–T005（US1）。US1 與 US2 同為 P1，只有 US1 時技術內容有保存但還沒交給 plan，所以兩者都完成才適合部署。
- **Incremental**: T001 → US1 → US2 → US3 → T014。
- 部署前先完成或放棄進行中的 `/sdd-grill`、`/sdd-rebuild` 討論（research.md R5）。

## Notes

以下需要維護者或 push，不是實作任務：

- 部署本分支的 skill 後，依 [quickstart.md](./quickstart.md) 情境 1–5 人工驗收對話行為（情境 6 另有自動測試）。
- push 後確認 CI 在 Linux 與 Windows 都通過（FR-019）。
- 部署前確認沒有進行中的討論進度。

---

## Phase 7: Convergence

- [X] T015 讓既有基準的 spec 在紀錄建立之後修改或新增 `plan-input.md` 項目時也會停止 per FR-013、US2/AC3、SC-005 (partial)。現況：`home/skills/sdd-drive/scripts/sdd_drive.py` 的 `Context.unapplied` 在 `plan-inputs.json` 不存在時，把基準 spec 目前的項目一律視為已套用，`new_plan_inputs` 第一次寫檔時也記下當時的項目；所以 `state.json` 已存在、之後才為基準 spec 新增限制時，`status` 的 `plan_inputs` 為空而流程繼續，新的限制被默默略過。修正：`state.json` 第一次寫入（基準固定）時，若基準 spec 有項目就同時寫入 `plan-inputs.json`；`state.json` 已存在而 `plan-inputs.json` 不存在時，不再把目前的項目視為已套用；`state.json` 還不存在時維持現有例外。基準 spec 都沒有項目時仍不建立該檔（FR-015、quickstart.md 情境 6）。在 `tests/unit/test_sdd_drive_plan_input.py` 測試「原本沒有項目後新增」與「原本有項目後修改」兩種情況，並同步更新 `specs/014-tech-placement/research.md` R8 與 `specs/014-tech-placement/data-model.md` §3 的例外說明
