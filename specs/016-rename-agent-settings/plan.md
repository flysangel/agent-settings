# Implementation Plan: 專案改名為 agent-settings 並調整結構

**Branch**: `016-rename-agent-settings` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/016-rename-agent-settings/spec.md`，以及 [plan-input.md](./plan-input.md)

## Summary

把專案改名為 agent-settings，repo 內容依對象分成 `claude/`（原 `home/`）、`agy/`、`orca/`，並讓舊名稱的安裝在更新時自動遷移：

- `home/` 以 `git mv` 改名為 `claude/`，內容不變；`agy/` 與 `orca/` 先各放一份 README，不參與安裝。
- `tools/deploy.py` 改用新名稱，並在確認沒有衝突後，以目錄改名遷移本機 clone 與安裝紀錄（含備份）。
- `tools/setup.sh`、`tools/setup.ps1` 改用新名稱；只有舊 clone 時更新它並交給 `deploy.py` 遷移；新舊並存時停止。
- README 改用新名稱，並說明如何從舊名稱更新。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；Bash；PowerShell

**Primary Dependencies**: 執行期只用 Python 標準函式庫、`git` 與 `uv`

**Storage**: 檔案。安裝紀錄的格式不變，只改目錄名稱（見 [data-model.md](./data-model.md)）

**Testing**: `uv run --with pytest pytest`；GitHub Actions 既有的 `test` job 在 `ubuntu-latest` 與 `windows-latest` 執行同一指令

**Target Platform**: Linux 與 Windows

**Project Type**: CLI 部署工具與設定檔內容

**Performance Goals**: 遷移是兩次目錄改名，不增加可察覺的時間；沒有舊安裝時只多檢查幾個路徑是否存在

**Constraints**: 有衝突時不遷移、不寫入；中斷後可繼續且不遺失備份；`claude/` 的檔案內容與 `home/` 相同；不修改既有 spec；目錄名稱依 plan input

**Scale/Scope**: 一位維護者的數台機器；修改 3 個腳本、README 與測試中的路徑，新增 2 份 README

沒有未解的 NEEDS CLARIFICATION。各項決定與理由見 [research.md](./research.md)。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 不涉及 `.specify/` 內由 Spec Kit 產生的檔案與 `speckit-*` skill | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 遷移只寫在 `deploy.py`；兩支 setup 腳本依同一張決策表；兩平台的 CI 都執行遷移的端對端測試 | 通過 | 通過 |
| III. 保護既有檔案 | 只搬移能辨識為本工具建立的目錄；衝突與新舊並存時停止；改名不會覆蓋既有路徑；重複執行結果相同 | 通過 | 通過 |
| IV. 先確認再寫入 | 不涉及產生 constitution 或 spec 的 skill | 通過 | 通過 |
| V. 個人使用、repo 公開 | 沒有新增使用者選項；輸出的路徑以 `~` 表示，紀錄只有相對路徑 | 通過 | 通過 |
| VI. 文件語言 | 新增的 README 與本 spec 的文件為繁體中文；不修改 SKILL.md | 通過 | 通過 |
| VII. uv 與標準函式庫 | `deploy.py` 仍以 `uv run` 執行，`dependencies = []`；pytest 只用於測試 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | 名稱與三個對象依此原則；agy 與 Orca bot 的內容由後續 spec 提供；不改變 SDD 流程 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/016-rename-agent-settings/
├── plan-input.md        # 既有，不修改
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── cli.md
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
claude/                  # 由 home/ 搬移，內容不變
├── CLAUDE.md
└── skills/
agy/
└── README.md            # 新增：用途說明
orca/
└── README.md            # 新增：用途說明
tools/
├── deploy.py            # 新名稱、來源改為 claude/、遷移、新舊並存檢查
├── setup.sh             # 新名稱、選擇 clone、新舊並存檢查
└── setup.ps1            # 同上
tests/
├── conftest.py          # home/ 改為 claude/；安裝紀錄的新名稱；建立舊安裝的輔助函式
├── unit/
│   ├── test_deploy.py   # 新增遷移、中斷、並存、移除的測試
│   ├── test_repo_layout.py  # 新增：三個對象的目錄、舊名稱只出現在允許的位置
│   └── test_*.py        # 只把 home/ 的路徑改為 claude/
└── e2e/
    ├── _common.py       # 新的目錄、環境變數與舊安裝的輔助函式
    ├── test_setup_sh.py # 新增遷移與並存
    └── test_setup_ps1.py
README.md                # 新名稱、新指令、結構與遷移說明
```

**Structure Decision**: 依 plan input 的 constraint，repo 根目錄以對象分成 `claude/`、`agy/`、`orca/`；`tools/`、`tests/`、`docs/`、`specs/` 是共用的，維持原位。
CI 設定沒有引用 `home/` 或舊名稱，不需要修改。
