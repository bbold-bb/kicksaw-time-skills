"""--dashboard writes This week, This month and Last month as linked pages.

At month end people need last month beside the current week, so one run writes
every tab and each page links to the others.
"""
import datetime as dt
import json
import os
import re

import time_report

PROFILE = {"org_alias": "Test", "projects": [{"name": "Acme Phase 1", "label": "Acme"}]}
TODAY = dt.date(2026, 12, 1)


def fake_fetch(calls):
    def fetch_period(tokens):
        calls.append(tuple(tokens))
        if tokens == ["2026-09"]:
            start, end, label = dt.date(2026, 9, 1), dt.date(2026, 9, 30), "September 2026"
        else:
            start, end, label = {
                "week": (dt.date(2026, 11, 30), dt.date(2026, 12, 6), "Week of Nov 30"),
                "month": (dt.date(2026, 12, 1), dt.date(2026, 12, 31), "December 2026"),
                "last-month": (dt.date(2026, 11, 1), dt.date(2026, 11, 30), "November 2026"),
            }[tokens[0]]
        return [], {}, start, end, label
    return fetch_period


def page_data(path):
    html = open(path, encoding="utf-8").read()
    return json.loads(re.search(r"const D = (.*?);\n", html).group(1))


def test_week_run_writes_three_linked_pages(tmp_path):
    calls = []
    out = tmp_path / "time-dashboard.html"
    pages = time_report.write_dashboards(str(out), ["week"], PROFILE, {}, TODAY, fake_fetch(calls))
    assert [os.path.basename(p) for p in pages] == [
        "time-dashboard.html", "time-dashboard-month.html", "time-dashboard-last-month.html"]
    assert sorted(calls) == [("last-month",), ("month",), ("week",)]
    for p in pages:
        tabs = page_data(p)["tabs"]
        assert [t["label"] for t in tabs] == ["This week", "This month", "Last month"]
        assert [t["href"] for t in tabs] == [os.path.basename(x) for x in pages]
        assert [t["href"] for t in tabs if t["current"]] == [os.path.basename(p)]
    assert page_data(pages[2])["label"] == "November 2026"


def test_other_period_gets_its_own_first_tab(tmp_path):
    out = tmp_path / "sept.html"
    pages = time_report.write_dashboards(str(out), ["2026-09"], PROFILE, {}, TODAY, fake_fetch([]))
    assert os.path.basename(pages[0]) == "sept.html"
    assert [t["label"] for t in page_data(pages[0])["tabs"]] == [
        "September 2026", "This week", "This month", "Last month"]


def test_template_renders_the_tabs():
    html = open(time_report.DASHBOARD_TEMPLATE, encoding="utf-8").read()
    assert 'id="periodTabs"' in html
    assert "D.tabs" in html
