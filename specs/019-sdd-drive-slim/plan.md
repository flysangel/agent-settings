# Implementation Plan: sdd-drive 瘦身為判定與驗收

**Branch**: `019-sdd-drive-slim` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/019-sdd-drive-slim/spec.md`，以及 [plan-input.md](./plan-input.md)

## Summary

`sdd_drive.py` 不再啟動子 session，只做判定、登記、驗收與測試：

- 以 `start`（登記並寫出工作說明）、`finish`（驗收）、`abandon`（放棄）取代 `run`、`watch`、`cancel`、`finalize` 與批次指令。
- Claude 的 subagent、agy 的 subagent 與 Orca worker 都讀取同一份工作說明，由協調者以同一個 `finish` 驗收；判定只依檔案、git 與開始時的快照。
- 已登記而未結束的步驟一直佔用專案，直到 `finish` 或 `abandon`。
- 平行執行改由 implement 的執行者自行分派，最多 5 個。已實測兩家的 subagent 都能再開 subagent（[research.md](./research.md) R1）。
- 舊版的完成、測試與基準紀錄自動沿用。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）

**Primary Dependencies**: 執行期只用 Python 標準函式庫、`git` 與 `uv`，並載入相鄰的 `sdd-grill` 腳本（不變）。腳本不需要 `claude` 或 `agy`

**Storage**: 檔案，`.specify/sdd-drive/`（不入庫）。`state.json` 升為 `schema: 2` 並能讀取 `schema: 1`（見 [data-model.md](./data-model.md)）

**Testing**: `uv run --with pytest pytest`；GitHub Actions 既有的 job 在 `ubuntu-latest` 與 `windows-latest` 執行。測試不啟動任何模型

**Target Platform**: Linux 與 Windows

**Project Type**: CLI 腳本與 Claude Code skill

**Performance Goals**: `status`、`start`、`finish`、`abandon` 在本 repo 規模的專案各在 5 秒內完成；`test` 取決於專案的測試

**Constraints**: 不啟動模型、不留背景行程；`status` 只讀；除切換分支與 `.specify/feature.json` 外，只寫入 `.specify/sdd-drive/`；不捨棄未提交的變更；
實作期間不重新部署（research R12）

**Scale/Scope**: 一位維護者的數個專案，每個專案數十份 spec、上百次步驟。腳本預計由約 3400 行減至約 2000 行

沒有未解的 NEEDS CLARIFICATION。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 工作說明要求使用官方 skill；兩家的 Spec Kit 檔案列為受保護；只改寫 `feature.json` 的 `feature_directory` | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 移除各平台不同的背景行程；參數不依賴 shell 的 heredoc；兩個平台的 CI 執行相同測試 | 通過 | 通過 |
| III. 保護既有檔案 | 只刪除自己建立的檔案；有其他檔案時停止；放棄時不動變更 | 通過 | 通過 |
| IV. 先確認再寫入 | 不產生或改寫 constitution 與 spec；改動它們會判為失敗 | 通過 | 通過 |
| V. 個人使用、repo 公開 | 紀錄不入庫；快照只存雜湊，符合機密樣式的名稱也只存雜湊；輸出維持遮蔽 | 通過 | 通過 |
| VI. 文件語言 | `SKILL.md` 與工作說明為英文，README 與本 spec 的文件為繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | `dependencies = []` 不變；pytest 只用於測試 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | 不啟動模型；三種執行者同一套介面；測試親自執行；單獨使用時只派自己的 subagent；執行者 push 會判為失敗 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/019-sdd-drive-slim/
├── plan-input.md        # 既有，不修改
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md           # sdd_drive.py 的指令、驗收規則與工作說明的內容
│   └── skill.md         # SKILL.md 的規則與流程、README 的內容
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
claude/skills/sdd-drive/
├── SKILL.md                             # 改寫：start → subagent → finish 的流程
├── README.md                            # 改寫
└── scripts/sdd_drive.py                 # 移除 driver、等待、批次；加入 start、finish、abandon、快照與紀錄轉換
tests/unit/
├── test_sdd_drive.py                    # 改寫：判定、登記、驗收、放棄、測試、並行
├── test_sdd_drive_state.py              # 新增：schema 2 的檢查、舊紀錄轉換與舊檔清理
├── test_sdd_drive_brief.py              # 新增：工作說明的內容與兩家的差異
├── test_sdd_drive_plan_input.py         # 改用新介面，014 的規則不變
├── test_sdd_drive_checklists.py         # 改用新介面，移除自動接續的情況
├── test_sdd_drive_skill.py              # SKILL.md 與 README 的內容檢查
├── test_sdd_drive_batches.py            # 刪除
└── fixtures/sdd_drive/fake_claude.py    # 刪除
README.md                                # 更新 sdd-drive 一節與比較表
```

**Structure Decision**: 沿用單一腳本與現有的 skill 結構，不新增模組；部署工具會整個資料夾複製，相鄰載入 `sdd-grill` 的作法不變。
測試依範圍分檔，讓任務能改不同檔案並同時執行。`sdd_drive.py` 是多數任務共同修改的檔案，這些任務必須依序進行。
CI 設定與部署工具不需要修改。`sdd-grill`、`sdd-rebuild`、`sdd-init` 只提到 `/sdd-drive` 的名稱，不受影響。
