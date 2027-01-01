# Implementation Plan: 其餘 SDD skill 可在 agy 使用

**Branch**: `020-sdd-skills-agy` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/020-sdd-skills-agy/spec.md`，以及 [plan-input.md](./plan-input.md)

## Summary

五個 SDD skill 維持 `claude/skills/` 一份來源，部署工具同時把它們放進 agy 的 plugin：

- 兩家的工具差異集中在每份 `SKILL.md` 的 `Agent differences` 一節，其餘規則與流程共用。
- 實測 agy 遇到 `disable-model-invocation: true` 會完全隱藏 skill，也不展開 `${CLAUDE_SKILL_DIR}`（[research.md](./research.md) R1），
  所以部署到 agy 時只改寫這兩處。「只由維護者啟動」改以 skill 內的規則保證，Claude 的限制不變。
- 腳本補上兩家需要的部分：檢查自己那一家的 Spec Kit、不依賴 heredoc 的儲存方式，以及顯示由誰佔用。
- 進度與紀錄的格式不變，兩家直接接續。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；skill 為 Markdown

**Primary Dependencies**: 執行期只用 Python 標準函式庫、`git` 與 `uv`。agy 1.6.7 為實測版本，只在 `PATH` 上有它時部署

**Storage**: 檔案。新增不入庫的 `draft.json` 與 `test-run.json`，既有格式不變（見 [data-model.md](./data-model.md)）

**Testing**: `uv run --with pytest pytest`；GitHub Actions 既有的 job 在 `ubuntu-latest` 與 `windows-latest` 執行。測試不啟動任何模型

**Target Platform**: Linux 與 Windows

**Project Type**: CLI 腳本、Claude Code skill 與 agy plugin

**Performance Goals**: `check`、`status` 與 `save` 維持現在的速度，在本 repo 規模的專案各在 5 秒內完成

**Constraints**: Claude 的安裝結果與 `claude/` 逐位元組相同；不修改 agy 的全域檔案；不修改 Spec Kit 的檔案；實作期間不重新部署（research R14）

**Scale/Scope**: 5 份 SKILL.md 與 README、3 支 skill 腳本、1 支部署工具；一位維護者、兩家 agent

沒有未解的 NEEDS CLARIFICATION。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 兩家都使用官方產生的 `speckit-*`；缺少時請維護者執行 `/sdd-update`，不複製另一家的檔案 | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | agy 以檔案儲存進度，不依賴 heredoc；安裝路徑在 bash、PowerShell 與 cmd 都能使用；兩個平台的 CI 執行相同測試 | 通過 | 通過 |
| III. 保護既有檔案 | 沿用部署工具的衝突、備份與移除規則；腳本只刪除自己資料夾內固定名稱的檔案 | 通過 | 通過 |
| IV. 先確認再寫入 | 確認時機由同一份內容規定；agy 傳回的空白答案不算確認 | 通過 | 通過 |
| V. 個人使用、repo 公開 | 絕對路徑只寫入安裝結果，不入庫；草稿讀取後一律刪除，不留下機密值 | 通過 | 通過 |
| VI. 文件語言 | SKILL.md 為英文，README 與本 spec 的文件為繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | 不新增依賴；pytest 只用於測試 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | 五個 skill 在兩家都可用；從 agy 啟動就只派 agy 的 subagent；`sdd-drive` 不啟動模型；bot 只列為選項 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。agy 無法以設定限制啟動方式，是 spec Assumptions 已接受的差異。

## Project Structure

### Documentation (this feature)

```text
specs/020-sdd-skills-agy/
├── plan-input.md        # 既有，不修改
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── deploy.md        # 部署到 agy 的來源、目標與改寫
│   ├── cli.md           # 三支 skill 腳本的介面變更
│   └── skills.md        # 五份 SKILL.md 與 README 的內容
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
tools/deploy.py                          # 部署 skill 到 agy 的 plugin，並改寫 SKILL.md
claude/
├── CLAUDE.md                            # 刪除「SDD skill 目前只在 Claude 提供」
└── skills/
    ├── sdd-init/{SKILL.md,README.md}
    ├── sdd-update/{SKILL.md,README.md}
    ├── sdd-grill/{SKILL.md,README.md,scripts/sdd_grill.py}        # check --agent、save --draft
    ├── sdd-rebuild/{SKILL.md,README.md,scripts/sdd_rebuild.py}    # 同上，並略過舊專案的 .agents/
    └── sdd-drive/{SKILL.md,README.md,scripts/sdd_drive.py}        # test --agent、holder
agy/
├── README.md                            # 加上 skills/ 與改寫的說明
└── plugins/agent-settings/plugin.json   # 說明與版本
README.md
tests/unit/
├── test_sdd_skills_agents.py            # 新增：五份 SKILL.md 的共同規則與工具名稱的位置
├── test_deploy_agy.py                   # skill 的部署、改寫、停止、更新與移除
├── test_repo_layout.py                  # 安裝結果的預期內容
├── test_claude_md.py                    # 前言不再限定 Claude
├── test_sdd_grill.py、test_sdd_rebuild.py、test_sdd_rebuild_scan.py、test_sdd_drive.py   # 腳本介面與兩家接續
└── test_sdd_*_skill.py                  # 各 skill 的內容
```

**Structure Decision**: 沿用現有結構，不新增模組或第二份 skill。`sdd_rebuild.py` 與 `sdd_drive.py` 仍載入相鄰的 `sdd_grill.py`，
部署到 agy 後相對位置相同。`sdd-rebuild` 依賴 `sdd_grill.py` 的檢查函式，所以先改 `sdd-grill`；部署、`sdd-drive` 與 `sdd-init`、`sdd-update`
彼此不改同一檔案。`sdd_init.py` 與 `sdd_update.py` 已支援兩家（018），不需要修改。CI 設定不變。
