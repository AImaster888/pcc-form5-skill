# -*- coding: utf-8 -*-
"""一次性：將原始範本插入 Jinja 佔位符，輸出到 templates/監造報表_範本.docx。"""
import sys, io, os
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# 自動偵測 repo 根目錄
ROOT = Path(__file__).resolve().parent.parent
SRC = str(ROOT / "templates" / "附表五_公共工程監造報表.docx")
DST = str(ROOT / "templates" / "監造報表_範本.docx")

# 自動填入欄位的字色（demo 才看得出來自動化做了什麼）
# 深藍：project.json 的固定欄位（工程名稱、工期、契約金額等）
# 深綠：每日 daily JSON 的變動欄位（天氣、進度、五大段、勾選等）
PROJECT_COLOR = RGBColor(0x1F, 0x4E, 0x79)  # 深藍, 文字 2
DAILY_COLOR = RGBColor(0x54, 0x82, 0x35)    # 深綠, 輔色 6, 較深 25%


def _style_run(run, size_pt=None, color=None):
    if size_pt is not None:
        run.font.size = Pt(size_pt)
    if color is not None:
        run.font.color.rgb = color


def append(cell, text, size_pt=None, color=None):
    """在 cell 最後段落追加一個 run，保留原有格式。可指定字級與字色。"""
    r = cell.paragraphs[-1].add_run(text)
    _style_run(r, size_pt, color)
    return r


def set_align_left(cell):
    for p in cell.paragraphs:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT


def replace_paragraph(p, new_text, size_pt=None, color=None):
    """清空段落中所有 run，再寫入新文字（用第一個 run 的格式當基底）。"""
    runs = p.runs
    if not runs:
        r = p.add_run(new_text)
        _style_run(r, size_pt, color)
        return
    runs[0].text = new_text
    _style_run(runs[0], size_pt, color)
    for r in runs[1:]:
        r.text = ""


def main():
    d = Document(SRC)

    # --- 頁首段落（DAILY：表報編號、天氣、日期）---
    for p in d.paragraphs:
        t = p.text
        if t.startswith("表報編號："):
            replace_paragraph(p, "表報編號：{{report_no}}", color=DAILY_COLOR)
        elif t.startswith("本日天氣："):
            replace_paragraph(
                p,
                "本日天氣：上午：{{weather_am}}  下午：{{weather_pm}}    "
                "填報日期：{{date_year}} 年 {{date_month}} 月 {{date_day}} 日(星期{{weekday}})",
                color=DAILY_COLOR,
            )

    t = d.tables[0]

    # R0 工程名稱（PROJECT）
    set_align_left(t.rows[0].cells[1])
    append(t.rows[0].cells[1], "{{project_name}}", size_pt=12, color=PROJECT_COLOR)

    # R1 契約工期 / 開工 / 預定完工 / 實際完工（PROJECT）
    c = t.rows[1].cells[1]
    replace_paragraph(c.paragraphs[0], "{{contract_days}} 天", size_pt=12, color=PROJECT_COLOR)
    append(t.rows[1].cells[3], "{{start_date}}", size_pt=12, color=PROJECT_COLOR)
    append(t.rows[1].cells[5], "{{planned_end_date}}", size_pt=12, color=PROJECT_COLOR)
    append(t.rows[1].cells[7], "{{actual_end_date}}", size_pt=12, color=PROJECT_COLOR)

    # R2 契約變更次數 / 工期展延 / 原契約金額（PROJECT）
    replace_paragraph(t.rows[2].cells[2].paragraphs[0], "{{change_count}} 次", size_pt=12, color=PROJECT_COLOR)
    replace_paragraph(t.rows[2].cells[5].paragraphs[0], "{{extend_days}} 天", size_pt=12, color=PROJECT_COLOR)
    append(t.rows[2].cells[7], "{{contract_amount_original}}", size_pt=12, color=PROJECT_COLOR)

    # R3 預定進度 / 實際進度（DAILY） / 變更後契約金額（PROJECT）
    append(t.rows[3].cells[1], "{{progress_planned}}", size_pt=12, color=DAILY_COLOR)
    append(t.rows[3].cells[5], "{{progress_actual}}", size_pt=12, color=DAILY_COLOR)
    append(t.rows[3].cells[7], "{{contract_amount_changed}}", size_pt=12, color=PROJECT_COLOR)

    # R5/R7/R9 一～三段（DAILY）
    append(t.rows[5].cells[0], "{{section1}}", size_pt=12, color=DAILY_COLOR)
    append(t.rows[7].cells[0], "{{section2}}", size_pt=12, color=DAILY_COLOR)
    append(t.rows[9].cells[0], "{{section3}}", size_pt=12, color=DAILY_COLOR)

    # R11 四、安衛事項（DAILY）
    r11 = t.rows[11].cells[0]
    box_count = 0
    for run in r11.paragraphs[0].runs:
        while "□" in run.text and box_count < 2:
            placeholder = "{{box_done}}" if box_count == 0 else "{{box_undone}}"
            run.text = run.text.replace("□", placeholder, 1)
            # 把含 placeholder 的 run 也上色
            run.font.color.rgb = DAILY_COLOR
            box_count += 1
    # （一）下方備註欄
    note_run = r11.paragraphs[1].add_run("{{section4_check_note}}")
    note_run.font.color.rgb = DAILY_COLOR
    append(r11, "{{section4_other}}", size_pt=12, color=DAILY_COLOR)

    # R13 五、其他約定監造事項（DAILY）
    append(t.rows[13].cells[0], "{{section5}}", size_pt=12, color=DAILY_COLOR)

    # R14 監造單位簽章：永遠保持空白，使用者列印後手簽，不接受任何 JSON 輸入

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    d.save(DST)
    print(f"OK -> {DST}")


if __name__ == "__main__":
    main()
