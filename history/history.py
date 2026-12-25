"""Copies hourly PM2.5 and PM10 from Air4Thai into InfluxDB.

Writing the same hour twice overwrites it, so running this again is safe and fills gaps.
"""
import base64
import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

AIR4THAI = "https://air4thai.pcd.go.th"
INFLUX = os.environ.get("INFLUX_URL", "http://influxdb:8086")
BANGKOK = timezone(timedelta(hours=7))
FIELDS = {"PM25": "pm25_1h", "PM10": "pm10_1h"}

# Air4Thai leaves out the certificate that links it to a trusted root, see certs/lets-encrypt.pem
TLS = ssl.create_default_context()
TLS.load_verify_locations(os.environ.get("EXTRA_CA", "/certs/lets-encrypt.pem"))


def get(path, **query):
    url = f"{AIR4THAI}{path}?{urllib.parse.urlencode(query)}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60, context=TLS) as r:
                return json.load(r)
        except (OSError, ValueError):
            if attempt == 3:
                raise
            time.sleep(5 * 2**attempt)


def province(area):
    """Same rule as in telegraf.conf."""
    last = area.split(",")[-1].strip()
    if "กรุงเทพ" in area or "เขต" in last or not last:
        return "กรุงเทพมหานคร"
    return last.removeprefix("จ.").strip()


def tag(value):
    for c in "\\, =":
        value = value.replace(c, "\\" + c)
    return value


def to_lines(answer, stations):
    """Air4Thai history as InfluxDB line protocol."""
    if answer.get("result") != "OK":
        raise ValueError(f"Air4Thai answered {str(answer)[:200]}")
    lines = []
    for station in answer.get("stations") or []:
        about = stations[station["stationID"]]
        name, where = " ".join(about["nameTH"].split()), province(about["areaTH"])
        series = f"air_1h,station={tag(station['stationID'])},name={tag(name)},province={tag(where)}"
        for row in station.get("data") or []:
            fields = [
                f"{ours}={float(row[theirs])}"
                for theirs, ours in FIELDS.items()
                if isinstance(row.get(theirs), (int, float)) and row[theirs] >= 0
            ]
            if fields:
                at = datetime.strptime(row["DATETIMEDATA"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=BANGKOK)
                if at <= datetime.now(BANGKOK):
                    lines.append(f"{series} {','.join(fields)} {int(at.timestamp())}")
    return lines


def write(lines):
    login = base64.b64encode(f"writer:{os.environ['WRITER_PASSWORD']}".encode()).decode()
    req = urllib.request.Request(
        f"{INFLUX}/write?db=air&precision=s",
        data="\n".join(lines).encode(),
        headers={"Authorization": f"Basic {login}"},
    )
    urllib.request.urlopen(req, timeout=60).close()


def copy(days):
    today = datetime.now(BANGKOK).date()
    stations = {s["stationID"]: s for s in get("/services/getNewAQI_JSON.php")["stations"]}
    ids = list(stations)
    written = 0
    for i in range(0, len(ids), 20):
        lines = to_lines(get(
            "/webV2/history/api/data.php",
            stationID=",".join(ids[i:i + 20]), param="PM25,PM10", type="hr",
            sdate=today - timedelta(days=days), edate=today, stime="00", etime="23",
        ), stations)
        if lines:
            write(lines)
        written += len(lines)
        time.sleep(1)  # be polite to a public service
    if not written:
        raise ValueError("Air4Thai had no hourly values at all")
    print(f"wrote {written} hours for {len(stations)} stations", flush=True)


if __name__ == "__main__":
    days = int(os.environ.get("HISTORY_DAYS", "7"))
    while True:
        try:
            copy(days)
            days, wait = 1, 3600  # from now on yesterday and today are enough
        except Exception as e:  # keep running: the next round fills what this one missed
            print(f"failed, will try again: {e}", file=sys.stderr, flush=True)
            wait = 60
        time.sleep(wait)
