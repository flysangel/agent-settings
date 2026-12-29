# Implementation Plan: 技術限制放到正確的文件

**Branch**: `014-tech-placement` | **Date**: 2026-12-29 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/014-tech-placement/spec.md`

## Summary

討論與舊 spec 中的技術內容各有唯一去處：整個專案的限制是 constitution 的原則；其餘存成該 spec 資料夾內的 `plan-input.md`，
`spec.md` 不再含技術內容。`/sdd-drive` 產生 plan 時把該檔全部交給子 session，並記住 plan 套用過哪些項目；
之後出現沒套用的項目就停止，由維護者決定重做或維持原樣。

做法沿用「SKILL.md 負責對話與判斷、uv 腳本負責可機械判斷的事」：

- `sdd_grill.py`：進度以 `technical` 取代 `for_plan`；新增 `plan-input` 指令寫檔；提供三個 skill 共用的檔案格式函式；`verify` 檢查檔案。
- `sdd_rebuild.py`：進度新增 `technical`（含去留），新增 `plan-input` 指令；格式與檢查重用 sdd-grill 的函式。
- `sdd_drive.py`：work brief 帶入 `plan-input.md`；新的下一步 `plan-input` 與指令 `keep-plan`；紀錄存在新的 `plan-inputs.json`。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；SKILL.md 與 README.md 為 Markdown

**Primary Dependencies**: 執行期只用 Python 標準函式庫；`sdd-drive` 與 `sdd-rebuild` 沿用現有機制載入相鄰的 `sdd_grill.py`

**Storage**: 檔案。入庫：`specs/<name>/plan-input.md`。不入庫：`.specify/sdd-grill/progress.json`、
`.specify/sdd-rebuild/progress.json`、`.specify/sdd-drive/plan-inputs.json`

**Testing**: `uv run --with pytest pytest`。腳本以暫存目錄的真實檔案測試，子 session 以既有的 `fake_claude.py` 模擬；
SKILL.md 與 README 以內容檢查測試；對話行為依 [quickstart.md](./quickstart.md) 人工驗收。CI 在 Linux 與 Windows 執行同一指令

**Target Platform**: Linux 與 Windows 上的 Claude Code

**Project Type**: Claude Code skill（Markdown 指示 + 每個 skill 一支 Python CLI 腳本）

**Performance Goals**: `status` 只多讀每份 spec 的一個小檔，不增加 git 或子程序呼叫

**Constraints**: 不修改既有 spec 與 Spec Kit 的檔案；不覆蓋既有的 `plan-input.md` 與 plan；機密值不進入檔案與輸出；
既有的 `state.json` 仍可讀取；沒有 `plan-input.md` 的 spec 行為不變

**Scale/Scope**: 一位維護者；每份 spec 通常 0–10 項技術內容；修改 3 個既有 skill，不新增 skill

沒有未解的 NEEDS CLARIFICATION。各項決定與理由見 [research.md](./research.md)。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | plan 仍只由 `speckit-plan` 產生，技術內容以它的使用者輸入傳入；`plan-input.md` 是本專案自己的檔案，首行註解標明來源；spec 不含技術內容 | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 單一 Python 實作；UTF-8、LF，雜湊前統一換行；同一測試指令在兩平台 CI 執行 | 通過 | 通過 |
| III. 保護既有檔案 | 已存在且內容不同的 `plan-input.md` 不覆寫，停止並回報；不自動刪除或重做 plan；指令可重複執行 | 通過 | 通過 |
| IV. 先確認再寫入 | 技術內容列入確認摘要；`plan-input` 只接受已確認的進度 | 通過 | 通過 |
| V. 個人使用、repo 公開 | `save` 拒收疑似機密；手動加入的機密使流程停止且不顯示內容；測試用假機密在執行時組成 | 通過 | 通過 |
| VI. 文件語言 | SKILL.md、腳本與固定標籤為英文；README 與本 spec 的文件為繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | 腳本以 `uv run` 執行，`dependencies = []`；pytest 只用於測試 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/014-tech-placement/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── plan-input.md    # specs/<name>/plan-input.md 的格式
│   ├── cli.md           # 三支腳本的指令、輸出與 reason
│   └── skill.md         # SKILL.md、work brief 與 README 必須滿足的內容
├── checklists/requirements.md
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
home/skills/
├── sdd-grill/
│   ├── SKILL.md                 # 修改：分類、範圍一題、摘要、產生、結束回報
│   ├── README.md                # 修改
│   └── scripts/sdd_grill.py     # 修改：schema 2、technical、plan-input、共用格式函式、verify
├── sdd-rebuild/
│   ├── SKILL.md                 # 修改：技術內容的列出與去留
│   ├── README.md                # 修改
│   └── scripts/sdd_rebuild.py   # 修改：schema 3、technical、plan-input、讀取舊的 plan-input.md
└── sdd-drive/
    ├── SKILL.md                 # 修改：plan-input 的停止與 keep-plan
    ├── README.md                # 修改
    └── scripts/sdd_drive.py     # 修改：brief、狀態、紀錄、keep-plan

README.md                        # 修改：三個 skill 的說明各補一句

tests/
├── conftest.py                  # 修改：進度的 helper 改用新 schema
└── unit/
    ├── fixtures/sdd_drive/fake_claude.py   # 需要時修改
    ├── test_sdd_plan_input.py              # 新增：檔案格式的產生與解析
    ├── test_sdd_drive_plan_input.py        # 新增：brief、停止、keep-plan、紀錄
    ├── test_sdd_grill.py                   # 修改
    ├── test_sdd_grill_skill.py             # 修改
    ├── test_sdd_rebuild.py                 # 修改
    ├── test_sdd_rebuild_scan.py            # 修改
    ├── test_sdd_rebuild_skill.py           # 修改
    ├── test_sdd_drive.py                   # 修改：status 與自己的檔案清單
    └── test_sdd_drive_skill.py             # 修改
```

**Structure Decision**: 沿用「一個 skill 一個資料夾、一支腳本」。共用的格式函式放在 `sdd_grill.py`，因為另外兩支腳本本來就會載入它，
不必新增共用模組。部署工具與 CI 設定不變。

## 實作順序的限制

1. 先完成 `sdd_grill.py` 的格式函式，`sdd_drive.py` 與 `sdd_rebuild.py` 都依賴它；之後兩者互不相依，可以平行。
2. 每支腳本的進度格式與它的 SKILL.md 放在同一組修改，避免 skill 指示送出腳本不接受的欄位。
3. `specs/005`、`008`、`012` 與其他既有 spec 不修改。
