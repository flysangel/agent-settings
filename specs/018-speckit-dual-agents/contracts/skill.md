# Contract: sdd-init 與 sdd-update skill 的變更

流程不變：判斷參數、執行一次 script、完整回報。沒有新的參數。`SKILL.md` 以英文撰寫，README 以繁體中文撰寫。

| 檔案 | 變更 |
|---|---|
| `sdd-init/SKILL.md` | 說明導入同時涵蓋 Claude 與 agy；回報時 MUST 包含 `Agy:` 一行；該行請維護者執行 `/sdd-update` 時 MUST NOT 自行執行 |
| `sdd-update/SKILL.md` | 說明同時更新兩家，並為只有 Claude 的專案補上 agy；回報時 MUST 包含 `Agy:` 一行 |
| 兩者的失敗說明 | 無法並存時只回報原因，MUST NOT 以其他方式安裝 agy 的部分，MUST NOT 自行執行 `specify` |
| 兩者禁止手動修改的範圍 | 涵蓋 `.claude/skills/` 與 `.agents/skills/` 的 `speckit-*` |
| `sdd-init/README.md` | 兩家的檔案位置、不需要安裝 agy、寫入失敗會還原、既有 agy skill 不受影響、只有 Claude 的專案改用 `/sdd-update` |
| `sdd-update/README.md` | 一起更新兩家、已是最新版仍會補上 agy、寫入失敗會還原 |
