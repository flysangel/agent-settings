# Implementation Plan: bot 監督 SDD 並完成 PR 與合併

**Branch**: `022-bot-supervision` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/022-bot-supervision/spec.md`

## Summary

擴充 Project Supervisor 的 `sdd-watch` skill，讓 bot 從交付一路做到合併：

- 在維護者目錄旁的獨立 clone 工作，直接以 `sdd_drive.py` 判定與驗收，每個步驟派給一個 Claude。
- 新增 `supervise.py`，處理可檢查的規則：提問期限、紅線、介入次數、合併門檻、push、PR、合併、紀錄與回報素材。bot 負責派工、判斷與對話。
- 文件先以獨立的 PR 進入 `main`；之後每份 spec 一個分支與一個 PR，合併後才開始下一份。
- `check.py` 每 3 分鐘檢查一次，只在需要處理時喚醒 bot。
- `SOUL.md` 補上紅線與專用工作目錄；全域 `CLAUDE.md` 的 push 規則加上例外。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；Markdown

**Primary Dependencies**: 執行期只用 Python 標準函式庫、`git`、`uv`、已登入的 `gh`，以及已部署的 `sdd-drive` 與 `sdd-grill`；派工與排程使用 Orca（以 1.4.327 查證）

**Storage**: 檔案。bot 資料夾內每個專案一份只附加的 JSON Lines（見 [data-model.md](./data-model.md)）；專用工作目錄是獨立的 clone

**Testing**: 本機 `uv run --with pytest pytest`；GitHub Actions 既有的 `test` job 在 `ubuntu-latest` 與 `windows-latest` 以 `pytest-xdist` 平行執行同一批測試（`uv run --with pytest --with pytest-xdist pytest -v -n auto`，research R13）

**Target Platform**: Linux 與 Windows

**Project Type**: bot 的規則與 skill、CLI 腳本

**Performance Goals**: precheck 在 120 秒的逾時內完成，一般情況數秒；沒有變化時不使用模型

**Constraints**: 不寫入維護者的目錄；紀錄不進入目標專案；不修改 `sdd-drive` 的程式與紀錄；合併只有一條路徑，查不到的條件視為沒有通過；
自動測試不使用 Orca、GitHub 或模型

**Scale/Scope**: 一位維護者、數個專案，每個專案數十份 spec；同時進行中的 PR 每個專案最多一個

沒有未解的 NEEDS CLARIFICATION。各項決定與理由見 [research.md](./research.md)。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 步驟仍由官方 skill 執行；文件 PR 只原樣帶入已 commit 的檔案；改到 Spec Kit 檔案的 PR 不會自動合併 | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 一份 Python，不經過 shell；測試在兩個平台的 CI 執行；Windows 上的 Orca 列為人工驗收 | 通過 | 通過 |
| III. 保護既有檔案 | 維護者目錄只讀取；同名資料夾不是自己建立的就停止；不捨棄變更、不 force push；重複執行結果相同 | 通過 | 通過 |
| IV. 先確認再寫入 | bot 不產生或修改 constitution 與 spec，需要修改時是紅線 | 通過 | 通過 |
| V. 個人使用、repo 公開 | PR、回報與紀錄拒絕疑似機密；對外文字另外檢查信箱與本機路徑；紀錄不入庫 | 通過 | 通過 |
| VI. 文件語言 | `SKILL.md` 為英文並附繁體中文 README；`SOUL.md` 是規則，維持繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | 兩個腳本都以 `uv run` 執行，`dependencies = []`；pytest 與 pytest-xdist 只用於測試 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | bot 派工、push 與合併，`sdd-drive` 判定；每份 spec 一個以 `main` 為 base 的 PR；跨家驗證提供之前，高風險的 PR 記錄原因並等維護者確認（research R7） | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/022-bot-supervision/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md           # supervise.py 的指令與 check.py 的喚醒條件
│   ├── merge-gate.md    # 合併門檻的依據與處理
│   └── bot-content.md   # SOUL.md、sdd-watch 與全域 push 規則的內容規定
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
.github/workflows/ci.yml             # test job 以 pytest-xdist 平行執行
claude/CLAUDE.md                     # push 規則加上例外
orca/
├── README.md                        # 部署的檔案、bot 的紀錄與專用工作目錄
└── project-supervisor/
    ├── SOUL.md                      # 依 contracts/bot-content.md 調整
    └── skills/sdd-watch/
        ├── SKILL.md                 # 依 status 的 action 改寫
        ├── README.md
        └── scripts/
            ├── check.py             # 期限、執行者結束與沒有進展
            └── supervise.py         # 新增
tools/deploy.py                      # records/ 列為不管理的路徑
tests/
├── conftest.py                      # 暫存的 origin、gh 與 orca 的替身
└── unit/
    ├── test_supervise.py            # 新增：紀錄、期限、次數、門檻與回報
    ├── test_supervise_git.py        # 新增：clone、文件、push、合併與中斷後接續
    ├── test_orca_bot.py             # 更新：喚醒條件、檔案清單與規則內容
    ├── test_claude_md.py            # 更新：push 的例外
    └── test_deploy_orca.py          # 更新：records/ 不受部署與移除影響
.gitignore                           # records/
README.md                            # 如何交付專案與 bot 的行為
```

**Structure Decision**: 監督的程式與規則都在 `orca/project-supervisor/`，沿用 021 的部署方式。`claude/skills/sdd-drive/` 不變，
維護者直接使用 `/sdd-drive` 的行為也不變。CI 設定只修改 `test` job 的執行指令，改為平行執行；
測試內容、兩個平台的範圍與其他 job 不變（research R13）。
