"""Asks a running Grafana for the data behind every panel, and checks that the alert rules evaluate."""
import json
import os
import sys
import time
import urllib.error
import urllib.request

GRAFANA = "http://localhost:" + os.environ.get("GRAFANA_PORT", "3000")


def call(path, body=None):
    req = urllib.request.Request(GRAFANA + path, json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def rows(target, title):
    now = int(time.time() * 1000)
    sql = target["query"].replace("$province", "เชียงใหม่")
    answer = call("/api/ds/query", {"from": str(now - 7 * 86400_000), "to": str(now), "queries": [{**target, "query": sql, "intervalMs": 3600_000, "maxDataPoints": 500}]})
    result = answer["results"]["A"]
    assert not result.get("error"), f"{title}: {result['error']}"
    return [f["data"]["values"] for f in result["frames"] if f["data"]["values"] and f["data"]["values"][0]]


def panels():
    for panel in call("/api/dashboards/uid/pm25")["dashboard"]["panels"]:
        frames = [rows(t, panel["title"]) for t in panel["targets"]]
        found = sum(len(f[0]) for target in frames for f in target)
        # "over the limit" may honestly be nothing on a clean day
        assert found or panel["title"] == "สถานีที่เกินมาตรฐาน", f"no data: {panel['title']}"
        print(f"ok {panel['title']}: {found} rows")


def rules():
    groups = call("/api/prometheus/grafana/api/v1/rules")["data"]["groups"]
    found = {r["name"]: r for g in groups for r in g["rules"]}
    assert set(found) == {"ฝุ่นระดับสีแดง", "ไม่ได้รับข้อมูลฝุ่น"}, found.keys()
    for name, rule in found.items():
        assert rule["health"] == "ok", f"{name}: {rule['health']} {rule.get('lastError')}"
    print("ok alert rules")


def read_only():
    """The dashboard is open to anyone who can reach it, so its queries must not change data."""
    target = call("/api/dashboards/uid/pm25")["dashboard"]["panels"][3]["targets"][0]
    # A name that does not exist: if visitors could delete, this test should not be the one to do it.
    try:
        rows({**target, "query": 'DROP MEASUREMENT "not_there"'}, "drop")
    except (AssertionError, urllib.error.HTTPError) as e:
        reason = e.read().decode() if isinstance(e, urllib.error.HTTPError) else str(e)
        assert "authorized" in reason or "forbidden" in reason, f"refused for another reason: {reason}"
        print(f"ok visitors cannot delete: {reason[:200]}")
    else:
        sys.exit("visitors can delete data")


deadline = time.time() + 150
while True:
    try:
        panels()
        rules()
        read_only()
        break
    except (AssertionError, OSError, KeyError) as e:
        if time.time() > deadline:
            sys.exit(f"gave up: {e!r}")
        print(f"waiting: {e!r}")
        time.sleep(10)
