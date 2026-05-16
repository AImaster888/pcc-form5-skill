# -*- coding: utf-8 -*-
"""fill_report.py 回歸測試。

跑法：
    pytest

或：
    python -m pytest tests/
"""
import json
import subprocess
import sys
from pathlib import Path
import pytest
from docx import Document

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "fill_report.py"


def run_fill(daily_path: Path):
    """跑 fill_report.py，回傳產出的 docx Path。"""
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(daily_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, f"fill_report 失敗:\n{result.stdout}\n{result.stderr}"
    # 從 stdout 抓輸出檔路徑
    line = result.stdout.strip().splitlines()[-1]
    assert line.startswith("OK -> "), f"stdout 格式不對: {line}"
    return Path(line.replace("OK -> ", "", 1))


def cell_text(doc, row, col=0):
    return doc.tables[0].rows[row].cells[col].text


# ─── 測試用 daily JSON：每個都寫到 tmp_path，避開 repo 內檔案 ───


@pytest.fixture
def project_json(tmp_path, monkeypatch):
    """建一個臨時 repo 鏡像，讓測試獨立於使用者的 project.json。"""
    # 因為腳本路徑寫死在 ROOT/，這裡直接用 repo 本身，但寫一個固定 project.json
    # 改採：暫存的 daily JSON 放在 tmp_path，project.json 用 repo 內的 example
    return ROOT / "project.example.json"


def write_daily(tmp_path, content: dict, name="2099-01-01.json"):
    """把 daily JSON 寫到 repo 的 daily/ 底下（fill_report 預期路徑）。
    用未來日期避免汙染使用者實際資料。"""
    daily_path = ROOT / "daily" / name
    daily_path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    return daily_path


def cleanup(daily_path: Path, output_path: Path = None):
    if daily_path.exists():
        daily_path.unlink()
    if output_path and output_path.exists():
        output_path.unlink()


def test_normal_day():
    """一般施工日：天氣、進度、五段都有內容。"""
    daily = write_daily(None, {
        "date": "2099-01-15",
        "report_no": "T-001",
        "weather_am": "晴",
        "weather_pm": "陰",
        "progress_planned": "10.0",
        "progress_actual": "9.5",
        "section1": "1. 拆除\n2. 清運",
        "section2": "按圖施工。",
        "section3": "鋼筋進場 5 噸。",
        "section4_check": "完成",
        "section4_other": "現場巡查正常。",
        "section5": "通知廠商備料",
    }, name="2099-01-15.json")
    try:
        out = run_fill(daily)
        assert out.exists()
        doc = Document(str(out))
        # 工程名稱（R0 c1）應該不是空的（來自 project.json 或 project.example.json）
        name = cell_text(doc, 0, 1)
        assert name and name != "工程名稱", f"工程名稱不該為空: {name!r}"
        # section1
        assert "拆除" in cell_text(doc, 5)
        # section4_check 應該勾起 ☑完成
        r11 = cell_text(doc, 11)
        assert "☑完成" in r11
        assert "□未完成" in r11
        # section5
        assert "通知廠商備料" in cell_text(doc, 13)
    finally:
        cleanup(daily, daily.parent / f"監造報表_2099-01-15.docx")


def test_rest_day():
    """休息日：rest_day=true → 自動填入無施工內容。"""
    daily = write_daily(None, {
        "date": "2099-01-16",
        "rest_day": True,
    }, name="2099-01-16.json")
    try:
        out = run_fill(daily)
        doc = Document(str(out))
        assert "本日休息" in cell_text(doc, 5)
        assert "本日無施工" in cell_text(doc, 7)
        assert "本日無材料查核" in cell_text(doc, 9)
        # section4_check 留空 → 兩個 □
        r11 = cell_text(doc, 11)
        assert "□完成" in r11
        assert "□未完成" in r11
        # section4_other 應該是「無」
        assert "無" in r11
        # section5 預設「無」
        assert cell_text(doc, 13).strip() == "無"
    finally:
        cleanup(daily, daily.parent / f"監造報表_2099-01-16.docx")


def test_section5_default():
    """未提供 section5 → 自動填「無」。"""
    daily = write_daily(None, {
        "date": "2099-01-17",
        "section1": "施工中",
    }, name="2099-01-17.json")
    try:
        out = run_fill(daily)
        doc = Document(str(out))
        assert cell_text(doc, 13).strip() == "無"
    finally:
        cleanup(daily, daily.parent / f"監造報表_2099-01-17.docx")


def test_minguo_date_conversion():
    """民國年自動換算為西元年檔名。
    刻意挑遙遠日期避免與使用者真實 / 範例 daily 檔衝突。"""
    daily = write_daily(None, {
        "date": "188/12/31",  # 民國 188 = 2099
        "section1": "測試",
    }, name="2099-01-18.json")
    try:
        out = run_fill(daily)
        # 檔名應該是 2099-12-31（西元）
        assert "2099-12-31" in out.name
        doc = Document(str(out))
        # 日期段落應含「188」與「星期四」（2099/12/31 是週四）
        date_para = next(p.text for p in doc.paragraphs if "填報日期" in p.text)
        assert "188" in date_para
        assert "星期四" in date_para
    finally:
        cleanup(daily, ROOT / "daily" / "監造報表_2099-12-31.docx")


def test_section4_undone():
    """section4_check=未完成 → 勾 ☑未完成。"""
    daily = write_daily(None, {
        "date": "2099-01-19",
        "section1": "測試",
        "section4_check": "未完成",
    }, name="2099-01-19.json")
    try:
        out = run_fill(daily)
        doc = Document(str(out))
        r11 = cell_text(doc, 11)
        assert "□完成" in r11
        assert "☑未完成" in r11
    finally:
        cleanup(daily, daily.parent / f"監造報表_2099-01-19.docx")
