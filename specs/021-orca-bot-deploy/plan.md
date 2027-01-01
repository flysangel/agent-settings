# Implementation Plan: Orca bot 入庫並部署

**Branch**: `021-orca-bot-deploy` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/021-orca-bot-deploy/spec.md`，以及 [plan-input.md](./plan-input.md)

## Summary

把「Project Supervisor」的身分、規則與 skill 存放在 `orca/project-supervisor/`，由既有的同一個指令安裝、更新與移除：

- `tools/deploy.py` 新增第三個部分（part）。目標資料夾以 `~/.orca/bots/*/bot.json` 的 `name` 尋找，不呼叫 Orca 的 CLI。
- 規劃、衝突、備份、還原與中斷後繼續都沿用既有的程式；任一部分有衝突，三個部分都不寫入。
- bot 部分的衝突另外列出內容差異，讓維護者決定收回專案或以 `--replace` 取代；被刪除的已部署檔案也算衝突。
- 沒有 Orca 或 bot 時略過並說明；同名 bot 超過一個時停止。
- 規則以「project 監督者」的完整規則為底稿；bot 現有的 `sdd-watch` skill 去除機器與專案專屬的內容後入庫。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；Markdown

**Primary Dependencies**: 執行期只用 Python 標準函式庫、`git` 與 `uv`；Orca 是選用的，以 1.4.327 查證。`sdd-watch` 另需 `gh` 與已部署的 `sdd-drive`

**Storage**: 檔案。bot 部分的安裝紀錄在 bot 資料夾的 `.agent-settings/`，格式不變（見 [data-model.md](./data-model.md)）

**Testing**: `uv run --with pytest pytest`；GitHub Actions 既有的 `test` job 在 `ubuntu-latest` 與 `windows-latest` 執行同一指令

**Target Platform**: Linux 與 Windows

**Project Type**: CLI 部署工具與設定檔內容

**Performance Goals**: 部署沒有可察覺的變慢；只多讀取少數幾個 `bot.json`

**Constraints**: 目錄依 plan input 分成 `claude/`、`agy/`、`orca/`；不寫入 Orca 管理的檔案與 bot 的記憶、狀態；
自動測試不依賴 Orca，也不接觸真正的 `~/.orca`

**Scale/Scope**: 一位維護者的數台機器、一個 bot；部署到 bot 的檔案共 4 個

沒有未解的 NEEDS CLARIFICATION。各項決定、查證結果與理由見 [research.md](./research.md)。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 不涉及 Spec Kit 產生的檔案與 `speckit-*` skill | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 一份 Python；兩個平台的 bot 都在家目錄的 `.orca/bots`；測試在兩個平台的 CI 執行 | 通過 | 通過 |
| III. 保護既有檔案 | 第一次部署遇到既有規則就停止；取代前備份；不碰記憶、狀態與 Orca 的檔案；重複執行結果相同 | 通過 | 通過 |
| IV. 先確認再寫入 | 不涉及產生 constitution 或 spec 的 skill；bot 的修改由維護者決定去留 | 通過 | 通過 |
| V. 個人使用、repo 公開 | 入庫內容以測試檢查機密、信箱與機器路徑；差異輸出隱藏疑似機密的行 | 通過 | 通過 |
| VI. 文件語言 | `sdd-watch` 的 `SKILL.md` 改以英文撰寫，並附繁體中文 README；`SOUL.md` 是規則而不是 skill，維持繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | `deploy.py` 與 `check.py` 以 `uv run` 執行，`dependencies = []`；pytest 只用於測試 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | 沒有 Orca 時其他部分照常；完成與否仍由 `sdd-drive` 判定；監督行為的擴充留給 022 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/021-orca-bot-deploy/
├── plan-input.md        # 既有，不修改
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md           # 安裝指令的輸出與結束碼
│   ├── bot-content.md   # SOUL.md 與 sdd-watch 的內容規定
│   └── soul-baseline.md # 「project 監督者」的完整規則，SOUL.md 的底稿
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
claude/                              # 不變
agy/                                 # 不變
orca/
├── README.md                        # 改寫：內容、安裝位置、收回修改的作法；不部署
└── project-supervisor/              # 對應到 bot 的資料夾
    ├── SOUL.md
    └── skills/
        └── sdd-watch/
            ├── SKILL.md             # 英文
            ├── README.md            # 繁體中文簡述
            └── scripts/check.py
tools/
├── deploy.py                        # bot 部分、差異輸出
├── setup.sh                         # 只更新註解
└── setup.ps1                        # 只更新註解
tests/
├── conftest.py                      # 暫存家目錄內的假 bot、bot 的來源與目標
├── unit/
│   ├── test_deploy.py               # 既有行為；沒有 Orca 時多一行 skipped
│   ├── test_deploy_agy.py           # 同上
│   ├── test_deploy_orca.py          # 新增：bot 部分與跨部分的行為
│   ├── test_orca_bot.py             # 新增：入庫內容與 check.py
│   └── test_repo_layout.py          # 更新：orca/ 現在會部署
└── e2e/
    ├── _common.py                   # 來源 repo 加上 orca/
    ├── test_setup_sh.py             # 新增有 bot 的安裝與移除
    └── test_setup_ps1.py
.gitignore                           # sdd-watch 的 state.json
README.md                            # bot 的內容、安裝位置、衝突與移除
```

**Structure Decision**: 依 plan input 的 constraint 維持 `claude/`、`agy/`、`orca/`。`orca/` 下以 bot 命名的資料夾直接對應目標資料夾的相對路徑，
`orca/README.md` 在它之外，所以不會被部署。CI 設定不需要修改。
