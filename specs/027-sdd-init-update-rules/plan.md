# Implementation Plan: sdd-init 與 sdd-update 改為純規則

**Branch**: `027-sdd-init-update-rules` | **Date**: 2027-01-02 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/027-sdd-init-update-rules/spec.md`，以及 [plan-input.md](./plan-input.md)

## Summary

把 `/sdd-init` 與 `/sdd-update` 各改成一份規則文件，直接在專案內執行官方的 `specify-cli`，以 git 保護與比對：

- 導入：`init` 加 `integration install agy`。
- 更新：`integration upgrade` 已有的、`install` 缺少的，再以 `workflow remove` 加 `init` 更新內附的 workflow。
  只用 `init` 與 `install` 會讓 agy 停在舊版（[research.md](./research.md) R3）。
- 工作區不乾淨或有同名檔案就停止；完成後以 git 列出變動，維護者自行提交。
- 刪除兩支腳本（約 2000 行）與它們的測試、兩個 CI job。

## Technical Context

**Language/Version**: Markdown 規則；沒有程式

**Primary Dependencies**: 官方 `specify-cli` 的最新穩定版（規劃時是 1.5.1），由 `uv tool run` 執行；`git`

**Storage**: N/A，不保存自己的紀錄（見 [data-model.md](./data-model.md)）

**Testing**: `uv run --with pytest --with pytest-xdist pytest -n auto`；規則本身不寫自動測試，以 [quickstart.md](./quickstart.md) 驗證

**Target Platform**: Linux 與 Windows；Claude 與 agy

**Project Type**: agent skill（規則文件）

**Performance Goals**: 無特別要求

**Constraints**: 不含自己的程式；不提交、不還原；不手寫 Spec Kit 的檔案；實作期間只在暫存目錄試用，不對真正的家目錄部署

**Scale/Scope**: 兩個 skill；一位維護者的數個專案

沒有未解的 NEEDS CLARIFICATION。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | 檔案全由官方指令產生；index 只記錄執行權限。唯一自己建立的 `.specify/.gitattributes` 以檔內註解與 README 標明（research R6） | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 兩個平台的指令相同，都用 `sh` 腳本；刪除這兩個 skill 檢查用詞的測試；Windows 由 quickstart 驗證 | 通過 | 通過 |
| III. 保護既有檔案 | 有同名檔案或未進 git 的檔案就停止；維護者的修改已提交，可取回；已是最新版時不變動 | 通過 | 通過 |
| IV. 先確認再寫入 | 不產生 constitution 或 spec；更新後檢查兩者沒有變動 | 通過 | 通過 |
| V. 個人使用、repo 公開 | 沒有選項與參數；文件不含機器專屬路徑 | 通過 | 通過 |
| VI. 文件語言 | `SKILL.md` 為英文，README 與本 spec 的文件為繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | 刪除 script，不新增；官方工具以 uv 執行 | 通過 | 通過 |
| VIII. SDD 流程與監督分層 | 兩家使用同一份規則，一次處理兩家的 Spec Kit | 通過 | 通過 |
| IX. 程式與規則的分界 | 不符合寫成程式的任何一項，所以改為規則；不新增也不保留程式；比對與還原直接用 git 與官方工具（research R8） | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/027-sdd-init-update-rules/
├── plan-input.md        # 既有，不修改
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── skills.md        # 兩個 skill 的步驟、停止條件與回報
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
claude/skills/
├── sdd-init/
│   ├── SKILL.md                 # 改寫
│   ├── README.md                # 改寫
│   └── scripts/sdd_init.py      # 刪除
├── sdd-update/
│   ├── SKILL.md                 # 改寫
│   ├── README.md                # 改寫
│   └── scripts/sdd_update.py    # 刪除
└── sdd-grill/README.md          # 只改提到 .specify/sdd-init.json 的一句
tests/
├── conftest.py                  # 刪除只供被刪測試使用的輔助函式
├── unit/
│   ├── test_sdd_init.py、test_sdd_init_git.py、test_sdd_init_skill.py   # 刪除
│   ├── test_sdd_update.py、test_sdd_update_skill.py                     # 刪除
│   └── test_sdd_skills_agents.py                                        # 用詞檢查不再涵蓋這兩個 skill
├── integration/test_sdd_init_real.py、test_sdd_update_real.py           # 刪除
└── e2e/test_cross_platform.py、test_cross_platform_update.py            # 刪除
.github/workflows/ci.yml         # 刪除兩個 cross-platform job，保留兩個平台的 test
.specify/sdd-init.json           # 刪除：舊工具的紀錄，不是 Spec Kit 的檔案
README.md                        # 導入、更新與現況說明
```

**Structure Decision**: 不新增目錄或模組。`sdd-drive`、`sdd-grill` 與 `sdd-rebuild` 的程式只在訊息中提到這兩個指令，
不使用它們的程式，所以不必修改。`tools/deploy.py` 更新時會自動移除家目錄中已刪除的腳本，也不必修改。
