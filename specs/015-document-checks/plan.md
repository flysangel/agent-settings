# Implementation Plan: 補齊 Spec Kit 對產生文件的檢查

**Branch**: `015-document-checks` | **Date**: 2026-12-29 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/015-document-checks/spec.md`

## Summary

補上三處檢查：constitution 的治理條文與同步報告、實作前的 checklist、修改 spec 之後的品質檢查。
做法沿用「SKILL.md 負責對話與判斷、uv 腳本負責可機械判斷的事」：

- `sdd_grill.py`：`verify` 檢查 constitution 是否還留有同步報告，並列出每份 spec 品質檢查的結果；提供共用的 checklist 解析函式。
- `sdd_rebuild.py`：允許確認前加入沒有來源的建議治理條文，`preview` 單獨列出它們；`verify` 沿用 sdd-grill 的檢查。
- `sdd_drive.py`：`status` 的 `next.checklists` 列出未完成的 checklist；`run` 在沒有 `--ignore-checklists` 時拒絕開始實作；
  checklist 列入受保護的檔案；work brief 說明維護者已決定。
- 三份 SKILL.md 與 README：治理條文的建議、同步報告的呈現與移除、品質檢查的重新執行、checklist 的停止與仍要繼續。

## Technical Context

**Language/Version**: Python 3.11+（由 uv 依腳本內的 inline metadata 提供）；SKILL.md 與 README.md 為 Markdown

**Primary Dependencies**: 執行期只用 Python 標準函式庫；`sdd-drive` 與 `sdd-rebuild` 沿用現有機制載入相鄰的 `sdd_grill.py`

**Storage**: 檔案。沒有新增檔案；`state.json` 與兩支腳本的 `progress.json` 的 schema 都不變

**Testing**: `uv run --with pytest pytest`。腳本以暫存目錄的真實檔案測試，子 session 以既有的 `fake_claude.py` 模擬；
SKILL.md 與 README 以內容檢查測試；對話行為依 [quickstart.md](./quickstart.md) 人工驗收。CI 在 Linux 與 Windows 執行同一指令

**Target Platform**: Linux 與 Windows 上的 Claude Code

**Project Type**: Claude Code skill（Markdown 指示 + 每個 skill 一支 Python CLI 腳本）

**Performance Goals**: `status` 只在下一步是實作時多讀該 spec 的 checklist，不增加 git 或子程序呼叫

**Constraints**: 不修改既有 spec 與 Spec Kit 的檔案；進行中的進度與紀錄更新後仍可接續；
沒有 checklist 或全部已勾選的 spec 行為不變

**Scale/Scope**: 一位維護者；每份 spec 通常 1–3 個 checklist；修改 3 個既有 skill，不新增 skill

沒有未解的 NEEDS CLARIFICATION。各項決定與理由見 [research.md](./research.md)。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 設計如何符合 | Phase 0 前 | Phase 1 後 |
|---|---|---|---|
| I. 只包裝、不修改 Spec Kit | constitution 仍由 `speckit-constitution` 產生；移除同步報告與重新驗證品質檢查都是 Spec Kit 自己規定的步驟；不修改 `speckit-*` 與範本。與 Spec Kit 的不同處（治理條文先確認、實作前由主 session 停止）在 research.md R1、R5 寫明理由 | 通過 | 通過 |
| II. Windows 與 Linux 完全對等 | 單一 Python 實作；路徑以正斜線輸出，讀檔統一換行；同一測試指令在兩平台 CI 執行 | 通過 | 通過 |
| III. 保護既有檔案 | 不修改 checklist；子 session 改動它時回報；amend 時既有條文不變；檢查都是唯讀，可重複執行 | 通過 | 通過 |
| IV. 先確認再寫入 | 建議條文列在確認摘要並標明是建議值；`sdd_rebuild.py` 拒收沒有在摘要出現過的條文 | 通過 | 通過 |
| V. 個人使用、repo 公開 | 沒有新增設定選項；輸出的 checklist 路徑與項目經過既有的機密過濾 | 通過 | 通過 |
| VI. 文件語言 | SKILL.md 與腳本為英文；README 與本 spec 的文件為繁體中文 | 通過 | 通過 |
| VII. uv 與標準函式庫 | 腳本以 `uv run` 執行，`dependencies = []`；pytest 只用於測試 | 通過 | 通過 |

沒有違反事項，不需要 Complexity Tracking。

## Project Structure

### Documentation (this feature)

```text
specs/015-document-checks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md           # 三支腳本的輸出、參數與 reason
│   └── skill.md         # SKILL.md、work brief 與 README 必須滿足的內容
├── checklists/requirements.md
└── tasks.md             # 由 /speckit-tasks 產生
```

### Source Code (repository root)

```text
home/skills/
├── sdd-grill/
│   ├── SKILL.md                 # 修改：治理條文、同步報告、品質檢查
│   ├── README.md                # 修改
│   └── scripts/sdd_grill.py     # 修改：checklist 解析、同步報告判斷、verify
├── sdd-rebuild/
│   ├── SKILL.md                 # 修改：同上
│   ├── README.md                # 修改
│   └── scripts/sdd_rebuild.py   # 修改：建議治理條文、preview、verify
└── sdd-drive/
    ├── SKILL.md                 # 修改：checklist 的停止與仍要繼續
    ├── README.md                # 修改
    └── scripts/sdd_drive.py     # 修改：status、run、受保護檔案、work brief

README.md                        # 修改：三個 skill 的說明各補一句

tests/unit/
├── test_sdd_checklists.py           # 新增：checklist 解析與同步報告判斷
├── test_sdd_drive_checklists.py     # 新增：status、run、自動接續、受保護檔案、brief
├── test_sdd_grill.py                # 修改：verify
├── test_sdd_grill_skill.py          # 修改
├── test_sdd_rebuild.py              # 修改：建議治理條文、preview、verify
├── test_sdd_rebuild_skill.py        # 修改
├── test_sdd_drive.py                # 修改：NEXT_KEYS 改變影響的既有測試
└── test_sdd_drive_skill.py          # 修改
```

**Structure Decision**: 沿用「一個 skill 一個資料夾、一支腳本」。共用函式放在 `sdd_grill.py`，因為另外兩支腳本本來就會載入它。
部署工具與 CI 設定不變。

## 實作順序的限制

1. 先完成 `sdd_grill.py` 的共用函式；`sdd_drive.py` 與 `sdd_rebuild.py` 都依賴它，之後兩者互不相依，可以平行。
2. 每支腳本先於它的 SKILL.md，避免 skill 指示使用還不存在的欄位或參數。
3. `docs/speckit-conformance-review.md`、`specs/` 的其他 spec 與它們的 checklist 不修改。
