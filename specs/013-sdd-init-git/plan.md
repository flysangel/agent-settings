# Implementation Plan: sdd-init 補上 git repository 的建立

**Branch**: `013-sdd-init-git` | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/013-sdd-init-git/spec.md`

## Summary

在不屬於任何 git repository 的目錄執行 `/sdd-init` 時，導入成功後接著建立 repository，並以導入紀錄為唯一依據，
產生一個只含導入檔案與紀錄的初始 commit。已在 repository 內時行為與 003 相同；無法確定時不建立，並回報原因。

做法：只擴充 `sdd_init.py`。導入流程不變，在它成功之後（或專案先前已完整導入時）多一個「建立 repository」步驟：
判定狀態、`git init`、逐一加入符合紀錄的檔案、commit。導入紀錄新增一個選用欄位 `repository_created`，讓移除時能說明
repository 被保留；`sdd-update` 改寫紀錄時保留這個欄位。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；SKILL.md 與 README.md 為 Markdown

**Primary Dependencies**: 執行期只用 Python 標準函式庫；外部指令為 `git`（既有的必要工具）與 `uv`

**Storage**: 檔案：`.specify/sdd-init.json`（導入紀錄，新增選用欄位）；git repository 由 `git init` 建立

**Testing**: `uv run --with pytest pytest`（需要網路的整合測試也包含在內；CI 的 `test` job 在 Linux 與 Windows 執行同一指令）

**Target Platform**: Linux 與 Windows 上的 Claude Code

**Project Type**: Claude Code skill（Markdown 指示 + 單一 Python CLI 腳本）

**Performance Goals**: 不增加網路存取；新增的步驟只有固定次數的 git 呼叫，加上每支 `.sh` 一次

**Constraints**: 不屬於 `/sdd-init` 的檔案 0 筆進入 index 或 commit；不修改或繞過維護者的 git 設定；不 push、不設定遠端；
兩個平台的輸出格式相同

**Scale/Scope**: 一位維護者；一次一個專案；約 30 個導入檔案

沒有未解的 NEEDS CLARIFICATION。spec 交由 plan 決定的三件事見 [research.md](./research.md)：
commit 訊息（R6）、結束碼（R7）、如何記錄 repository 由誰建立（R3）。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 檔案內容仍原樣複製；commit 只在 git 記錄內容與執行權限；不安裝官方 git extension | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 同一腳本與輸出格式；執行權限由 index 記錄，不依賴檔案系統；測試在兩個平台的 CI 執行 | 通過 | 通過 |
| III. 保護既有檔案 | 只加入紀錄內且未被修改的檔案；不確定時不建立；移除不刪除 repository；重複執行沒有異動 | 通過 | 通過 |
| IV. 先確認再寫入 | 不產生或改寫 constitution 與 spec；初始 commit 由維護者執行 `/sdd-init` 觸發，已在 spec 決定 | 通過 | 通過 |
| V. 個人使用、repo 公開 | 不新增選項；不提交維護者的其他檔案；不讓 git 以主機名稱推測身分（R5）；紀錄不含身分與路徑 | 通過 | 通過 |
| VI. 文件語言 | SKILL.md 與腳本為英文；README 與本 spec 的文件為繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | `dependencies = []` 不變；pytest 只用於測試 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/013-sdd-init-git/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md           # sdd_init.py 的輸出、結束碼與保證，只寫與 003 不同之處
│   └── skill.md         # SKILL.md 與 README 必須滿足的內容
├── checklists/requirements.md
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
home/skills/
├── sdd-init/
│   ├── SKILL.md                      # 修改：回報項目、結束碼 5、commit 只由腳本進行
│   ├── README.md                     # 修改：新行為、失敗處理、移除時保留 repository
│   └── scripts/sdd_init.py           # 修改：判定狀態、建立 repository、初始 commit、移除的回報
└── sdd-update/scripts/sdd_update.py  # 修改：改寫紀錄時保留 repository_created，其餘不變

README.md                             # 修改：導入一節的新行為；新增 Spec Kit 官方流程對照表

tests/
├── conftest.py                       # 修改：不在 repository 內的測試需要 git 身分
├── unit/
│   ├── test_sdd_init.py              # 修改：更新「不在 git 內」的既有預期
│   ├── test_sdd_init_git.py          # 新增：本功能的行為
│   ├── test_sdd_init_skill.py        # 修改：SKILL.md 與 README 的內容檢查
│   └── test_sdd_update.py            # 修改：更新後保留 repository_created
├── integration/test_sdd_init_real.py # 修改：以官方工具在空目錄完成導入與初始 commit
└── e2e/test_cross_platform.py        # 修改：bundle 改由 /sdd-init 的初始 commit 產生
```

**Structure Decision**: 沿用「一個 skill 一個資料夾、一支腳本」。新測試另放一個檔案，因為 `test_sdd_init.py` 已有 1800 行。
CI 設定不變：`test` 與 `cross-platform` job 已涵蓋兩個平台。

## 實作順序的限制

1. 先加入紀錄欄位並讓 `sdd-update` 保留它，再加入建立 repository 的步驟；順序相反時，中間的 commit 會遺失這項資訊。
2. 建立 repository 的步驟與 `test_sdd_init.py` 既有預期的更新放在同一個 commit，因為既有測試斷言「不建立 repository」。
3. `specs/003-sdd-init/` 與其他 spec 不修改；本 spec 的 contracts 說明取代了 003 的哪些條文。
