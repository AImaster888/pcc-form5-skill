# 已知陷阱與教訓（pitfalls）

> 給每一個在這個 repo 工作的 AI session。先讀完「前三名」再動手填表。
> 踩到新坑時，把教訓依文末格式補進「教訓紀錄」（規則見 docs/maintenance.md）。

## 前三名：最容易出錯的地方

### 第 1 名：腳本沒報錯 ≠ 填表成功

**現象**：`fill_report.py` 印出 `OK -> ...` 就向使用者回報「完成」，但 docx 裡欄位是空的、日期是錯的、或內容是舊版。

**為什麼會發生**：docxtpl 對「範本裡有、JSON 裡沒給」的欄位默默填空字串；改了 JSON 忘記重跑腳本時，磁碟上的 docx 還是舊內容。兩種情況腳本都回 exit 0。

**防線（已建）**：`scripts/verify_report.py` 會重算預期內容、打開實際 docx 逐欄比對、檢查 docx 是否比 JSON 舊。

**你該做的**：每次 `fill_report.py` 之後**必跑**（在 repo 根目錄執行）：

```
python scripts/verify_report.py <daily_json_path>
```

exit 0 才能回報完成。回報格式與失敗處置見 docs/verification.md。

- 正例：「fill 跑完 → verify 全 ✓ → 回報完成＋附已填/未填清單」
- 反例：「fill 印了 OK，我就跟使用者說產出成功了」←禁止

### 第 2 名：日期——民國/西元混用、雲端時區差一天

**現象**：報表日期整整差 1911 年、差一天，或檔名與內文日期不一致。

**為什麼會發生**：
1. 使用者口語「5/17」沒有年份；模型自己補年份時可能補錯格式（兩位數年 `15/05/17` 會被當民國 15 年＝西元 1926）。
2. 雲端容器（例如手機 App 的 sandbox session）時區不是台灣。`date.today()` 在台灣的晚上會回傳「昨天」。
3. 民國、西元在同一份 JSON 裡混寫。

**防線（已建）**：`fill_report.py` 對民國 100–200 年以外的日期直接報錯；沒給 `date` 時會印時區警告。

**你該做的**：
- **一律在 daily JSON 明確寫 `date` 欄位**，不要依賴「沒給就用今天」的 fallback。
- 使用者只說「5/17」→ 先確認年份語境（通常是當年度），寫成完整 `115/05/17` 或 `2026-05-17`。
- 在雲端 session、使用者說「今天」時：先印出容器時間，若接近午夜/凌晨，向使用者確認「今天是幾月幾號」。
- 正例：使用者說「今天的報表」（本機、下午）→ 直接用今天，JSON 寫明 `"date": "115/07/06"`。
- 反例：雲端 session 半夜 00:30（台灣時間）跑，JSON 不寫 date 讓腳本自己抓 → 產出昨天的報表。

### 第 3 名：欄位 key 打錯字，內容默默消失

**現象**：JSON 寫了 `secton1`（少個 i），報表「一、工程進行情況」整段空白，但產出流程一路綠燈。

**為什麼會發生**：Jinja 範本只認得正確的 key；多出來的 key 過去會被默默忽略。

**防線（已建）**：`fill_report.py` 現在對不在白名單的 key 直接報錯，並列出合法 key 清單；`date_year`、`box_done` 等計算欄位也不准手填。

**你該做的**：照錯誤訊息改 key 後重跑。合法 key 以錯誤訊息印出的「每日欄位」清單為準，不要憑記憶拼。

- 正例：報錯說 `secton1` 不合法 → 改成 `section1` 重跑。
- 反例：報錯後把該欄位整個刪掉讓腳本通過 → 內容消失，報表缺一段。

## 次要陷阱（碰到再查）

| 現象 | 處置（自己做，不要叫使用者手動處理） |
|---|---|
| `ModuleNotFoundError: docxtpl`（新環境常見） | 跑 `pip install -r requirements.txt` 後重跑。同 session 只需裝一次 |
| `PermissionError` / 無法寫入 docx | 檔案被 Word 開著。這是唯一要請使用者動手的：請使用者關閉該 Word 視窗，然後你重跑 |
| 找不到範本 `templates/監造報表_範本.docx` | 它是 gitignored 的生成物。跑 `python scripts/build_template.py` 重建 |
| PowerShell 顯示 `RemoteException` / `NativeCommandError` 但 git 其實成功 | PowerShell 5.1 把原生程式 stderr 誤判為錯誤。跑 `git status` 看實際狀態為準，不要重跑一次寫入型命令 |
| 找不到 `projects/<id>.json` | 案號拼錯或是新案。先列出 `projects/*.json` 看實際有哪些；確定是新案才走 SKILL.md 的「新建案」流程 |
| 測試留下 `projects/test9999.json` 或 `daily/test9999/` | pytest 中斷的殘留，直接刪掉即可 |
| PowerShell 5.1 沒有 `&&` | 用 `A; if ($?) { B }` |

## 教訓紀錄

> 格式（一條 ≤5 行）：`日期｜現象｜根因｜修法/防線`。新教訓往下加。
> 超過 15 條時依 docs/maintenance.md 的規則精簡合併。

- 2026-06｜私用 fork 曾在「清理範例檔」時刪掉測試依賴的檔案，CI 靜默全紅一個月沒人發現｜刪檔前沒跑 pytest｜刪任何檔前先跑 `python -m pytest tests/ -q`；現在測試已不依賴範例檔
- 2026-07｜verify_report import fill_report 後 print 炸 `I/O operation on closed file`｜兩支腳本各自用 TextIOWrapper 重包 sys.stdout，舊包裝被 GC 時關掉底層 buffer｜改用 `reconfigure(encoding="utf-8")` 就地切換，禁止再包 TextIOWrapper
- 2026-07｜CI 在 GitHub 上缺 `templates/監造報表_範本.docx` 而紅燈（本機有檔看不出來）｜範本是 gitignored 生成物，workflow 沒有重建步驟｜CI 加 `python scripts/build_template.py` 步驟；本機與 CI 環境差異要在 workflow 裡補齊
