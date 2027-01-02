# Tasks: 部署工具精簡

**Input**: `specs/026-simplify-deploy/` 的 [spec.md](./spec.md)、[plan.md](./plan.md)、[research.md](./research.md)、
[data-model.md](./data-model.md)、[contracts/cli.md](./contracts/cli.md)、[quickstart.md](./quickstart.md)

**Tests**: 包含。constitution 原則 II 要求程式有自動測試，plan.md 也列出要改寫的測試檔。

**Organization**: 依 user story 分階段。三個 story 都落在 `tools/deploy.py` 與 `tests/unit/test_deploy.py`，
這兩個檔案的任務依序執行。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可與同一階段的其他 [P] 任務同時執行（改不同的檔案，互不依賴）
- **[Story]**: 對應 spec.md 的 user story
- 路徑相對於 repo 根目錄

沒有 Setup 與 Foundational 階段：既有專案，沒有新的相依套件、模組或 CI 設定。

---

## Phase 1: User Story 1 - 一行指令安裝，重新執行就是更新 (Priority: P1) 🎯 MVP

**Goal**: 同一行指令把內容安裝到 Claude、agy 與 bot 三處，再執行就更新，並刪除 repo 已不再提供的檔案。

**Independent Test**: 在暫時的家目錄執行一次，三處與 repo 相同；改 repo 後再執行，三處跟著一致；沒有變動時再執行，
不寫入任何檔案。

- [X] T001 [US1] 改寫 `tools/deploy.py`，只留安裝與更新，仍只用標準函式庫：`deploy.main(argv, source, target)`、`scan_source`、`agy_source(source, shared, target)`、`IGNORED_NAMES` 的介面不變；任何參數都輸出 `usage: deploy.py` 並以 1 結束（research.md R10）；刪除 `remove`、`--replace`、備份、還原、另存、差異顯示、機密遮蔽、`created_dirs`、舊名稱搬遷，以及執行期對來源的檢查（R8，agy 的兩項 `SKILL.md` 改寫保留，`agy_source` 不再拒絕重複來源，`orca` 來源不再檢查 bot 的檔案）；安裝清單只讀寫 data-model.md 的 `安裝清單.path` 與 `安裝清單.sha256`，讀取規則照同一節與 R7；依 data-model.md「檔案的分類」建立、覆蓋、刪除與移出清單，不在清單內的既有檔案是衝突，該處不寫入、結束碼 2、其他處照常（R4、R6）；先刪除再寫入，每個檔案之後以暫存檔加 `os.replace` 存清單（R5），清掉空的上層資料夾（R12）；三處來源在第一次寫入前全部讀完，缺來源資料夾或讀寫失敗以 1 結束（R6）；略過條件照 R9；輸出照 contracts/cli.md，路徑以 `~/` 開頭（R13）；更新模組 docstring
- [X] T002 [US1] 重寫 `tests/unit/test_deploy.py`，並刪除 `tests/unit/test_deploy_agy.py` 與 `tests/unit/test_deploy_orca.py`（仍適用的情境併入）：三處的全新安裝、更新與刪除（含整個 skill 移除後不留空資料夾、檔案改成同名資料夾）、沒有變動時 `Already up to date.` 且內容與修改時間不變、沒有 agy／沒有 Orca／沒有 bot 的 `skipped`、`.gitkeep` 與 `__pycache__` 不部署、agy 的 `SKILL.md` 改寫（LF 與 CRLF）、清單只有相對路徑與雜湊且沒變動時不重寫、直接沿用舊格式清單且 `backups/` 與 `discarded/` 逐位元組不變、任一檔案寫入後中斷再執行即完成、傳入任何參數與缺少來源時不寫入；只用 `tests/conftest.py` 的 `env`，不使用舊名稱的輔助函式
- [X] T003 [P] [US1] 修改 `tests/unit/test_repo_layout.py`：刪除舊名稱測試與 `OLD_NAME`、`OLD_ORIGIN_LINE`；加入 research.md R8 的三項來源檢查（agy 的 plugin 來源與共用內容沒有同一個目標；改寫後的 `SKILL.md` 沒有殘留 `${CLAUDE_`；`orca/project-supervisor/` 不含 bot 的記憶、狀態或 Orca 的檔案，比對時不分大小寫，清單寫在測試內：`MEMORY.md`、`memory/`、`AGENTS.md`、`CLAUDE.md`、`bot.json`、`.agents/`、`.claude/`、`.agent-settings/`、`skills/sdd-watch/state.json`、`skills/sdd-watch/records/`）
- [X] T004 [P] [US1] 修改 `tools/setup.sh`：刪除舊名稱 `claude-settings` 的變數與衝突檢查，以及檔頭 `--replace`、`remove` 的說明；參數仍原樣傳給 `deploy.py`（contracts/cli.md「指令」）
- [X] T005 [P] [US1] 修改 `tools/setup.ps1`：與 T004 相同的刪除，包含改用舊 clone 資料夾的處理；參數與結束碼照舊傳遞

**Checkpoint**: `tests/unit/test_deploy.py` 與 `tests/unit/test_repo_layout.py` 通過。端對端測試到 T011、T012 才更新。

---

## Phase 2: User Story 2 - 被改過的檔案直接覆蓋並列出 (Priority: P1)

**Goal**: 安裝後被改過的檔案直接覆蓋或刪除，各列一行，不留副本、不顯示差異。

**Independent Test**: 安裝後改一個已安裝的檔案再執行，該檔案回到 repo 版本、輸出帶 `(modified since install)`、
沒有任何新副本。

- [X] T006 [US2] 在 `tools/deploy.py` 依 data-model.md「檔案的分類」與 research.md R3 完成修改的判定：用 `安裝清單.sha256` 分辨是否改過，覆蓋與刪除改過的檔案時加 ` (modified since install)`；內容已等於 repo 版本時不寫入不列出，只補記雜湊；安裝後被刪除的檔案三處都重新建立
- [X] T007 [US2] 在 `tests/unit/test_deploy.py` 加入：三處多個改過的檔案全部覆蓋、各剛好一行、結束碼 0、沒有新副本、輸出不含檔案內容；改過且 repo 已移除的檔案刪除並標示；bot 的修改已收回 repo 時不寫入不列出；安裝後被刪除的檔案重新建立

**Checkpoint**: US1 與 US2 的測試通過。

---

## Phase 3: User Story 3 - 不覆蓋別人的檔案 (Priority: P2)

**Goal**: 任何不是本工具安裝的東西佔用安裝位置時，該處停止並列出路徑，另外兩處照常。

**Independent Test**: 在安裝位置先放同名檔案再執行，該檔案不變、路徑被列出；移走後再執行即安裝。

- [X] T008 [US3] 在 `tools/deploy.py` 補齊 research.md R6 與 data-model.md 的其餘衝突：失效的 symlink、要放檔案處是資料夾、需要資料夾處是檔案（含安裝位置與其上層；本次會刪除的自己的檔案除外）、多個同名的 bot（每個資料夾一行）；每一處先完整檢查，有衝突就列出全部 `conflict` 行與 contracts/cli.md「輸出」的說明行，總結行的規則照同一節
- [X] T009 [US3] 在 `tests/unit/test_deploy.py` 加入：三處各自有別人的同名檔案（含內容相同）時該處不寫入且清單不變、結束碼 2、另兩處安裝、處理後再執行即安裝；T008 的每一種佔用；兩個同名 bot；同一處同時有衝突與改過的檔案時只列衝突、改過的不動；清單遺失、損壞或 `status` 不是 `complete` 時既有檔案列為衝突；只有舊名稱 `claude-settings` 的安裝時列為衝突且舊資料夾不變

**Checkpoint**: 三個 story 的單元測試全部通過。

---

## Phase 4: Polish & Cross-Cutting Concerns

- [X] T010 [P] 修改 `README.md`：安裝與更新、衝突的處理、更新會覆蓋修改（bot 的修改先收回 repo）、結束碼、依 contracts/cli.md「README 的內容」的手動移除步驟、舊備份資料夾由維護者自行處理；刪除「從舊名稱 claude-settings 更新」、`--replace`、`remove` 與備份表格（research.md R15）；`tests/unit/test_sdd_drive_skill.py` 與 `tests/unit/test_claude_md.py` 讀取的段落維持原有內容
- [X] T011 [P] 修改 `tests/e2e/test_setup_sh.py`：刪除移除、取代與搬遷的情境及 `use_old_names` 的匯入；改為安裝、更新、覆蓋改過的檔案、agy 與 bot 衝突時各自處理、傳入參數回傳 1；保留缺少指令與無法連到 repo 的測試
- [X] T012 [P] 修改 `tests/e2e/test_setup_ps1.py`：與 T011 相同的情境
- [X] T013 [P] 修改 `agy/README.md`：更新安裝紀錄的說明（沒有備份）；兩個來源指向同一目標改由 `tests/unit/test_repo_layout.py` 檢查，不再是部署時停止
- [X] T014 [P] 修改 `orca/README.md`：衝突只限不是本工具安裝的檔案；bot 修改過的規則會被覆蓋並列出，要保留先收回 repo；同名 bot 超過一個時只有 bot 這一處停止；重建 bot 後執行一次安裝指令即可；刪除 `--replace`、`remove` 與備份說明
- [X] T015 在 `tests/conftest.py` 刪除 `OLD_ORIGIN`、`NEW_ORIGIN`、`Env` 的 `old_state`、`old_clone`、`make_old_install`、`make_old_clone`、`origin_of`，並在 `tests/e2e/_common.py` 刪除 `use_old_names`；其他測試共用的部分保留（在 T011、T012 之後）

---

## Dependencies & Execution Order

- US1（T001 至 T005）→ US2（T006、T007）→ US3（T008、T009）→ Polish（T010 至 T015）。
- US2 與 US3 建立在 T001 的分類與寫入流程上，且改同一組檔案，所以依序做。
- US1 內：T001 → T002；T003、T004、T005 改不同檔案，可同時做。
- T015 依賴 T002、T011、T012：它刪除的輔助函式要先沒有人使用。
- T001 之後，尚未改寫的舊測試會失敗；全套測試到 T015 完成後才要求全部通過。
- `tests/unit/test_sdd_skills_agents.py` 沒有任務：它用到的函式介面不變。CI 設定不需要修改。

## Parallel Examples

```text
# US1：T001 之後
T002  tests/unit/test_deploy.py
T003  tests/unit/test_repo_layout.py
T004  tools/setup.sh
T005  tools/setup.ps1

# Polish
T010  README.md
T011  tests/e2e/test_setup_sh.py
T012  tests/e2e/test_setup_ps1.py
T013  agy/README.md
T014  orca/README.md
```

US2 與 US3 各只有「實作、再測試」兩個依序的任務，沒有可同時做的部分。

## Implementation Strategy

1. 先完成 US1：這時已能安裝、更新，且不覆蓋清單以外的檔案。
2. 加上 US2 的修改標示，再加上 US3 的其餘衝突情況，每個 checkpoint 跑一次 `tests/unit/test_deploy.py`。
3. 三個 story 與 Polish 全部完成才合併：US1 單獨不足以發布（改過的檔案未標示、部分佔用情況尚未列為衝突）。
4. 最後執行 `uv run --with pytest --with pytest-xdist pytest -n auto`。
5. 實作與測試期間只用暫時的家目錄，不對真正的 `~/.claude`、`~/.gemini`、`~/.orca` 部署。

## Notes

以下需要維護者或 push 之後才能完成，不列為任務：

- push 之後確認 GitHub Actions 在 `ubuntu-latest` 與 `windows-latest` 全部通過。`tests/e2e/test_setup_ps1.py` 只能在
  Windows 執行。
- 合併後依 [quickstart.md](./quickstart.md)「以真的環境驗收」在 Linux 與 Windows 各做一次；先把要保留的 bot 修改收回 repo。

- [x] T016 修改 `tests/unit/test_sdd_drive.py` 的 `test_lock_is_released_when_the_holder_is_killed`：Windows CI 在 `holder.kill()` 與 `holder.wait()` 之後立刻檢查，`locked` 仍是 `True`（推定是作業系統稍晚才釋放鎖，或 `PY` 是啟動器而實際持有鎖的是它的子程序）。改為以短間隔重複檢查，最多約 30 秒，期限內變成 `False` 即通過，逾時仍為 `True` 必須失敗；先確認 `PY` 在 Windows 是否為啟動器，若是，也要確保實際持有鎖的程序會結束。只改測試，不改 `sdd_drive.py`，不略過也不刪除這項測試。完成的依據：本機該檔測試通過（Windows 由 PR 的 CI 確認，屬於合併門檻）
