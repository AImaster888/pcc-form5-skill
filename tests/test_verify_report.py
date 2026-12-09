# -*- coding: utf-8 -*-
"""verify_report.py 回歸測試。fixture 邏輯沿用 test_fill_report。"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from test_fill_report import PROJECT_SAMPLE, make_env, run_fill_ok, write_json

ROOT = Path(__file__).resolve().parent.parent
VERIFY = ROOT / "scripts" / "verify_report.py"

DAILY_SAMPLE = {
    "date": "2026-06-01",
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
}


def run_verify(daily_path: Path, project_path: Path = None):
    cmd = [sys.executable, str(VERIFY), str(daily_path)]
    if project_path is not None:
        cmd += ["--project", str(project_path)]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")


def test_verify_pass(tmp_path):
    """正常產出 → 驗證通過、exit 0、有已填/未填清單。"""
    daily, project = make_env(tmp_path, DAILY_SAMPLE)
    run_fill_ok(daily, project)
    result = run_verify(daily, project)
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert "驗證通過" in result.stdout
    assert "已填" in result.stdout
    assert "未填" in result.stdout


def test_verify_missing_docx(tmp_path):
    """docx 還沒產出 → exit 2、訊息指向 fill_report。"""
    daily, project = make_env(tmp_path, DAILY_SAMPLE)
    result = run_verify(daily, project)
    assert result.returncode == 2
    assert "fill_report" in result.stderr


def test_verify_stale_docx(tmp_path):
    """產出後又改了 daily JSON（沒重跑 fill）→ 驗出過期，exit 1。"""
    daily, project = make_env(tmp_path, DAILY_SAMPLE)
    out = run_fill_ok(daily, project)
    time.sleep(0.05)
    changed = dict(DAILY_SAMPLE, section1="1. 改過的內容")
    write_json(daily, changed)
    # 確保 mtime 順序：docx 舊、json 新
    os.utime(out, (out.stat().st_atime, daily.stat().st_mtime - 10))
    result = run_verify(daily, project)
    assert result.returncode == 1
    assert "驗證失敗" in result.stdout


def test_verify_content_mismatch(tmp_path):
    """docx 內容與 JSON 不符（且 docx 較新）→ 逐欄比對抓到，exit 1。"""
    daily, project = make_env(tmp_path, DAILY_SAMPLE)
    out = run_fill_ok(daily, project)
    changed = dict(DAILY_SAMPLE, section5="完全不同的內容")
    write_json(daily, changed)
    # 把 docx 弄得比 json 新，繞過新鮮度檢查，逼內容比對出手
    future = time.time() + 60
    os.utime(out, (future, future))
    result = run_verify(daily, project)
    assert result.returncode == 1
    assert "五、其他約定監造事項" in result.stdout


def test_verify_lists_siblings(tmp_path):
    """同資料夾多份報表 → 列出供日期連續性檢查。"""
    daily1, project = make_env(tmp_path, DAILY_SAMPLE, daily_name="2026-06-01.json")
    run_fill_ok(daily1, project)
    daily2 = write_json(
        tmp_path / "daily" / "2026-06-02.json",
        dict(DAILY_SAMPLE, date="2026-06-02"),
    )
    run_fill_ok(daily2, project)
    result = run_verify(daily2, project)
    assert result.returncode == 0
    assert "監造報表_2026-06-01.docx" in result.stdout
    assert "監造報表_2026-06-02.docx" in result.stdout
    assert "← 本次" in result.stdout


def test_verify_checks_latest_version(tmp_path):
    """同一天有 _v2 → 驗最新版（內容是合併後的），而不是舊的第一版。"""
    daily, project = make_env(tmp_path, DAILY_SAMPLE)
    run_fill_ok(daily, project)
    merged = dict(DAILY_SAMPLE, section1="1. 拆除\n2. 清運\n3. 下午補：放樣")
    write_json(daily, merged)
    out2 = run_fill_ok(daily, project)
    assert out2.name.endswith("_v2.docx")
    result = run_verify(daily, project)
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert f"驗證 {out2.name}" in result.stdout


def test_force_overwrites_latest_and_verify_passes(tmp_path):
    """已有 _v2 時 --force → 覆蓋 _v2（不動原檔），驗證也驗 _v2 並通過。"""
    daily, project = make_env(tmp_path, DAILY_SAMPLE)
    first = run_fill_ok(daily, project)
    run_fill_ok(daily, project)
    write_json(daily, dict(DAILY_SAMPLE, section5="收工更正"))
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "fill_report.py"), str(daily),
         "--project", str(project), "--force"],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip().endswith("_v2.docx")
    assert not first.with_name("監造報表_2026-06-01_v3.docx").exists()
    result = run_verify(daily, project)
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert "_v2.docx" in result.stdout
