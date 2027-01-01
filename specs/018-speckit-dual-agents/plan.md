# Implementation Plan: Spec Kit 同時導入 Claude 與 agy

**Branch**: `018-speckit-dual-agents` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/018-speckit-dual-agents/spec.md`，以及 [plan-input.md](./plan-input.md)

## Summary

讓 `/sdd-init`、`/sdd-update` 與 `/sdd-init remove` 同時處理 Claude 與 agy 的 Spec Kit：

- 在專案外的暫存目錄，以同一版本的官方工具先產生 Claude 的檔案，再以官方的 agy integration 加上 agy 的檔案，確認兩家可並存後才寫入專案。
- 導入紀錄標示導入範圍；既有「只有 Claude」的紀錄照常可讀，由 `/sdd-update` 補上 agy，即使已是最新版。
- 寫入中途失敗時還原到執行前的狀態，取代目前「保留一部分、下次補齊」的做法。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）

**Primary Dependencies**: 執行期只用 Python 標準函式庫、`git`、`bash` 與 `uv`；由 `uv` 執行的官方工具 `specify-cli`（最新穩定版，以 1.5.1 實測）。不需要安裝 agy

**Storage**: 檔案。導入紀錄 `.specify/sdd-init.json`，格式相容於既有紀錄（見 [data-model.md](./data-model.md)）

**Testing**: `uv run --with pytest pytest`；GitHub Actions 既有的 job 在 `ubuntu-latest` 與 `windows-latest` 執行，包含真實官方工具與跨平台 clone 的測試

**Target Platform**: Linux 與 Windows

**Project Type**: CLI 腳本與 Claude Code skill

**Performance Goals**: 導入與更新各在 120 秒內完成（沿用既有整合測試的上限）

**Constraints**: 官方檔案原樣複製，不修改；不覆蓋既有檔案；`.specify/memory/` 與 `specs/` 不動；第一次寫入前完成所有檢查；失敗時專案沒有異動

**Scale/Scope**: 一位維護者的數個專案；每個專案增加約 10 個檔案

沒有未解的 NEEDS CLARIFICATION。各項決定、實測結果與理由見 [research.md](./research.md)。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 兩家的檔案都由官方工具產生並原樣複製；`--force` 只在暫存目錄使用，刻意並存的理由寫在 spec 與 research R1 | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 同一份 Python 與同一組官方指令；兩個平台的 CI 執行真實工具與跨平台測試 | 通過 | 通過 |
| III. 保護既有檔案 | 同名檔案略過或保留；只動紀錄內且未被修改的檔案；失敗時還原；重複執行結果相同 | 通過 | 通過 |
| IV. 先確認再寫入 | 不產生或改寫 constitution 與 spec；更新不碰 `.specify/memory/` 與 `specs/` | 通過 | 通過 |
| V. 個人使用、repo 公開 | 沒有新增選項；紀錄只含專案相對路徑，不含機器路徑與機密 | 通過 | 通過 |
| VI. 文件語言 | `SKILL.md` 維持英文，README 與本 spec 的文件為繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | 兩個 script 維持 `dependencies = []`；pytest 只用於測試 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | 兩家都得到同一版本的官方 skill；`sdd-*` skill 在 agy 的提供由 020 處理 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/018-speckit-dual-agents/
├── plan-input.md        # 既有，不修改
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md           # 兩個 script 的輸出、結束碼與保證的變更
│   └── skill.md         # 兩個 skill 的說明與回報的變更
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
claude/skills/
├── sdd-init/
│   ├── SKILL.md
│   ├── README.md
│   └── scripts/sdd_init.py          # 兩步產生與並存檢查、紀錄的導入範圍、路徑範圍、還原（供兩個 script 共用）
└── sdd-update/
    ├── SKILL.md
    ├── README.md
    └── scripts/sdd_update.py        # 補上 agy 的判定、摘要、套用時使用共用的還原
tests/
├── conftest.py                      # 假的官方產出加上 agy 步驟；只有 Claude 的舊專案
├── unit/
│   ├── test_sdd_init.py             # 兩家的導入與移除、無法並存、還原、既有格式的紀錄
│   ├── test_sdd_init_git.py         # 初始 commit 包含兩家；git add 指令
│   ├── test_sdd_init_skill.py
│   ├── test_sdd_update.py           # 補上 agy、一起更新、保留改過的檔案、還原、被強制結束後完成
│   └── test_sdd_update_skill.py
├── integration/
│   ├── test_sdd_init_real.py        # 真實工具：兩家 skill 相同、不需要 agy、移除後復原
│   └── test_sdd_update_real.py      # 真實工具：只有 Claude 的舊版與最新版都補上 agy
└── e2e/
    ├── test_cross_platform.py       # 另一個平台 clone 後兩家的檔案都可用
    └── test_cross_platform_update.py
README.md                            # 提到 Spec Kit 導入範圍之處加上 agy（如有）
```

**Structure Decision**: 沿用現有結構，只修改兩個既有 skill，不新增模組。共用的產生、檢查與還原放在 `sdd_init.py`，
`sdd_update.py` 依既有做法載入它。CI 設定不需要修改。
