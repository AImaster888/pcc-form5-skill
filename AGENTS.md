# 監造報表自動填表（給 OpenAI Codex CLI 的入口）

> Codex 啟動時自動讀取本檔。**完整流程只有一份，在 `SKILL.md`**——先把它整份讀完再開始，
> 本檔只列 Codex 環境的差異，不重複內容（重複兩份必然 drift）。

## 觸發條件

使用者輸入「監造報表」「監造日報」「填監造表」「今日監造」「pcc-form5-skill」
→ 讀 `SKILL.md` 照著做。「本週工作表」「週進度」等 → 同檔的 weekly-progress 段。

## Codex 環境差異（讀 SKILL.md 時套用這三條）

1. **路徑**：SKILL.md 裡的 `<PROJECT_PATH>` 一律當成 repo 根目錄（Codex 在 repo 根目錄啟動），
   例：`python scripts/fill_report.py daily/2026-05-17.json`。
2. **提問方式**：SKILL.md 說用 `AskUserQuestion` 的地方，改用純文字逐題問，例如：

   ```
   今天的內容請依序回答（沒有就回「無」或「略」）：
   1. 天氣（上午/下午）：
   2. 預定/實際進度%：
   3. 一、工程進行情況：
   ```

3. **markdown link**：回報輸出檔時直接給相對路徑即可。

其餘規則（欄位表、驗證協議、判斷準則、資料紅線）與 Claude Code 完全相同，
一律以 `SKILL.md` 與 `docs/` 為準。

## 安裝（Codex）

```powershell
git clone https://github.com/AImaster888/pcc-form5-skill.git
cd pcc-form5-skill
.\setup.ps1   # 裝依賴＋初始化 project.json＋重建範本；Codex 不需要 skill 註冊步驟
codex
```
