# sdd-update

以 [Spec Kit](https://github.com/github/spec-kit) 官方工具，把目前專案的 Spec Kit 更新到當下最新的穩定版，
Claude 與 agy 兩家都能使用。這個 skill 只有一份規則文件，不含自己的程式。

## 用途與啟動限制

只由維護者啟動。Claude 與 agy 用同一個指令 `/sdd-update`；`agy` 在 `PATH` 上時，`tools/deploy.py` 會把這個 skill
安裝到 agy。更新本身不需要安裝 agy。

Claude 以 skill 的設定限制只能由你啟動；agy 沒有這種設定，只能靠 skill 內的規則在開始前確認是你要求的，
因此保證程度較 Claude 低。

## 用法

```text
/sdd-update
```

沒有任何參數：一律以執行當下的最新穩定版為目標，不能指定版本，也不能降版。給了參數時只說明用法並停止。

## 前置需求

- 專案是 git repository，工作區沒有未提交的變更（含未追蹤的檔案），且已有 Spec Kit。
- `uv`、`git` 與網路。
- Windows 執行 Spec Kit 的腳本需要 Git Bash（隨 Git for Windows 安裝）。

## 會停止的情況

下列情況不會更新專案：

- 不是 git repository（不會代為建立），或工作區有未提交的變更。
- 沒有 `.specify/integration.json`。專案沒有任何 Spec Kit 檔案時，請改用 `/sdd-init`。
- 尚未安裝的那一家已有 `speckit-*` 資料夾（避免覆蓋你自己的同名 skill）。
- 有 Spec Kit 的檔案沒有進 git，更新後會取不回；請先提交或取消忽略。
- 專案的 Spec Kit 版本比最新穩定版還新。

任何指令失敗時，回報它的訊息並停止，不重試、不改用其他方式、也不自動還原；已寫入的變動由你以 git 還原。

## 做了什麼

- 以官方工具更新已安裝的家，並補上缺少的那一家。只有一家的專案即使版本已是最新，也會補上另一家。
- 版本已是最新且兩家都有時，只回報版本，不變動任何檔案。
- `git check-attr` 顯示 `.specify/scripts/bash/common.sh` 的換行不是 `lf` 時，建立 `.specify/.gitattributes`。
  它是這個 skill 自己建立的，不是 Spec Kit 的檔案。已有這個檔案時不修改，只回報要加入的那一行。
- 以 `git add --chmod=+x` 把 `.specify/scripts/bash/*.sh` 的執行權限加入暫存區，讓另一個平台不必重新導入。
- 完成後回報版本變化與全部變動的檔案。
- **不提交、不 push、不還原**，也不替你合併修改。請檢視後自行提交。

## 找出並取回你的修改

更新會覆蓋你改過的 Spec Kit 檔案。回報會指出其中哪些是你改過的；因為更新前的內容都已提交，提交更新前可以這樣查看：

```text
git diff HEAD -- <檔案>    # 比較新舊內容
git show HEAD:<檔案>       # 取得舊內容
```

要保留哪些修改由你決定。`.specify/workflows/` 裡的修改不會特別標出，只會出現在變動清單。

## 其他

- constitution（`.specify/memory/constitution.md`）與 `specs/` 不應因更新而改動；若有變動，會指出檔案並提醒你還原。
- `.specify/sdd-init.json` 與 `.specify/sdd-update/` 是舊版 skill 留下的，可以自行刪除。
- 沒有移除功能；要拿掉 Spec Kit，請用 git 還原或自行刪除。
