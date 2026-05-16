---
name: pcc-form5-skill
description: 把使用者用語音或文字提供的當日工地摘要，自動生成公共工程監造報表（附表五）docx 檔。當使用者說「監造報表」、「監造日報」、「填監造表」、「今日監造」、「pcc-form5-skill」時觸發。
---

# 監造報表自動填表 (pcc-form5-skill)

把使用者口述／打字的當日工地摘要，轉成 docx 監造報表（附表五）。

> **路徑說明**：此檔案內的 `<PROJECT_PATH>` 是占位符，安裝時由 `setup.ps1` 自動換成 repo 的實際絕對路徑。詳見 README.md。

## 安裝（Claude Code）

1. clone repo：`git clone https://github.com/<user>/pcc-form5-skill.git <PROJECT_PATH>`
2. 在 repo 根目錄執行 `.\setup.ps1`，會自動：
   - 替換本檔案內所有 `<PROJECT_PATH>` 為實際路徑
   - 複製到 `C:\Users\<你的帳號>\.claude\skills\pcc-form5-skill\SKILL.md`
3. 重啟 Claude Code，輸入「監造報表」即觸發。

## 專案資源位置

- 範本：`<PROJECT_PATH>\templates\監造報表_範本.docx`
- 固定欄位設定：`<PROJECT_PATH>\project.json`
- 填表腳本：`<PROJECT_PATH>\scripts\fill_report.py`
- 當日 JSON 與輸出 docx：`<PROJECT_PATH>\daily\`

## 欄位分類

**固定欄位（不要問使用者，從 `project.json` 自動帶入）**

- `project_name` — 工程名稱
- `contract_days` — 契約工期（天）
- `start_date` — 開工日期
- `planned_end_date` — 預定完工日期
- `contract_amount_original` — 原契約金額

**每日變動欄位（從使用者摘要抽取）**

| key | 說明 | 預設 / 推斷規則 |
|---|---|---|
| `date` | 報表日期（民國或西元） | 沒給就用今天 |
| `report_no` | 表報編號 | 沒給就留空 |
| `weather_am` / `weather_pm` | 上午／下午天氣 | 沒給就留空 |
| `progress_planned` | 預定進度% | 純數字字串，例如 `"18.0"` |
| `progress_actual` | 實際進度% | 同上 |
| `extend_days` | 工期展延天數 | 沒給維持 `project.json` 的 `0` |
| `actual_end_date` | 實際完工日期 | 通常未完工，留空 |
| `change_count` | 契約變更次數 | 沒給就 `0` |
| `contract_amount_changed` | 變更後契約金額 | 沒變更就留空 |
| `section1` | 一、工程進行情況 | 條列項目，用 `\n` 分行 |
| `section2` | 二、監督依設計圖說 | 自由文字 |
| `section3` | 三、查核材料規格及品質 | 自由文字 |
| `section4_check` | 四之一、施工廠商**施工前檢查**辦理情形（廠商開工前的自主安衛檢查） | 有施工才勾：`"完成"` / `"未完成"` / `""`（空＝兩格 □）。**當日無施工就不勾**，由 `section4_check_note` 寫「無」 |
| `section4_check_note` | 四之一勾選欄下方備註 | 一般留空；**休息日／無施工自動填「無」** |
| `section4_other` | 四之二、其他安衛督導事項（廠商檢查以外的安衛事項，例如：個人防護具、施工區圍籬、警示標誌、現場巡查發現） | 使用者沒提就留空 |
| `section5` | 五、其他約定監造事項。**對應契約裡監造範圍內未涵蓋於一～四的事項**，例如：<br>・重要事項紀錄（重大會議、現勘、變更協商）<br>・主辦機關指示（業主交辦事項、變更通知）<br>・通知廠商辦理事項（補件、改善要求、停工通知）<br>・其他配合事項（鄰房協調、夜間施工通報） | 使用者沒提或回「無」→ 自動填「無」 |
| `rest_day` | 休息日旗標 | `true` 時自動填入所有無施工預設值 |

（簽章欄不由系統填，使用者列印後手簽。即使輸入 JSON 有 `signature` 也會被忽略。）

## 休息日快速處理

使用者說「休息」、「今天休息」、「無施工」、「假日」、「星期日」等字眼時，**不需逐項詢問一～五段**，直接：

1. 確認日期與表報編號
2. 在 JSON 加入 `"rest_day": true`
3. `fill_report.py` 自動填入：
   - 一、`本日休息，無施工。`
   - 二、`本日無施工。`
   - 三、`本日無材料查核。`
   - 四之一勾選：留白（□完成 □未完成）
   - 四之一備註欄：`無`
   - 四之二：`無`
   - 五、`無`
4. 天氣、進度欄留空

## 工作流程

0. **判斷哪一個工程**（多工程模式必做）：
   - 先掃 `<PROJECT_PATH>\projects\` 內的 `*.json`（不含 `example-*.json`）
   - **0 個** → 用根目錄 `project.json`，daily 寫到 `daily\YYYY-MM-DD.json`
   - **1 個** → 直接用該唯一案子，不要問。daily 寫到 `daily\<id>\YYYY-MM-DD.json`
   - **2+ 個** → 用 `AskUserQuestion` 問使用者「這份是哪個案子？」，選項：
     - 每個 `projects/*.json` 各一個選項（顯示工程名稱）
     - 額外加「**新建一個案子**」
   - 使用者摘要若直接提到案號（例如「5/19 監造報表 5024」「30024 那邊...」）：
     - 若 `projects/<id>.json` 存在 → 直接套用，不問
     - 若不存在 → 問「找不到 `<id>` 這個案子的設定檔，要新建嗎？」
   - 使用者要求「新建案」（從上面選單選的、或主動說「新案子」「開新工程」等）：
     - 依序問 5 個欄位寫入 `projects/<案號>.json`：
       1. 案號（例如 `30025`、`5024`）— 將當作檔名
       2. 工程名稱（例如「OO 室內裝修案」、會跟案號合併寫成「30025 OO 室內裝修案」）
       3. 契約工期（天數）
       4. 開工日期（民國或西元都接受）
       5. 原契約金額（自由格式字串，例如「新臺幣 1,900,000 元整」）
     - 其他欄位（`actual_end_date`、`change_count`、`extend_days`、`contract_amount_changed`）預設 `""` 或 `"0"`
     - `planned_end_date` 從開工日期 + 工期天數**自動計算**，並寫進 JSON
     - 寫入後即進入當日填表流程
   - 選定／建立案子後，daily JSON 路徑為 `daily\<chosen_id>\YYYY-MM-DD.json`，產出 docx 自動進同子資料夾

1. **解析使用者摘要**：把口述／文字內容拆進對應的 key。使用者口語不會完整，遇到沒提的欄位先標記為「未填」，**不要編造**。**不要從舊的 daily JSON 沿用內容**，每次都重新問。
2. **依序詢問未填欄位**（重要）：每次啟動 skill 都必須**逐項詢問**下列欄位（已經從摘要中抽到的就不要再問），使用者回「無」、「略」、「跳過」就留空：
   1. `date`（填報日期）— 沒講就用今天
   2. `weather_am` / `weather_pm`（天氣，可一次問完）
   3. `progress_planned` / `progress_actual`（預定/實際進度%，可一次問完）
   4. `report_no`（表報編號）
   5. `section1`（一、工程進行情況）— **每天都要問，不可省略**
   6. `section2`（二、監督依設計圖說）— **每天都要問**
   7. `section3`（三、查核材料規格及品質）— **每天都要問**
   8. `section4_check`（四之一、施工廠商**施工前檢查**事項辦理情形）— 廠商**開工前的自主安衛檢查**是否完成。**只接受** `"完成"` / `"未完成"` / `""`。**當日無施工**請不要勾，留空 `""` 即可（`section4_check_note` 會自動填「無」）
   9. `section4_other`（四之二、其他安衛督導事項）— 廠商檢查以外的安衛事項（個人防護具、圍籬、警示、巡查發現等）。**每天都要問**
   10. `section5`（五、其他約定監造事項）— 監造範圍內、未涵蓋於一～四的事項。範例：**重要事項紀錄**（重大會議、現勘、變更協商）、**主辦機關指示**（業主交辦、變更通知）、**通知廠商辦理事項**（補件、改善、停工）、**其他配合事項**（鄰房協調、夜間施工通報）。**每天都要問**

   建議用 `AskUserQuestion` 工具，把相關欄位合併成同一題（例如天氣上下午、進度預定/實際）。每題給「無 / 略過」的選項。

   **一～五段（含四之一、四之二）每一項都必須詢問**。使用者第一次沒明確回答，就**再問一次**；第二次仍未回答，才留空白。

   **絕對不要填簽章欄位**。簽章由使用者列印後手簽，範本已移除 `{{signature}}` 佔位符；即使舊 JSON 有 `signature` 欄也忽略。
3. **寫入 daily JSON**：產出到對應路徑：
   - 單工程模式：`<PROJECT_PATH>\daily\YYYY-MM-DD.json`
   - 多工程模式：`<PROJECT_PATH>\daily\<project_id>\YYYY-MM-DD.json`
   
   西元年月日，若使用者給民國日期，先換成西元再命名。UTF-8（無 BOM）。`\n` 在 JSON 字串內表示換行。
4. **執行填表**：
   ```powershell
   python <PROJECT_PATH>\scripts\fill_report.py <daily_json_path>
   ```
5. **回報**：輸出檔路徑用 markdown link 給使用者，並條列剛剛填了哪些欄位（讓使用者快速核對）。**沒填的欄位也要列出來**，方便使用者列印後手寫補上。

## 解析使用者摘要的指引

- **進度數字**：使用者說「預定 18% 實際 17.5%」→ `progress_planned: "18.0"`, `progress_actual: "17.5"`。只填數字，不要帶 `%`。
- **天氣**：「上午晴下午雨」→ `weather_am: "晴"`, `weather_pm: "雨"`。整天同一天氣就兩個欄位都填。
- **日期**：使用者沒講就用今天。語意上常見：「今天」、「5/17」、「115/05/17」、「2026-05-17」都接受。
- **section1（工程進行）**：使用者通常條列幾項施工項目。每項一行，前面加 `1.` `2.` `3.` 編號。
- **section2/3/4_other/5**：使用者沒提就留 `""`。**不要硬擠內容**。
- **section4_other**：只放「其他安全衛生督導事項」的自由文字。範本內已有「□完成 □未完成」勾選欄，保留不動。

## 範例

使用者：
> 5/17，上午晴下午多雲，預定 18% 實際 17.5%，今天客廳油漆批土完成、主臥木地板鋪 50%、廚房磁磚進場。材料磁磚 200 片進場合格。安衛巡查正常。

產出 `daily\2026-05-17.json`：
```json
{
  "date": "115/05/17",
  "weather_am": "晴",
  "weather_pm": "多雲",
  "progress_planned": "18.0",
  "progress_actual": "17.5",
  "section1": "1. 客廳油漆批土完成\n2. 主臥木地板鋪設 50%\n3. 廚房磁磚進場",
  "section2": "",
  "section3": "磁磚 200 片進場，CNS 標章合格。",
  "section4_other": "現場巡查正常。",
  "section5": ""
}
```

然後執行腳本，回報輸出路徑與已填／未填欄位。

## 改固定欄位（換工程、改金額）

直接編 `<PROJECT_PATH>\project.json`。例如換新案：

```json
{
  "project_name": "OO 大樓室內裝修案",
  "contract_days": "120",
  "start_date": "115/06/01",
  "planned_end_date": "115/09/30",
  "actual_end_date": "",
  "change_count": "0",
  "extend_days": "0",
  "contract_amount_original": "新臺幣 2,500,000 元整",
  "contract_amount_changed": ""
}
```

## 注意事項

- 範本經過編輯後請勿手動覆寫 `templates\監造報表_範本.docx`。如需重建，跑 `python <PROJECT_PATH>\scripts\build_template.py`。
- 產出 docx 若被 Word 開啟會鎖檔，腳本會失敗。請先關閉 Word。
- 民國年自動換算：腳本接受 `115/05/17`（民國）或 `2026/05/17`（西元），輸出檔名一律用西元。
