# Implementation Plan: 部署工具精簡

**Branch**: `026-simplify-deploy` | **Date**: 2027-01-02 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/026-simplify-deploy/spec.md`，以及 [plan-input.md](./plan-input.md)

## Summary

`tools/deploy.py` 只留安裝與更新，仍以複製加安裝清單實作：

- 清單列出的檔案直接覆蓋；安裝後被改過的各列一行。同名但不在清單內的檔案是衝突。
- Claude、agy 與 bot 各自檢查、各自寫入；有衝突的一處停止，其餘照常。
- 刪除備份、還原、另存、差異顯示、機密遮蔽、`--replace`、`remove` 與舊名稱的搬遷。
- 沿用現有清單的位置與格式，已安裝的電腦可直接更新。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；Bash；PowerShell

**Primary Dependencies**: 只用 Python 標準函式庫；`git` 與 `uv`

**Storage**: 檔案，每處一份 `.agent-settings/manifest.json`（見 [data-model.md](./data-model.md)）

**Testing**: `uv run --with pytest --with pytest-xdist pytest -n auto`；GitHub Actions 既有的 job 在 `ubuntu-latest` 與 `windows-latest` 執行同一套測試

**Target Platform**: Linux 與 Windows

**Project Type**: CLI 腳本

**Performance Goals**: 無特別要求；檔案只有數十個

**Constraints**: 不覆蓋或刪除清單以外的檔案；不產生副本；沒有變動時不寫入；實作與測試期間不對真正的家目錄部署

**Scale/Scope**: 一位維護者的數台電腦，三個安裝位置。`deploy.py` 預計由 995 行減至約 300 行

沒有未解的 NEEDS CLARIFICATION。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 不接觸 Spec Kit 的檔案 | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 不用 symlink；輸出相同；兩個平台的 CI 執行相同測試；刪除檢查 Markdown 用詞的舊名稱測試 | 通過 | 通過 |
| III. 保護既有檔案 | 自己安裝的直接覆蓋，不備份；不在清單內的同名檔案一律停止，內容相同也一樣；中斷後再執行會接續 | 通過 | 通過 |
| IV. 先確認再寫入 | 不產生 constitution 或 spec | 通過 | 通過 |
| V. 個人使用、repo 公開 | 沒有選項；清單只有相對路徑與雜湊；不輸出檔案內容 | 通過 | 通過 |
| VI. 文件語言 | 本 spec 的文件與 README 為繁體中文；不修改 skill | 通過 | 通過 |
| VII. uv 與標準函式庫 | `dependencies = []` 不變；pytest 只用於測試 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | Claude 與 agy 仍得到相同的偏好與 skill；改寫只為了讓 agy 能使用 | 通過 | 通過 |
| IX. 程式與規則的分界 | 保留的程式覆蓋與刪除家目錄的檔案，做錯無法復原，且須在不喚醒模型時執行；不新增其他程式；來源的檢查移到測試（[research.md](./research.md) R2、R8） | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/026-simplify-deploy/
├── plan-input.md        # 既有，不修改
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── cli.md           # 指令、輸出、結束碼與 README 的內容
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
tools/
├── deploy.py                    # 改寫：只留安裝與更新
├── setup.sh                     # 刪除舊名稱的處理與 --replace、remove 的說明
└── setup.ps1                    # 同上
tests/
├── conftest.py                  # Env 刪除舊名稱的輔助函式；保留其他測試共用的部分
├── unit/
│   ├── test_deploy.py           # 改寫：三處的安裝、更新、覆蓋、衝突、舊清單、中斷
│   ├── test_deploy_agy.py       # 刪除；SKILL.md 改寫的測試併入 test_deploy.py
│   ├── test_deploy_orca.py      # 刪除；仍適用的情境併入 test_deploy.py
│   ├── test_repo_layout.py      # 刪除舊名稱測試；加入來源的檢查（research R8）
│   └── test_sdd_skills_agents.py  # 使用 deploy 的函式；介面改變時才調整
└── e2e/
    ├── _common.py               # 刪除 use_old_names
    ├── test_setup_sh.py         # 刪除移除、取代與搬遷；改為各自處理
    └── test_setup_ps1.py        # 同上
README.md                        # 安裝、衝突、手動移除、結束碼；刪除舊名稱一節
agy/README.md                    # 更新清單與兩個來源的說明
orca/README.md                   # 更新衝突、覆蓋與重建 bot 的說明
```

**Structure Decision**: 維持單一腳本加兩支啟動腳本，不新增模組。三處使用同一段檢查與寫入的程式，差別只在來源與安裝位置。
`deploy.main(argv, source, target)`、`scan_source` 與 `agy_source` 的介面不變，其他測試不必跟著修改。CI 設定不需要修改。
