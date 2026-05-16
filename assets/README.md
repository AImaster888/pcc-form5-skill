# assets/

放 README.md 引用的截圖、GIF 動畫等。

## 建議內容

| 檔名 | 內容 |
|---|---|
| `preview.png` | 產出的監造報表 docx 截圖（首頁） |
| `demo.gif` | Claude Code 對話過程到產出 docx 的螢幕錄影 |
| `workflow.png` | 流程圖（已有 ASCII 版在 `使用說明.md`，可換 PNG） |

## 怎麼補上截圖

1. 跑 `python scripts/fill_report.py daily/example-2026-05-17.json`
2. 用 Word 開 `daily/監造報表_2026-05-17.docx`
3. 截整頁畫面（Windows: Win+Shift+S 框選），存為 `assets/preview.png`
4. README.md 內 `![預覽](assets/preview.png)` 就會自動顯示
