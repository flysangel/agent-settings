---

description: "Task list for 015-document-checks"
---

# Tasks: 補齊 Spec Kit 對產生文件的檢查

**Input**: Design documents from `specs/015-document-checks/`

**Prerequisites**: plan.md、spec.md、research.md、data-model.md、contracts/cli.md、contracts/skill.md、quickstart.md

**Tests**: FR-013 要求自動測試。每個任務同時包含實作與對應測試（先寫測試、確認失敗，再實作），任務完成時
`uv run --with pytest pytest` 全部通過，不留下失敗的中間狀態。

**Organization**: 依 user story 分 phase。改同一個檔案的任務依序執行。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可與同一 phase 的其他 [P] 任務同時執行（改不同檔案、互不相依）

## Phase 1: Setup

沒有任務：不新增 skill、相依套件或設定（plan.md Technical Context）。

---

## Phase 2: Foundational

**Purpose**: 另外兩支腳本都依賴的共用函式（plan.md 實作順序的限制第 1 點）

- [X] T001 在 `home/skills/sdd-grill/scripts/sdd_grill.py` 新增 `checklist_items(text)`、`has_sync_report(text)`、`quality_of(root, spec_dir)`（contracts/cli.md「共用函式」；規則依 data-model.md 第 2、3、5 節，欄位 `quality.total`、`quality.open`；讀檔沿用 `normalize_newlines`，像機密的項目文字以固定文字取代），並新增 `tests/unit/test_sdd_checklists.py`：`[ ]`／`[x]`／`[X]` 與行首縮排、非項目行、CRLF、兩種同步報告判斷條件（含翻譯後只剩版本變更行、`->` 與 `v` 前綴）、一般開頭註解與內文註解不誤判、`requirements.md` 不存在或不可讀時 `quality_of` 回傳 null、機密過濾

**Checkpoint**: 共用函式可供使用

---

## Phase 3: User Story 1 - 產生的 constitution 符合 Spec Kit 的要求 (Priority: P1) 🎯 MVP

**Goal**: 缺少的治理條文以建議值列在確認摘要，確認後寫入；同步報告在回報中呈現且不提交

**Independent Test**: quickstart.md 情境 1；自動測試為 `verify` 的 `sync-report`、`sdd_rebuild.py` 的建議治理條文與 SKILL.md 內容檢查

- [X] T002 [US1] 在 `home/skills/sdd-grill/scripts/sdd_grill.py` 的 `verify_generated` 新增 check `sync-report`（contracts/cli.md「sdd_grill.py › verify」：僅 `create`／`amend` 且沒有 `constitution-not-written`，排在其後，`detail` 不含報告內容），並在 `tests/unit/test_sdd_grill.py` 測試 `create`、`amend`、`keep`、未寫入、移除後通過，以及 `focus` 同樣失敗且不改 `.specify/feature.json`
- [X] T003 [US1] 在 `home/skills/sdd-rebuild/scripts/sdd_rebuild.py` 支援沒有來源的建議治理條文（data-model.md 第 1 節，欄位 `target.governance.from`、`target.governance.changes`；research.md R4）：`deciding` 允許 `from` 為空且 `changes` 不為空；第一次確認的 `save` 只接受前一次進度已有的相同項目（`invalid`、`path: target.governance[i].from`）；確認後維持只能附加；`preview` 輸出 `summary.suggested_governance`（`[{"id","title","changes"}]`）；`constitution.action` 為 `keep`／`none` 時 `preview` 與確認以 check `suggested-governance` 拒絕。在 `tests/unit/test_sdd_rebuild.py` 測試上述各項、進度 schema 不變，以及 `verify` 沿用 `sync-report`（`action: none` 時不檢查）
- [ ] T004 [P] [US1] 修改 `home/skills/sdd-grill/SKILL.md`（contracts/skill.md「治理條文」1–6、「同步報告」1–4 中屬於 sdd-grill 的部分；含刪除原本保留同步報告的指示；research.md R1–R3、R10；`constitution.governance` 依 data-model.md 第 1 節存入）與 `home/skills/sdd-grill/README.md`（繁體中文：建議治理條文、同步報告），並在 `tests/unit/test_sdd_grill_skill.py` 增加內容檢查
- [ ] T005 [P] [US1] 修改 `home/skills/sdd-rebuild/SKILL.md`（contracts/skill.md「治理條文」1–6、「同步報告」1–4 中屬於 sdd-rebuild 的部分，含手動修改規則加上移除同步報告；確認前存入 `target.governance`，摘要依 `summary.suggested_governance` 呈現）與 `home/skills/sdd-rebuild/README.md`（繁體中文，同上兩項），並在 `tests/unit/test_sdd_rebuild_skill.py` 增加內容檢查

**Checkpoint**: US1 可獨立驗收

---

## Phase 4: User Story 2 - 未完成的 checklist 會擋下實作 (Priority: P2)

**Goal**: `/sdd-drive` 在實作前因未完成的 checklist 停止，由維護者決定

**Independent Test**: quickstart.md 情境 2；自動測試以暫存專案與 `tests/unit/fixtures/sdd_drive/fake_claude.py` 驗證

- [ ] T006 [US2] 在 `home/skills/sdd-drive/scripts/sdd_drive.py` 實作檢查（contracts/cli.md「status」「run」；research.md R5、R6、R9；欄位依 data-model.md 第 3 節 `checklist.path`、`checklist.total`、`checklist.open`，解析用 T001 的 `checklist_items`，含子資料夾，路徑經既有機密過濾）：`NEXT_KEYS` 加入 `checklists`；`run` 新增 `--ignore-checklists`（含 `USAGE` 與 `MESSAGES`），沒有旗標時以 `checklists-open` 拒絕，順序在 `running`、`pending-finalize`、`not-next`、`dirty` 之後、切換分支之前。新增 `tests/unit/test_sdd_drive_checklists.py`：`status` 各情況（非 implement 為 null、全部勾選或沒有資料夾為 `[]`、不可讀為 `open: null`）、拒絕時不建立紀錄／分支／檔案且失敗次數不變、有旗標時開始、勾選後開始；調整 `tests/unit/test_sdd_drive.py` 中受 `NEXT_KEYS` 影響的既有測試
- [ ] T007 [US2] 在 `home/skills/sdd-drive/scripts/sdd_drive.py` 讓 `protected_hashes` 納入每份 spec 的 `checklists/` 內所有檔案，並依 contracts/skill.md「work brief」修改 brief（所有階段禁止修改 checklist；implement 階段說明維護者已決定，`speckit-implement` 詢問時視為 yes；research.md R7、R8）。在 `tests/unit/test_sdd_drive_checklists.py` 測試：子 session 改動 checklist 得到 `protected-changed`、各階段 brief 內容、用量上限後的自動接續在 checklist 未完成時不重新停止
- [ ] T008 [US2] 修改 `home/skills/sdd-drive/SKILL.md`（contracts/skill.md「sdd-drive SKILL.md」1–7）與 `home/skills/sdd-drive/README.md`（繁體中文：實作前停止、兩個選擇、仍要繼續只有一次有效、自動接續不重新停止），並在 `tests/unit/test_sdd_drive_skill.py` 增加內容檢查

**Checkpoint**: US2 可獨立驗收，不依賴 US1 的改動

---

## Phase 5: User Story 3 - 品質檢查與最後的 spec 一致 (Priority: P3)

**Goal**: skill 修改過 spec 後重新執行品質檢查，回報取自 `verify`

**Independent Test**: quickstart.md 情境 3；自動測試為 `verify` 的 `specs[].quality` 與 SKILL.md 內容檢查

- [ ] T009 [P] [US3] 在 `home/skills/sdd-grill/scripts/sdd_grill.py` 的 `verify_generated` 讓 `specs[]` 加上 `quality`（用 `quality_of`；data-model.md 第 5 節 `quality.total`、`quality.open`；不影響 `ok`），並在 `tests/unit/test_sdd_grill.py` 測試全部通過、有未通過項目、檔案不存在為 null
- [ ] T010 [P] [US3] 在 `home/skills/sdd-rebuild/scripts/sdd_rebuild.py` 的 `verify_documents` 讓 `specs[]` 加上 `quality`（用 T001 的 `G().quality_of`；對應既有 spec 的項目為 null；data-model.md 第 5 節 `quality.total`、`quality.open`），並在 `tests/unit/test_sdd_rebuild.py` 測試
- [ ] T011 [P] [US3] 修改 `home/skills/sdd-grill/SKILL.md`（contracts/skill.md「品質檢查」1–4；research.md R11、R12，含中斷後接續的例外）與 `home/skills/sdd-grill/README.md`（繁體中文：修改 spec 後重新檢查品質），並在 `tests/unit/test_sdd_grill_skill.py` 增加內容檢查
- [ ] T012 [P] [US3] 修改 `home/skills/sdd-rebuild/SKILL.md`（contracts/skill.md「品質檢查」1、3–5；完成後才存 `reviewed`，手動修改規則加上切換品質檢查標記）與 `home/skills/sdd-rebuild/README.md`（繁體中文），並在 `tests/unit/test_sdd_rebuild_skill.py` 增加內容檢查

**Checkpoint**: 三個 story 都完成

---

## Phase 6: Polish

- [ ] T013 在根目錄 `README.md` 的 sdd-grill、sdd-rebuild、sdd-drive 段落各補一句本功能說明（contracts/skill.md「README」），之後執行 `uv run --with pytest pytest` 確認全部通過，且 `git diff main --stat` 沒有 `.specify/`、`speckit-*` skill 或其他 spec 的改動（FR-012）

---

## Dependencies & Execution Order

- **Phase 2** (T001) 先於所有 story。
- **US1**: T002 → T003（T003 的測試需要 `sync-report`）；T004 在 T002 後、T005 在 T003 後，兩者可平行。
- **US2**: T006 → T007 → T008。只依賴 T001。
- **US3**: T009、T010 依賴 T001 且改不同檔案；T011、T012 在腳本之後。T009–T012 依賴 US1 改過的同一批檔案，排在 US1 之後。T011、T012 使用的欄位已由 contracts 固定，但 plan.md 要求腳本先於它的 SKILL.md，所以 T011 依賴 T009、T012 依賴 T010。
- **Polish**: T013 在全部完成後。

## Parallel Opportunities

```text
US1: T004 + T005
US3: T009 + T010，完成後 T011 + T012
```

US2 的任務依序執行（同一支腳本，且腳本先於 SKILL.md）。

## Implementation Strategy

- **MVP**: T001 + US1（T002–T005）。
- 之後依序加入 US2、US3，每個 checkpoint 可獨立驗收。

## Notes

以下需要維護者或 push，不是任務：

- 依 quickstart.md 情境 1–3 人工驗收（需先用部署工具部署這個分支的 skill，在新的暫存專案執行）。
- push 後確認 CI 在 Linux 與 Windows 都通過（FR-013、constitution 原則 II）。
