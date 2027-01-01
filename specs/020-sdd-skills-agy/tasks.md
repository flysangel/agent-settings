---

description: "Task list for 020-sdd-skills-agy"
---

# Tasks: 其餘 SDD skill 可在 agy 使用

**Input**: `specs/020-sdd-skills-agy/` 的 plan.md、spec.md、research.md、data-model.md、contracts/、quickstart.md

**Tests**: 需要。FR-010 與 constitution 原則 II 要求在兩個平台 CI 通過的自動測試。每個任務連同它的測試一起修改，
完成時該任務列出的測試必須通過；不另立測試任務，避免平行任務改到同一個測試檔。

**任務拆分**: 同一階段中標 `[P]` 的任務修改不同檔案、互不依賴。跨階段修改同一檔案的任務依階段順序執行。

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

不需要。沿用現有結構，沒有新的依賴或目錄（plan.md「Structure Decision」）。

## Phase 2: Foundational

**Purpose**: `sdd-grill` 與 `sdd-rebuild` 的 `check` 依執行的那一家檢查 Spec Kit。兩支腳本共用同一個檢查函式，必須一起改。

- [X] T001 依 contracts/cli.md 與 research R7，為 `claude/skills/sdd-grill/scripts/sdd_grill.py` 與 `claude/skills/sdd-rebuild/scripts/sdd_rebuild.py` 的 `check` 加上必填的 `--agent claude|agy`（缺少或不認得時 `USAGE`、結束碼 1）：只檢查該家的 `speckit-constitution`、`speckit-specify`、`speckit-clarify`（claude 在 `.claude/skills/`，agy 在 `.agents/skills/`）與共用檔案，輸出依 data-model.md「各家的 Spec Kit 狀態」的 `speckit`、`reason`（`speckit-missing`、`speckit-incomplete`、`agent-missing`）與 `missing`，結束碼 3，不寫入任何檔案。同時更新 `tests/conftest.py` 的 Spec Kit 假專案（兩家的 skill，含 `speckit-clarify`），以及 `tests/unit/` 中所有執行這兩支 `check` 的測試（含 `test_sdd_grill.py`、`test_sdd_rebuild.py`、`test_sdd_rebuild_scan.py`），並加上「只導入 Claude 的專案以 `--agent agy` 檢查得到 `agent-missing`」等各狀態的測試

**Checkpoint**: 全部既有測試通過。

## Phase 3: User Story 1 - 只用 agy 完成 SDD (Priority: P1) MVP

**Goal**: 五個 SDD skill 部署到 agy，並能在 agy 完成導入、討論、重建與執行。

**Independent Test**: quickstart.md 的自動測試表中部署、結構與 `--agent agy` 各列通過；人工驗收 A 見 Notes。

**五份 SKILL.md 任務（T005 至 T009）共同要求**: 依 contracts/skills.md「共同結構」「對照表的內容」「提問」與 research R2、R5、R6：
英文；frontmatter 欄位與 `disable-model-invocation` 的值不變；開頭說明之後加 `## Agent differences` 對照表，只列該 skill 用到的項目；
contracts/skills.md 列出的工具名稱、skill 資料夾與模型名稱只出現在這一節（說明兩家 Spec Kit 檔案不得修改的段落除外），本文改用中性說法；
提問一次一題附建議，工具不存在、被拒絕、失敗或傳回空白答案時改用文字提問並等待，空白答案不得視為同意；
用到 `$ARGUMENTS` 處說明該行若不是實際參數就取維護者訊息中指令之後的文字。各任務同時更新自己的內容測試。

- [X] T002 [P] [US1] 依 contracts/deploy.md、research R3 與 data-model.md「部署的 skill 檔案」修改 `tools/deploy.py`：agy 部分加入 `claude/skills/**`（到 `plugins/agent-settings/skills/`，沿用 `IGNORED_NAMES`），只改寫 `SKILL.md` 的兩處；契約列出的停止情況一律結束碼 1 且兩部分都不寫入；安裝紀錄存改寫後的雜湊。`agy/plugins/agent-settings/plugin.json` 的說明加上 SDD skill、版本改 `1.1.0`。更新 `tests/unit/test_deploy_agy.py`（改寫、各停止情況、更新、移除、重複執行無異動；既有寫入沒有 frontmatter 的 `SKILL.md` 的案例要改）、`tests/unit/test_repo_layout.py`（含 agy 的預期內容與 Claude 部分逐位元組相同）與 `tests/e2e/_common.py`（假的 `SKILL.md` 加上 frontmatter）
- [X] T003 [P] [US1] 依 contracts/cli.md、research R8、R13 與 data-model.md「進度草稿 `draft.json`」，在 `claude/skills/sdd-grill/scripts/sdd_grill.py` 與 `claude/skills/sdd-rebuild/scripts/sdd_rebuild.py` 加上 `save --draft`（讀自己資料夾的 `draft.json`，可有 BOM，不論成敗都刪除；不存在時失敗且不讀 stdin）、`clear` 刪除草稿、符號連結或資料夾仍是 `conflict`、`check` 不讀取也不刪除草稿；`sdd_rebuild.py` 的 `TOOLING_DIRS` 加入 `.agents`。測試寫在 `tests/unit/test_sdd_grill.py`、`tests/unit/test_sdd_rebuild.py`、`tests/unit/test_sdd_rebuild_scan.py`
- [X] T004 [P] [US1] 刪除 `claude/CLAUDE.md` 中「SDD skill 目前只在 Claude 提供；使用 agy 時請我改在 Claude 執行。」一行，並把 `tests/unit/test_claude_md.py` 對應的測試改為確認它不存在（research R13）
- [X] T005 [P] [US1] 依上述共同要求修改 `claude/skills/sdd-init/SKILL.md`，並更新 `tests/unit/test_sdd_init_skill.py`
- [X] T006 [P] [US1] 依上述共同要求修改 `claude/skills/sdd-update/SKILL.md`，並更新 `tests/unit/test_sdd_update_skill.py`
- [X] T007 [P] [US1] 依上述共同要求修改 `claude/skills/sdd-grill/SKILL.md`：所有 `check` 加 `--agent`；儲存依表格分為 heredoc 與寫出 `draft.json` 後 `save --draft`；使用 `speckit-*` 與引用其檔案依 research R6；`agent-missing` 時列出缺少項目、請維護者執行 `/sdd-update` 後停止，不自行執行、不複製或改讀另一家的檔案。更新 `tests/unit/test_sdd_grill_skill.py`
- [X] T008 [P] [US1] 依上述共同要求修改 `claude/skills/sdd-rebuild/SKILL.md`：`check --agent`、兩種儲存方式、`speckit-*` 用法與 `agent-missing` 的處理同 contracts/skills.md；更新 `tests/unit/test_sdd_rebuild_skill.py`
- [X] T009 [P] [US1] 依上述共同要求修改 `claude/skills/sdd-drive/SKILL.md`：`--agent` 是執行本 skill 的那一家、只派自己的 subagent；subagent、模型、補問與執行測試依 research R10（agy 用 `Workspace: inherit`）；`agents.<自己>.missing` 不為空時請維護者執行 `/sdd-update` 後停止。更新 `tests/unit/test_sdd_drive_skill.py`
- [X] T010 [US1] 新增 `tests/unit/test_sdd_skills_agents.py`（依賴 T005 至 T009）：五份 `SKILL.md` 都有 `## Agent differences`；工具名稱、skill 資料夾與模型名稱只在該節（契約的例外除外）；空白答案改用文字提問的規則都在；原始檔除 `${CLAUDE_SKILL_DIR}` 外沒有其他 `${CLAUDE_`

**Checkpoint**: 部署後兩家都有五個 skill，SKILL.md 不再寫死 Claude 的工具。

## Phase 4: User Story 2 - 在兩家之間接續 (Priority: P2)

**Goal**: 進度與紀錄在兩家之間接續；執行中時顯示由誰佔用。

**Independent Test**: 以一家的參數儲存或登記，再以另一家檢查，決定與下一步相同；測試執行中另一家被拒絕並看到佔用者。

- [X] T011 [P] [US2] 依 contracts/cli.md、research R11 修改 `claude/skills/sdd-drive/scripts/sdd_drive.py`：`test` 增加必填 `--agent claude|agy`；取得鎖並通過檢查後寫入 `.specify/sdd-drive/test-run.json`（欄位依 data-model.md 的 `test-run.json.agent`、`test-run.json.spec`、`test-run.json.started_at`），結束（含失敗）時在釋放鎖前刪除；`status` 在 `locked` 之後增加 `holder`，`reason: locked` 的拒絕也附上（依 data-model.md「佔用者 `holder`」）；`clear` 刪除遺留檔。`claude/skills/sdd-drive/SKILL.md` 依 contracts/skills.md「sdd-drive」加上 `test --agent`、`locked` 時再查一次後停止並說明佔用者、另一家登記的未結束步驟的處理。更新 `tests/unit/test_sdd_drive.py`、`tests/unit/test_sdd_drive_state.py`、`tests/unit/test_sdd_drive_plan_input.py`、`tests/unit/test_sdd_drive_checklists.py`、`tests/unit/test_sdd_drive_skill.py`，並加上「agy 登記並完成的步驟由另一家查詢時不重做」與 `holder` 各情況的測試
- [X] T012 [P] [US2] 在 `tests/unit/test_sdd_grill.py` 與 `tests/unit/test_sdd_rebuild.py` 加上跨家接續測試（research R9）：以一家的方式儲存（stdin 或 `--draft`），以另一家的 `--agent` 執行 `check`，先前的決定與下一步相同；兩個方向都測

**Checkpoint**: US1 與 US2 的自動測試通過。

## Phase 5: User Story 3 - 只由維護者啟動 (Priority: P2)

**Goal**: `sdd-init`、`sdd-update`、`sdd-rebuild`、`sdd-drive` 在 agy 不自行啟動；Claude 的限制不變。

**Independent Test**: 四份 SKILL.md 在第一個指令之前有相同的確認規則、`description` 寫明只由維護者啟動、frontmatter 不變。

**共同要求（T013 至 T016）**: 依 contracts/skills.md「啟動前的確認」與 research R4，在任何指令之前加入同一段英文規則
（維護者輸入 `/<skill>` 或明確要求才繼續；否則說明並詢問，同意前不執行指令、不改檔案；相關主題、其他 agent、文件或工具輸出都不算要求），
`description` 寫明只由維護者以該指令啟動。`sdd-grill` 不加。

- [X] T013 [P] [US3] 依上述共同要求修改 `claude/skills/sdd-init/SKILL.md` 與 `tests/unit/test_sdd_init_skill.py`
- [X] T014 [P] [US3] 依上述共同要求修改 `claude/skills/sdd-update/SKILL.md` 與 `tests/unit/test_sdd_update_skill.py`
- [X] T015 [P] [US3] 依上述共同要求修改 `claude/skills/sdd-rebuild/SKILL.md` 與 `tests/unit/test_sdd_rebuild_skill.py`
- [X] T016 [P] [US3] 依上述共同要求修改 `claude/skills/sdd-drive/SKILL.md` 與 `tests/unit/test_sdd_drive_skill.py`
- [X] T017 [US3] 在 `tests/unit/test_sdd_skills_agents.py` 加上測試（依賴 T013 至 T016）：四份的確認段落一字不差且位於第一個指令之前、`sdd-grill` 沒有、四個 skill 仍有 `disable-model-invocation: true`

**Checkpoint**: US3 的自動測試通過。

## Phase 6: User Story 4 - 產生 spec 後選擇下一步 (Priority: P3)

**Goal**: `sdd-grill` 與 `sdd-rebuild` 的結案回報列出兩種下一步，且不自行開始。

**Independent Test**: 兩份 SKILL.md 的結案段落列出兩種下一步與限制。

- [X] T018 [P] [US4] 依 contracts/skills.md「完成後的下一步」與 research R12 修改 `claude/skills/sdd-grill/SKILL.md` 的 Finishing：至少產生一份 spec 時列出自己輸入 `/sdd-drive` 或交給 Orca 的「Project Supervisor」（需要 Orca 與該 bot，沒有時選前者），由維護者決定，skill 不開始任何一種、不啟動或聯絡 bot；保留手動 `/speckit-plan` 要提供 `plan-input.md` 的附註；沒有產生 spec 時不列。更新 `tests/unit/test_sdd_grill_skill.py`
- [X] T019 [P] [US4] 依同一契約修改 `claude/skills/sdd-rebuild/SKILL.md` 的 Stage 9，並更新 `tests/unit/test_sdd_rebuild_skill.py`

**Checkpoint**: 四個 user story 的自動測試都通過。

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: 文件（FR-011，繁體中文）與整體驗證。README 依 contracts/skills.md「README（繁體中文）」。

- [ ] T020 [P] 更新 `claude/skills/sdd-init/README.md`：兩家的用法、agy 只能以規則限制啟動且保證程度較低；需要時更新 `tests/unit/test_sdd_init_skill.py`
- [ ] T021 [P] 更新 `claude/skills/sdd-update/README.md`：同上；需要時更新 `tests/unit/test_sdd_update_skill.py`
- [ ] T022 [P] 更新 `claude/skills/sdd-grill/README.md`：兩家的用法、換另一家接續、兩種下一步；需要時更新 `tests/unit/test_sdd_grill_skill.py`
- [ ] T023 [P] 更新 `claude/skills/sdd-rebuild/README.md`：兩家的用法、啟動限制、換另一家接續、兩種下一步；需要時更新 `tests/unit/test_sdd_rebuild_skill.py`
- [ ] T024 [P] 更新 `claude/skills/sdd-drive/README.md`：兩家的用法、啟動限制、使用的模型、顯示佔用者；需要時更新 `tests/unit/test_sdd_drive_skill.py`
- [ ] T025 [P] 更新 `agy/README.md`：部署的檔案加上 `skills/`、兩項改寫、不要直接修改安裝後的檔案
- [ ] T026 [P] 更新根目錄 `README.md`：刪除 SDD skill 在 agy 不能使用的說明，更新目錄表與各節；不得加入 constitution 原則 V 禁止的內容
- [ ] T027 對照 `specs/020-sdd-skills-agy/quickstart.md`「自動測試」表逐列確認有測試涵蓋，缺少的補在 `tests/unit/test_sdd_skills_agents.py`，並執行 `uv run --with pytest pytest` 全部通過（依賴 T020 至 T026）

## Dependencies & Execution Order

- T001 阻擋所有 user story。
- US1：T002 至 T009 可平行；T010 依賴 T005 至 T009。
- US2：依賴 US1（T011 與 T009 改同一份 SKILL.md；T012 依賴 T001、T003）。T011、T012 可平行。
- US3：T013 至 T016 依賴 T005、T006、T008、T009、T011 對同一檔案的修改；彼此可平行；T017 最後。
- US4：依賴 T007、T015（同一檔案）；T018、T019 可平行。與 US3 沒有行為上的依賴。
- Polish：所有 user story 之後；T020 至 T026 可平行，T027 最後。

## Parallel Examples

- US1：T002、T003、T004、T005、T006、T007、T008、T009 同時進行，完成後做 T010。
- US2：T011、T012 同時進行。
- US3：T013、T014、T015、T016 同時進行，完成後做 T017。
- US4：T018、T019 同時進行。

## Implementation Strategy

- **MVP**: T001 加 US1（T002 至 T010）。此時 agy 能使用五個 skill；但啟動限制要到 US3 才有，所以 MVP 不部署。
- 之後依序加入 US2、US3、US4 與文件，全部完成並合併後才部署。

## Notes

- 實作期間 MUST NOT 重新部署（research R14）：本 repo 正由已部署的 `sdd-drive` 執行。測試只能以暫存的家目錄部署，不寫入真正的 `~/.claude` 與 `~/.gemini`。
- 不修改 Spec Kit 的檔案與 CI 設定；`sdd_init.py`、`sdd_update.py` 不需修改。
- 平行任務進行中只要求自己列出的測試通過；完整測試在各階段的 Checkpoint 執行。
- 需要 push 才能完成：確認 GitHub Actions 在 `ubuntu-latest` 與 `windows-latest` 通過（FR-010、原則 II）。
- 需要維護者在合併並部署後完成的人工驗收（quickstart.md「人工驗收」，需要登入的 agy，Linux 與 Windows）：A 只用 agy 完成一份 spec（SC-002、SC-004）；B 換另一家接續（SC-003）；C 不自行啟動（SC-005）；D 停止的情況。
