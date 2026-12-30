import csv, json, re, subprocess
from datetime import date, timedelta, datetime, timezone
from pathlib import Path

FILE = Path("site/data.js")
HISTORY = "https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WCSSTUS1&f=W"
CURRENT = "https://ir.eia.gov/wpsr/psw01.2.csv"
PREFIX = "const snapshot = "


def fetch(url):
    return subprocess.check_output(["curl", "-fsSL", "--retry", "3", "--max-time", "45", url], text=True)


def merge(old, report, history):
    rows = [r for r in csv.DictReader(report.splitlines()) if r["Sourcekey"] == "WCSSTUS1"]
    current, = [r for r in rows if r["Frequency"] == "Weekly"]
    change, = [r for r in rows if r["Frequency"] == "Change from Prior Week"]
    end = date.fromisoformat(current["Date"])
    release = date.fromisoformat(current["Release_Date"])
    if not end < release <= datetime.now(timezone.utc).date() or str(release) < old.get("release", ""):
        raise ValueError("Invalid release")
    for row in (current, change):
        if (row["Date"] != str(end) or row["Release_Date"] != str(release)
                or row["Units"] != "thousand barrels" or row["Suppression_Flag"]
                or not re.fullmatch(r"-?\d+(?:\.0+)?", row["Value"])):
            raise ValueError("Invalid weekly observation")
    values = old.get("values", {}).copy()
    if str(end) < max(values, default=""):
        raise ValueError("Stale report")
    if "WCSSTUS1w.xls" in history and "Thousand Barrels" in history:
        for block in history.split("</tr>"):
            year = re.search(r"(20\d\d)-[A-Z][a-z]{2}</td>", block)
            if year:
                for md, v in re.findall(r"(\d\d/\d\d)&nbsp;</td>\s*<td class='B3'>([\d,]+)&", block):
                    day = year[1] + "-" + md.replace("/", "-")
                    if "2025-12-26" <= day < str(end):
                        values[day] = int(v.replace(",", ""))
    values[str(end)] = int(float(current["Value"]))
    expected = date(2025, 12, 26)
    for day, value in sorted(values.items()):
        if day != str(expected) or not 0 < value < 1000000:
            raise ValueError("Gap or invalid stock")
        expected += timedelta(days=7)
    if values[str(end)] - values[str(end - timedelta(days=7))] != int(float(change["Value"])):
        raise ValueError("Weekly change mismatch")
    return dict(release=str(release), values=dict(sorted(values.items())))


if __name__ == "__main__":
    old = json.loads(FILE.read_text().removeprefix(PREFIX)) if FILE.exists() else {}
    report = fetch(CURRENT)
    try:
        history = fetch(HISTORY)
    except subprocess.CalledProcessError:
        history = ""
    data = merge(old, report, history)
    if data != {k: v for k, v in old.items() if k != "verified"}:
        data["verified"] = datetime.now(timezone.utc).isoformat(timespec="minutes")
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(PREFIX + json.dumps(data, indent=2) + "\n")
        tmp.replace(FILE)
