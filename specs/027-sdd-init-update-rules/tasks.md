---

description: "027-sdd-init-update-rules 的工作清單"
---

# Tasks: sdd-init 與 sdd-update 改為純規則

**Input**: `/specs/027-sdd-init-update-rules/` 的 [plan.md](./plan.md)、[spec.md](./spec.md)、[research.md](./research.md)、
[data-model.md](./data-model.md)、[contracts/skills.md](./contracts/skills.md)、[quickstart.md](./quickstart.md)

**Tests**: 不新增測試（research R8）。只刪除與調整既有測試；自動測試指令是
`uv run --with pytest --with pytest-xdist pytest -n auto`。

**Organization**: 依 user story 分組。本功能沒有專案初始化工作，所以沒有 Setup 階段。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可同時進行（改不同的檔案，且不依賴未完成的工作）
- **[Story]**: 所屬的 user story（US1、US2）

## Phase 1: Foundational（移除舊實作的測試與 CI）

**Purpose**: 先拿掉只驗證舊腳本與舊措辭的項目，之後改寫規則、刪除腳本時測試仍能通過。

**⚠️ CRITICAL**: 本階段完成前不開始任何 user story。

- [X] T001 [P] 刪除 `tests/unit/test_sdd_init.py`、`tests/unit/test_sdd_init_git.py`、`tests/unit/test_sdd_init_skill.py`、`tests/unit/test_sdd_update.py`、`tests/unit/test_sdd_update_skill.py`（research R9）
- [X] T002 [P] 刪除 `tests/integration/test_sdd_init_real.py`、`tests/integration/test_sdd_update_real.py`、`tests/e2e/test_cross_platform.py`、`tests/e2e/test_cross_platform_update.py`；`tests/e2e/` 的 `_common.py` 與 `test_setup_*.py` 保留
- [X] T003 [P] 在 `.github/workflows/ci.yml` 刪除 `cross-platform-produce` 與 `cross-platform` 兩個 job 及它們上方的註解，保留兩個平台的 `test` job（research R9）
- [X] T004 [P] 在 `tests/unit/test_sdd_skills_agents.py` 讓檢查用詞的項目不再涵蓋 `sdd-init` 與 `sdd-update`（包含 Agent differences、提問、變數、參數、`## Before you start` 與 `disable-model-invocation` 的檢查，以及相關的名稱與註解）；`test_both_agents_get_all_five_skills` 仍涵蓋五個 skill（research R9）
- [X] T005 在 `tests/conftest.py` 刪除只供 T001、T002 所刪測試使用的常數、函式、fixture（`sdd_init` 與 `sdd_update` 兩段）與 `network` 標記的 `pytest_configure`；每一項刪除前以搜尋確認 `tests/` 沒有其他使用者，`make_project`、`git_run`、`snapshot`、`write_tree` 等共用項目保留；完成後執行自動測試（依賴 T001、T002、T004）

**Checkpoint**: 自動測試全部通過。

---

## Phase 2: User Story 1 - 在專案導入 Spec Kit，兩家都能用 (Priority: P1) 🎯 MVP

**Goal**: `/sdd-init` 是一份規則文件，以官方工具導入 Claude 與 agy 兩家。

**Independent Test**: [quickstart.md](./quickstart.md) 情境 1、2、5。

- [X] T006 [P] [US1] 依 [contracts/skills.md](./contracts/skills.md) 的「共同規則」、「`/sdd-init`」與「跨平台的處理」，以英文改寫 `claude/skills/sdd-init/SKILL.md`：完整步驟寫在本檔，不引用另一個 skill；保留 `disable-model-invocation: true`、description 結尾的 `Started only by the maintainer with /sdd-init.` 與現有的 `## Before you start` 段落；刪除 `## Agent differences`；不接受參數，輸入 `remove` 時說明沒有移除功能（research R2、R4、R6、R7、R10）
- [X] T007 [P] [US1] 依 [contracts/skills.md](./contracts/skills.md) 的「README」一節，以繁體中文改寫 `claude/skills/sdd-init/README.md`
- [X] T008 [P] [US1] 刪除 `claude/skills/sdd-init/scripts/sdd_init.py`（連同該資料夾內未追蹤的 `__pycache__/`）

**Checkpoint**: `claude/skills/sdd-init/` 只剩 `SKILL.md` 與 `README.md`。

---

## Phase 3: User Story 2 - 更新 Spec Kit，保留自己的修改 (Priority: P1)

**Goal**: `/sdd-update` 是一份規則文件，以官方工具更新兩家，差異由 git 呈現。

**Independent Test**: [quickstart.md](./quickstart.md) 情境 3、4。

- [X] T009 [P] [US2] 依 [contracts/skills.md](./contracts/skills.md) 的「共同規則」、「`/sdd-update`」與「跨平台的處理」及 [data-model.md](./data-model.md) 的兩張表，以英文改寫 `claude/skills/sdd-update/SKILL.md`：完整步驟寫在本檔，不引用另一個 skill；保留 `disable-model-invocation: true`、description 結尾的 `Started only by the maintainer with /sdd-update.` 與現有的 `## Before you start` 段落；刪除 `## Agent differences`；不接受參數（research R3、R4、R5、R6、R7、R10、R11）
- [X] T010 [P] [US2] 依 [contracts/skills.md](./contracts/skills.md) 的「README」一節，以繁體中文改寫 `claude/skills/sdd-update/README.md`
- [X] T011 [P] [US2] 刪除 `claude/skills/sdd-update/scripts/sdd_update.py`（連同該資料夾內未追蹤的 `__pycache__/`）

**Checkpoint**: `claude/skills/sdd-update/` 只剩 `SKILL.md` 與 `README.md`。

---

## Phase 4: Polish & Cross-Cutting Concerns

- [X] T012 [P] 更新根目錄 `README.md`：現況說明、「在專案導入 Spec Kit」、「與 Spec Kit 官方流程的對照」、「更新專案的 Spec Kit」與「開發」各節改為符合新規則；刪除 `remove`、代建 repository、初始 commit、`.new` 比對副本與 `not network` 的說明（contracts/skills.md「README」、research R11）
- [X] T013 [P] 在 `claude/skills/sdd-grill/README.md` 刪除提到 `.specify/sdd-init.json` 的文字，只改這一句（research R11）
- [X] T014 [P] 以 `git rm` 刪除本 repo 的 `.specify/sdd-init.json`（research R11），不動 `.specify/` 的其他檔案
- [ ] T015 在暫存目錄依 `claude/skills/sdd-init/SKILL.md` 與 `claude/skills/sdd-update/SKILL.md` 的指令逐步走一次 [quickstart.md](./quickstart.md) 情境 1 至 4（Linux，不部署到家目錄），規則與實際行為不符時修正這兩個檔案；再執行自動測試，並確認 `git ls-files claude/skills/sdd-init claude/skills/sdd-update` 只列出兩份 `SKILL.md` 與兩份 `README.md`（SC-004）

---

## Dependencies & Execution Order

- **Foundational（T001–T005）**: T001–T004 可同時進行；T005 在 T001、T002、T004 之後。
- **US1（T006–T008）**與 **US2（T009–T011）**: 都在 Foundational 之後，兩者之間沒有檔案重疊，可同時進行。
  `sdd_update.py` 會載入 `sdd_init.py`，所以只完成 US1 時舊的 `/sdd-update` 無法使用。
- **Polish**: T012–T014 在兩個 story 之後，可同時進行；T015 最後。

## Parallel Example

```text
# US1 與 US2 一起：
T006、T007、T008、T009、T010、T011

# Polish：
T012、T013、T014
```

## Implementation Strategy

1. **MVP**: Foundational 加 US1，以情境 1、2、5 驗證 `/sdd-init`。
2. 接著完成 US2。兩個 story 都是 P1，MUST 在同一個 PR 交付，不單獨合併 US1。
3. 最後做 Polish。

## Notes

下列項目需要維護者或 push 後才能完成，不是工作項目：

- 以 `tools/deploy.py` 部署到家目錄後，在 Claude 與 agy 實際輸入 `/sdd-init` 與 `/sdd-update` 走 quickstart 情境 1 至 5。
- 在 Windows 執行 quickstart 情境 1 至 5（需要 Git for Windows），包含情境 3 的 `core.autocrlf=true` clone。
- push 之後確認 CI 的 Linux 與 Windows `test` job 都通過。
