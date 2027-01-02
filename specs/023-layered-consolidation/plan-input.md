<!-- Created by sdd-grill or sdd-rebuild; you may edit it. One item per line: "- [constraint] ..." must be followed by
the plan, "- [not-a-constraint] ..." is only for its reference. Never write secret values here. -->

# Plan input

- [constraint] 共用程式放在 claude/lib/，分成 L1 基礎（安全寫檔、專屬資料夾、草稿、git、輸出、機密偵測）與 L2 規則（spec 編號、任務與 checklist 解析、plan-input、Spec Kit 狀態、受保護檔案）；L3 是各腳本，L4 是 SKILL.md、README 與 SOUL.md
- [constraint] 只抽出共用部分，每個 skill 維持一支腳本，不把腳本拆成多個檔案
- [constraint] claude/lib/ 部署到 ~/.claude/lib/，也部署到 agy plugin 內與 skills/ 同層的 lib/；bot 使用 ~/.claude/lib/
- [constraint] bot 的 supervise.py 不再載入 sdd_drive.py 與 sdd_grill.py 的內部內容；狀態與判定只透過執行 sdd-drive 的指令取得
- [constraint] sdd-update 繼續載入 sdd-init 的腳本；tools/deploy.py 與 block_push.py 不使用 lib，deploy.py 保留自己的機密樣式並以測試比對一致
- [constraint] 依序進行，每步全部測試通過並各自 commit 才進下一步：1 固定現況、2 整理測試、3 刪除無用程式、4 部署 lib、5 抽出 L1（依 grill、rebuild、drive）、6 抽出 L2（同樣順序）、7 bot 改用 lib 後才移除跨 skill 載入、8 統一 feature.json 寫入與交付檢查、9 更新文件、10 驗收
- [constraint] 步驟 1 在任何程式改動之前，記錄全部測試（含標記 network 的測試）的清單與結果，以及各指令的輸出，作為驗收比對的基準
- [constraint] 保留 sdd-drive 的鎖、Windows 檔案共用重試與各腳本自己的 validate_progress；sdd-init 與 sdd-grill 的 content_hash 對 CR 的處理不同，不合併
- [constraint] sdd-drive 的 start 在 prepare_branch 之前檢查 .specify/feature.json 是否為 symlink
- [constraint] 載入 lib 時不在安裝位置留下 __pycache__，也不改變既有紀錄的 schema
- [not-a-constraint] 2027-01-02 盤點到的重複：相鄰腳本載入、專屬資料夾管理、utc_now/dumps/Io 各 3 份，atomic_write 與 take_draft 各 2 份，feature.json 寫入 3 份；5 個 test_sdd_*_skill.py 各有一套相同的格式檢查
- [not-a-constraint] 2027-01-02 盤點到的無用程式：sdd_rebuild.py 的 neighbour_cache、sha256_of、NOT_JSON，deploy.py 的 EXIT_MISSING，tests/conftest.py 的 run_rebuild_real、feature_id_of；刪除前要再確認一次
- [not-a-constraint] 測試會 monkeypatch 模組屬性（例如 WINDOWS、utc_now、os.replace、git），搬移函式時要一併調整
