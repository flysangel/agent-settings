# Implementation Plan: agy 的全域設定與部署

**Branch**: `017-agy-settings` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/017-agy-settings/spec.md`，以及 [plan-input.md](./plan-input.md)

## Summary

讓 agy 套用與 Claude 相同的個人偏好、攔截 agy worker 的 push，並由同一個指令安裝、更新與移除：

- agy 的設定包成 plugin `agent-settings`，部署到 `~/.gemini/config/plugins/agent-settings/`，不動 agy 既有的全域檔案。
- 共用偏好只有 `claude/CLAUDE.md` 一份來源，原樣部署成 plugin 的規則檔；兩家不同之處在文件內標明。
- plugin 的 `PreToolUse` hook 在呼叫者是 worker 時拒絕 push 並說明原因；維護者直接使用時不攔截。
- `tools/deploy.py` 改為處理多個部分：先規劃全部，任一部分有衝突就都不寫入；沒有 agy 時略過並說明。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；JSON 與 Markdown 設定檔

**Primary Dependencies**: 執行期只用 Python 標準函式庫、`git` 與 `uv`；agy 是選用的，以 1.6.7 實測

**Storage**: 檔案。每個部分各有一份安裝紀錄，格式不變（見 [data-model.md](./data-model.md)）

**Testing**: `uv run --with pytest pytest`；GitHub Actions 既有的 `test` job 在 `ubuntu-latest` 與 `windows-latest` 執行同一指令

**Target Platform**: Linux 與 Windows

**Project Type**: CLI 部署工具與設定檔內容

**Performance Goals**: hook 在每次執行指令前啟動一次，應遠低於 30 秒的 timeout；部署沒有可察覺的變慢

**Constraints**: 目錄依 plan input 分成 `claude/`、`agy/`、`orca/`；不修改 agy 既有的全域檔案；規則檔小於 24,000 bytes；
hook 出錯時 agy 會放行，不能當成唯一的防線；自動測試不依賴 agy 或它的帳號

**Scale/Scope**: 一位維護者的數台機器；部署到 agy 的檔案共 4 個

沒有未解的 NEEDS CLARIFICATION。各項決定、實測結果與理由見 [research.md](./research.md)。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 不涉及 Spec Kit 產生的檔案與 `speckit-*` skill | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 部署與攔截都只有一份 Python；hook 的同一行指令由兩個平台的 shell 執行並在 CI 測試 | 通過 | 通過 |
| III. 保護既有檔案 | 獨立的 plugin 資料夾與安裝紀錄；任一部分衝突時都不寫入；沿用既有的備份與還原；重複執行結果相同 | 通過 | 通過 |
| IV. 先確認再寫入 | 不涉及產生 constitution 或 spec 的 skill | 通過 | 通過 |
| V. 個人使用、repo 公開 | 沒有新增使用者選項；路徑以 `~` 表示；拒絕的原因不含指令原文，避免洩漏網址中的憑證 | 通過 | 通過 |
| VI. 文件語言 | README 與本 spec 的文件為繁體中文；沒有新增 skill | 通過 | 通過 |
| VII. uv 與標準函式庫 | `deploy.py` 與 `block_push.py` 都以 `uv run` 執行，`dependencies = []`；pytest 只用於測試 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | 個人偏好兩家相同；worker 的 push 被攔截，是否發生 push 仍由 `sdd-drive` 驗收；agy 的 SDD skill 依 spec 由 020 處理 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/017-agy-settings/
├── plan-input.md        # 既有，不修改
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md           # 安裝指令的輸出與結束碼
│   └── push-guard.md    # hook 與派工方的介面
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
claude/
└── CLAUDE.md                    # 標明兩家不同之處；兩家共用的唯一來源
agy/
├── README.md                    # 改寫：內容、安裝位置、攔截與限制；不部署
└── plugins/
    └── agent-settings/
        ├── plugin.json
        ├── hooks.json
        └── hooks/
            └── block_push.py
orca/                            # 不變
tools/
└── deploy.py                    # 多個部分、先規劃再套用、略過 agy；setup 腳本只更新註解
tests/
├── conftest.py                  # 假的 agy、受控的 PATH、agy 的來源與目標
├── unit/
│   ├── test_deploy.py           # 既有行為維持通過
│   ├── test_deploy_agy.py       # 新增：agy 部分與跨部分的行為
│   ├── test_agy_plugin.py       # 新增：plugin 檔案、規則檔限制、以真實指令執行 hook
│   ├── test_claude_md.py        # 新增兩家差異的標示
│   └── test_repo_layout.py      # 更新：agy/ 現在會部署
└── e2e/
    ├── _common.py               # 來源 repo 加上 agy/
    ├── test_setup_sh.py         # 新增兩部分的安裝與移除
    └── test_setup_ps1.py
README.md                        # agy 的內容、安裝位置、衝突與移除
```

**Structure Decision**: 依 plan input 的 constraint 維持 `claude/`、`agy/`、`orca/`。agy 專用的檔案依目標的相對路徑放在 `agy/plugins/`，
共用偏好留在 `claude/CLAUDE.md`，由 `deploy.py` 對應到 agy 的規則檔，不在 `agy/` 重複存放。CI 設定不需要修改。
