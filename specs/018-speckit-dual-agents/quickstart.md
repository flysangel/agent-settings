# Quickstart: 驗證 Spec Kit 同時導入 Claude 與 agy

前置需求：`uv`、`git`、`bash` 與網路。除了第 5 節，不需要安裝 agy。
輸出格式見 [contracts/cli.md](./contracts/cli.md)，判定規則見 [data-model.md](./data-model.md)。

## 1. 自動測試

在專案根目錄執行，Windows 與 Linux 相同：

```text
uv run --with pytest pytest
```

預期：全部通過。沒有網路時可用 `uv run --with pytest pytest -m "not network"`，但不能取代完整測試。

以下各節的 `<repo>` 是本 repo 的路徑，都在新的暫存目錄執行。

## 2. 導入與移除（US1、US3）

```text
uv run <repo>/claude/skills/sdd-init/scripts/sdd_init.py init
uv run <repo>/claude/skills/sdd-init/scripts/sdd_init.py init
```

預期：

- 第一次列出 `.claude/skills/speckit-*` 與 `.agents/skills/speckit-*`，兩邊的 skill 名稱相同；`.specify/integration.json` 列出兩家。
- 第二次只輸出 `… is already initialized. Nothing changed.`，`git status` 沒有變化。

在一個 `.agents/skills/speckit-plan/SKILL.md` 加一行，新增自己的 `.agents/skills/mine/SKILL.md`，再執行 `sdd_init.py remove`。

預期：只留下這兩個檔案（與 repository）；改過的檔案列為 `kept`，`mine` 沒有出現在輸出中。

## 3. 補上 agy（US2）

取得只導入過 Claude 的專案（例如本 repo 在補上之前的 clone），執行：

```text
uv run <repo>/claude/skills/sdd-update/scripts/sdd_update.py
```

預期：

- 即使已是最新版，也列出新增的 `.agents/skills/speckit-*`，摘要是 `… now supports both Claude and agy …`。
- `git status` 中沒有 `.specify/memory/` 與 `specs/` 的異動。
- 再次執行時沒有任何異動。

## 4. 失敗時不留下一部分

由自動測試涵蓋：在每一種寫入步驟注入失敗，比對專案檔案與 index 是否與執行前相同；
以及以假的官方產出模擬拒絕並存、覆寫共用檔案與 skill 不一致，確認結束碼 4 且專案沒有異動。

## 5. 從 agy 使用（手動，需要 agy 與帳號）

在第 2 節導入後的專案啟動 `agy`，查看可用的 skill。

預期：列出與 Claude 相同名稱的全部 `speckit-*` skill。
