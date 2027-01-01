---
description: "Task list for 017-agy-settings"
---

# Tasks: agy 的全域設定與部署

**Input**: `specs/017-agy-settings/` 的 plan.md、spec.md、research.md、data-model.md、contracts/cli.md、contracts/push-guard.md、quickstart.md

**Tests**: 需要。FR-011 要求兩個平台的 CI 都有通過的自動測試。

**Organization**: 依 user story 分階段。測試共用的假 agy 與受控 `PATH` 是 US1、US3 的前提，放在 Foundational。
US2 只新增 plugin 內的檔案與其測試，部署工具會自動帶上，不需要修改 `tools/deploy.py`。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 與同一組相鄰的 [P] 任務改不同的檔案、彼此沒有相依，可以同時執行
- **[Story]**: US1（偏好與安裝）、US2（攔截 push）、US3（更新、衝突與移除）

## 本文件的決定

- `deploy.main(argv, source, target)` 的參數不變；agy 的來源由 `source.parent / "agy" / "plugins"` 推得，
  目標由 `target.parent / ".gemini" / "config"` 推得。理由：既有測試與呼叫方式不必修改，暫存家目錄也不會碰到真的 `~/.gemini`。
- 測試預設「沒有 agy」，需要時才加入假的 agy。理由：結果不受執行測試的機器影響（research R10）；
  因此既有比對完整輸出的斷言要加上 `skipped` 行（contracts/cli.md）。

## Phase 1: Setup

沒有需要的工作：沿用既有的專案結構、測試指令與 CI（plan.md Technical Context）。

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 讓測試能決定「有沒有 agy」，並有 agy 的暫存來源與目標。

- [X] T001 在 `tests/conftest.py` 新增受控 `PATH` 與假 agy 的輔助函式（research R10）：從原 `PATH` 去掉含 `agy` 指令的資料夾，若因此找不到 `git`、`uv` 或 `bash`，讓它們仍可使用；假 agy 在 POSIX 是可執行的 `agy`，在 Windows 是 `agy.cmd`。`env` fixture 預設套用沒有 agy 的 `PATH`；`Env` 加上啟用假 agy 的方法、agy 來源 `tmp_path / "repo" / "agy" / "plugins"`（寫入小型的 `agent-settings/plugin.json`、`hooks.json`、`hooks/block_push.py`）、agy 目標 `home / ".gemini" / "config"` 與其安裝紀錄路徑
- [X] T002 在 `tests/e2e/_common.py` 讓 `make_source_repo` 一併放入 repo 的 `agy/`（忽略 `__pycache__`；此時 `agy/plugins/` 尚未齊全也能通過），`commit_change` 可修改 `claude/` 的檔案；`base_env` 改用 T001 的受控 `PATH`，預設沒有 agy，可用參數加入假 agy（依賴 T001）

**Checkpoint**: `uv run --with pytest pytest` 通過，行為不變。

---

## Phase 3: User Story 1 - agy 套用相同的個人偏好 (Priority: P1) 🎯 MVP

**Goal**: 同一個安裝指令把共用偏好部署到 agy 的 plugin，不動 agy 既有的全域檔案；沒有 agy 時略過。

**Independent Test**: 在有假 agy 的暫存家目錄安裝，`~/.gemini/config/plugins/agent-settings/rules/AGENTS.md`
與 `claude/CLAUDE.md` 逐位元組相同，預先放入的 agy 全域檔案沒有改變。

### Tests for User Story 1

先寫測試，實作前應失敗。

- [X] T003 [P] [US1] 新增 `tests/unit/test_deploy_agy.py` 的安裝與更新測試（contracts/cli.md「輸出」、data-model.md「agy 部分的狀態」）：有 agy 時兩部分都部署且 `rules/AGENTS.md` 與共用偏好相同；agy 的檔案在輸出中有 `~/.gemini/config/` 前綴、摘要一行合計兩部分；修改共用偏好後更新兩部分；重複執行為 `Already up to date.` 且沒有異動；既有的 `hooks.json`、`AGENTS.md`、`config.json`、`GEMINI.md` 與其他 plugin 在安裝與更新後相同；沒有 agy 時輸出 `skipped` 行、Claude 照常、結束碼 0，之後有 agy 再執行會補上；先前部署過但現在沒有 agy 時略過且不刪檔；agy 的紀錄為 `applying` 時再執行會完成；agy 來源內有 `agent-settings/rules/AGENTS.md` 時結束碼 1 且不寫入
- [X] T004 [P] [US1] 新增 `tests/unit/test_agy_plugin.py` 的 plugin 檔案測試（research R1、R2）：`agy/plugins/agent-settings/plugin.json` 是有 `name`（`agent-settings`）、`version`、`description` 的 JSON；repo 內沒有 `agy/plugins/agent-settings/rules/AGENTS.md`；`claude/CLAUDE.md` 小於 24,000 bytes 且沒有 `@[label](path)` 語法
- [X] T005 [P] [US1] 在 `tests/unit/test_claude_md.py` 新增兩家差異的標示測試（research R2）：提問工具同時寫出「Claude：`AskUserQuestion`」與「agy：`ask_question`」；「規格驅動開發」的前言含「SDD skill 目前只在 Claude 提供」；段落與規則數的既有斷言不變

### Implementation for User Story 1

- [X] T006 [P] [US1] 修改 `claude/CLAUDE.md`（research R2）：提到提問工具的地方寫成「Claude：`AskUserQuestion`；agy：`ask_question`」，「規格驅動開發」的前言加上「SDD skill 目前只在 Claude 提供；使用 agy 時請我改在 Claude 執行」；維持三個段落、每段規則數與每條的「預期：」
- [X] T007 [P] [US1] 新增 `agy/plugins/agent-settings/plugin.json`：`name` 為 `agent-settings`，加上 `version` 與 `description`（data-model.md「部署到 agy 的檔案」）
- [X] T008 [US1] 修改 `tools/deploy.py`，改為處理多個部分（research R3、R8、R9，data-model.md「部分（part）」「執行順序」）：一個部分依 `data-model.md` 的 `部分.來源`、`部分.目標資料夾`、`部分.安裝紀錄`、`部分.輸出的路徑前綴`、`部分.啟用條件`、`部分.舊名稱的遷移` 定義；agy 的來源與目標依本文件「本文件的決定」推得，規則檔由 `source / "CLAUDE.md"` 對應到 `plugins/agent-settings/rules/AGENTS.md`，兩個來源指向同一目標時以 `DeployError` 停止。安裝與更新先規劃所有啟用的部分，再處理衝突（兩部分一起列出、數量合計、結束碼 2、不寫入），然後遷移，依序套用 Claude、agy；摘要合併兩部分且只有一行；沒有 `agy` 時在摘要前輸出 contracts/cli.md 的 `skipped` 行；更新 docstring
- [X] T009 [P] [US1] 在 `tests/unit/test_deploy.py` 讓既有斷言配合沒有 agy 時多出的 `skipped` 行（只改比對輸出的斷言，不放寬其他檢查）
- [X] T010 [P] [US1] 在 `tests/unit/test_repo_layout.py` 更新：沒有 agy 時只安裝 `claude/`；新增以 repo 實際來源、啟用假 agy 安裝的測試，`~/.gemini/config/plugins/agent-settings/` 內是 `agy/plugins/agent-settings/` 的檔案加上與 `claude/CLAUDE.md` 相同的 `rules/AGENTS.md`，不含 `agy/README.md` 與 `orca/`
- [X] T011 [P] [US1] 在 `tests/e2e/test_setup_sh.py` 讓既有斷言配合 `skipped` 行，並新增啟用假 agy 的安裝與更新測試：兩部分都部署，修改共用偏好後兩部分都更新
- [X] T012 [P] [US1] 在 `tests/e2e/test_setup_ps1.py` 做與 T011 相同的修改與新增
- [X] T013 [P] [US1] 只更新 `tools/setup.sh` 開頭的註解：同一指令安裝 `~/.claude` 與（有 agy 時）`~/.gemini/config`
- [X] T014 [P] [US1] 只更新 `tools/setup.ps1` 開頭的註解，內容同 T013

**Checkpoint**: User Story 1 的測試全部通過。

---

## Phase 4: User Story 2 - 攔截 agy worker 的 push (Priority: P2)

**Goal**: worker 身分的 agy 嘗試 push 時被拒絕並得到原因；維護者直接使用時不攔截。

**Independent Test**: 把 payload 送入 `hooks.json` 內的真實指令，contracts/push-guard.md「判斷 push」的每一列與三種身分都得到預期輸出。

### Tests for User Story 2

- [X] T015 [US2] 在 `tests/unit/test_agy_plugin.py` 新增 hook 測試（contracts/push-guard.md、research R10）：`hooks.json` 的名稱、事件、matcher、指令與 timeout 與契約相同；以平台的 shell 在 plugin 根目錄執行 `hooks.json` 內的指令，涵蓋「判斷 push」每一列、data-model.md「呼叫者的身分」每一列、`send_command_input`、`toolSummary`／`toolAction` 內的 `git push` 不算、worker 與非 worker 的無法解析輸入；輸出只含 ASCII、結束碼 0、從不輸出 `allow`、`reason` 含四項說明且不含指令原文

### Implementation for User Story 2

- [X] T016 [P] [US2] 新增 `agy/plugins/agent-settings/hooks.json`，依 contracts/push-guard.md「hooks.json」的表格
- [X] T017 [P] [US2] 新增 `agy/plugins/agent-settings/hooks/block_push.py`（uv inline metadata、`dependencies = []`、只用標準函式庫），依 contracts/push-guard.md 的輸入、輸出與「判斷 push」及 research R4–R6；身分依 `data-model.md` 的 `呼叫者的身分.AGENT_SETTINGS_WORKER`、`呼叫者的身分.rootConversationId`、`呼叫者的身分.conversationId`

**Checkpoint**: User Story 2 的測試通過；不依賴 US1 的部署工具即可驗證。

---

## Phase 5: User Story 3 - 更新與移除 (Priority: P3)

**Goal**: agy 部分的衝突、備份與移除規則與 Claude 部分相同，同一指令處理兩部分。

**Independent Test**: 安裝兩部分後移除，本專案的 agy 檔案都刪除，agy 原有設定與安裝前相同。

### Tests for User Story 3

- [X] T018 [US3] 在 `tests/unit/test_deploy_agy.py` 新增衝突、備份與移除測試（FR-007、FR-008、contracts/cli.md）：只有 agy 部分有手動修改或非本工具的同名檔案時結束碼 2 且 Claude 部分也沒有寫入，反過來也一樣；兩邊都有時一起列出、數量合計；資料夾擋住 agy 檔案時結束碼 1 且兩部分都沒寫入；`--replace` 備份到 `~/.gemini/config/.agent-settings/backups/`；`remove` 只刪本專案的檔案、還原備份、沒有 `agy` 指令時也能移除、既有的 agy 全域檔案不變；只有一部分有紀錄、兩部分都沒有紀錄（`Nothing to remove.`）、摘要合計；`remove --replace` 後每個留有手動修改的部分各一行 `Modified files were kept in ...`

### Implementation for User Story 3

- [X] T019 [US3] 修改 `tools/deploy.py` 的 `remove`（research R3、R8，data-model.md「執行順序」「agy 部分的狀態」）：先規劃每個有安裝紀錄的部分，任一部分有衝突就全部列出並停止；依序移除 Claude、agy；不看 `agy` 是否存在；agy 的路徑加 `~/.gemini/config/` 前綴；合計 `Removed N files.`，各部分的 `Modified files were kept in ...` 分別輸出。同時修正 T018 在安裝與更新的衝突處理中發現的問題
- [X] T020 [P] [US3] 在 `tests/e2e/test_setup_sh.py` 新增啟用假 agy 時的衝突（兩部分都不寫入）與移除（還原 agy 原檔）測試
- [X] T021 [P] [US3] 在 `tests/e2e/test_setup_ps1.py` 新增與 T020 相同的測試

**Checkpoint**: 三個 user story 都可獨立驗證。

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T022 [P] 更新 `README.md`：agy 的內容與安裝位置（目錄表與目前狀態）、`agy` 須在 `PATH` 上（之後才安裝時再執行一次更新）、衝突與備份位置、移除、push 攔截只是第一層（research R7）
- [X] T023 [P] 改寫 `agy/README.md`（繁體中文、此檔不部署）：plugin 的內容、安裝位置、攔截的規則與限制、派工方要設定 `AGENT_SETTINGS_WORKER=1` 與 `--no-server`
- [X] T024 執行 `uv run --with pytest pytest`，並確認 `git status` 沒有測試產生的檔案、`specs/` 其他目錄沒有異動；修正 `tools/`、`tests/`、`agy/` 或 `README.md` 中發現的問題

---

## Dependencies & Execution Order

- Phase 2：T001 → T002。
- US1：依賴 Phase 2。T003–T005 可同時；T006、T007 可同時；之後 T008；T009–T014 可同時。
- US2：依賴 T004（同一個測試檔）與 T007（plugin 目錄）。T015 → T016、T017（兩者可同時）。不依賴 T008。
- US3：依賴 US1（T008、T003、T011、T012）。T018 → T019 → T020、T021（後兩者可同時）。
- Polish：依賴全部 story；T022、T023 可同時，之後 T024。

## Parallel Example: User Story 1

```text
T003 tests/unit/test_deploy_agy.py   同時   T004 tests/unit/test_agy_plugin.py   同時   T005 tests/unit/test_claude_md.py
T006 claude/CLAUDE.md                同時   T007 agy/plugins/agent-settings/plugin.json
T009–T014 各改一個檔案，T008 完成後同時執行
```

## Implementation Strategy

- **MVP**: Phase 2 + US1。兩家套用相同偏好是對等的基礎。
- 之後依序加上 US2（攔截）、US3（衝突與移除）、Polish。
- 全部 story 在同一個 PR 合併：只合併 US1 時移除指令不會清掉 agy 的檔案。

## Notes

以下需要維護者或 push 之後才能完成，不是任務：

- push 後確認 CI 的 `test` job 在 `ubuntu-latest` 與 `windows-latest` 都通過（FR-011；`test_setup_ps1.py` 只能在 Windows 驗證）。
- 依 quickstart.md「以真的 agy 驗收」在 Linux 與 Windows 各做一次（需要登入與用量）：plugin 驗證、繁體中文回覆（SC-001）、
  worker 與 subagent 的 push 被攔截（SC-003）、直接使用不攔截（FR-005）、移除。research.md 列出的未實測部分由此確認。

---

## Phase 7: Convergence

- [X] T025 修正 `tools/deploy.py` 的 `check_folders`：目前只檢查到部分的目標資料夾為止，目標的上層（例如 `~/.gemini`）是檔案時不會在規劃時發現，Claude 部分全部寫入後 agy 部分才失敗（結束碼 1）；改為往上檢查到第一個存在的資料夾，在任何寫入之前以結束碼 1 停止並指出擋住的路徑，並在 `tests/unit/test_deploy_agy.py` 新增 `~/.gemini` 是檔案時（含 `--replace`）兩部分都沒有寫入的測試 per FR-008 (partial)

---

## Phase 8: Convergence

- [X] T026 修正 `tools/deploy.py` 的安裝規劃：目前只檢查要部署的檔案路徑，沒有檢查安裝紀錄的資料夾；`~/.gemini/config/.agent-settings` 是檔案時，Claude 部分全部寫入後 agy 部分才在寫入紀錄時失敗（結束碼 1）；改為規劃每個部分時也檢查安裝紀錄的資料夾（含 `--replace` 會用到的 `backups/`、`discarded/`）沒有被檔案擋住，在任何寫入之前以結束碼 1 停止並以 `~/.gemini/config/` 前綴指出擋住的路徑，並在 `tests/unit/test_deploy_agy.py` 新增此情況（含 `--replace`）兩部分都沒有寫入的測試 per FR-008 (partial)

---

## Phase 9: Convergence

- [X] T027 修正 `tools/deploy.py` 的移除規劃（`RemovePart.prepare`）：目前沒有檢查移除時要寫入的位置是否被擋住，Claude 部分全部移除後 agy 部分才失敗（結束碼 1）。已重現的情況：有備份的 `~/.gemini/config/plugins/agent-settings/plugin.json` 被換成資料夾（`remove` 與 `remove --replace`）、有備份時 `~/.gemini/config/plugins/agent-settings` 被換成檔案（`remove`）、有手動修改且 `~/.gemini/config/.agent-settings/discarded` 是檔案（`remove --replace`）；改為規劃每個部分時檢查要還原備份的位置與 `discarded/` 沒有被資料夾或檔案擋住，在任何異動之前以結束碼 1 停止並以 `~/.gemini/config/` 前綴指出擋住的路徑，沒有備份要還原的檔案維持現有行為，並在 `tests/unit/test_deploy_agy.py` 新增上述情況兩部分都沒有異動的測試 per FR-008 (partial)

---

## Phase 10: Convergence

- [X] T028 修正 `agy/plugins/agent-settings/hooks/block_push.py` 對 git 全域選項值的辨識（`VALUE`）：雙引號內有跳脫的引號，或 `$(...)` 內有巢狀的引號或 `$(...)`，且值含空白時，後面的 push 沒有被攔截。已以 `AGENT_SETTINGS_WORKER=1` 執行真實的 hook 指令重現（回覆 `{}`，同一指令在測試用的遠端 push 成功）：`git -c "x.y=\"a b\"" push`、`git -C "$(dirname "$PWD/a b")" push`、`git -C $(dirname $(echo $PWD/x)) push`；改為攔截這些寫法，維持不回溯（很長的輸入仍要很快判斷完）、契約「判斷 push」每一列與既有測試的結果不變（含 `bash -c "git -C \"my path\" push"` 與以 `\` 結尾的 Windows 路徑），並在 `tests/unit/test_agy_plugin.py` 的 `test_a_worker_cannot_push` 新增上述三種寫法 per FR-004 (partial)

---

## Phase 11: Convergence

- [X] T029 修正 `agy/plugins/agent-settings/hooks/block_push.py` 對 git 全域選項值的辨識：值在單引號外接跳脫的單引號（`'\''`，bash 表示單引號的常見寫法）、使用 `$'...\'...'`，或反引號內有巢狀的引號，且值含空白時，後面的 push 沒有被攔截。已以 `AGENT_SETTINGS_WORKER=1` 執行真實的 hook 指令重現（回覆 `{}`，同一指令在測試用的遠端 push 成功）：`git -C 'it'\''s x' push`、`git -C $'it\'s x' push`、``git -C "`basename "$PWD/a b"`" push``；改為攔截這些寫法，維持不回溯（很長的輸入仍要很快判斷完）、契約「判斷 push」每一列與既有測試的結果不變（含以 `\` 結尾的 Windows 路徑），在 `tests/unit/test_agy_plugin.py` 的 `test_a_worker_cannot_push` 新增上述三種寫法，並在 `research.md`「實作時的決定」寫明修正後仍看不出來的引號寫法由驗收發現（R7） per FR-004 (partial)
