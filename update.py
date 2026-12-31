import csv, json, re, subprocess, sys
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


FUEL_FILE = Path("site/fuel.js")
FUEL_PREFIX = "const fuelSnapshot = "
FUEL_REPORT = "https://www.eia.gov/petroleum/gasdiesel/"


def read_fuel_series(report, container, label):
    block = re.search(r"renderTo:\s*'" + container + r"'(.*?)new Highcharts\.Chart", report, re.S)
    release = re.search(re.escape(label) + r':\s*</span>\s*<span class="date">([^<]+)</span>', report)
    if not block or not release:
        raise ValueError(f"Missing EIA series or release date for {container}")
    series = re.search(r"name:\s*'U\.S\.'[^{}]*?data:\s*\[(.*?)\]\s*}", block[1], re.S)
    if not series:
        raise ValueError(f"Missing national observations for {container}")

    release_date = datetime.strptime(release[1].strip(), "%B %d, %Y").date()
    values = {}
    for year, month, day, price in re.findall(
        r"\[Date\.UTC\((\d{4}),\s*(\d+),\s*(\d+)\),\s*(\d+\.\d{3})\]", series[1]
    ):
        observation = date(int(year), int(month) + 1, int(day))
        if observation.weekday() != 0 or observation > release_date or not 0 < float(price) < 30:
            raise ValueError(f"Invalid EIA observation for {container}")
        values[observation.isoformat()] = float(price)
    if not values or release_date > datetime.now(timezone.utc).date():
        raise ValueError(f"Missing or future EIA observations for {container}")
    return release_date.isoformat(), values


def refresh_fuel():
    old = json.loads(FUEL_FILE.read_text().removeprefix(FUEL_PREFIX))
    report = fetch(FUEL_REPORT)
    gas_release, gas = read_fuel_series(report, "container_gasoline", "Gasoline Release Date")
    diesel_release, diesel = read_fuel_series(report, "container_diesel", "Diesel Fuel Release Date")
    if gas_release < old["gasolineRelease"] or diesel_release < old["dieselRelease"]:
        raise ValueError("Stale EIA fuel report")

    values = {day: [regular, diesel] for day, regular, diesel in old["values"]}
    common = gas.keys() & diesel.keys()
    if not common or max(common) < max(values):
        raise ValueError("Stale or unmatched EIA fuel observations")
    first_day = min(values)
    values.update({day: [gas[day], diesel[day]] for day in common if day >= first_day})
    rows = [[day, *prices] for day, prices in sorted(values.items())]
    dates = [date.fromisoformat(row[0]) for row in rows]
    if any(newer - older != timedelta(days=7) for older, newer in zip(dates, dates[1:])):
        raise ValueError("Gap in EIA fuel observations")

    data = {"gasolineRelease": gas_release, "dieselRelease": diesel_release, "values": rows}
    if data != old:
        temporary = FUEL_FILE.with_suffix(".tmp")
        temporary.write_text(FUEL_PREFIX + json.dumps(data, separators=(",", ":")) + "\n")
        temporary.replace(FUEL_FILE)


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

    try:
        refresh_fuel()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Using last verified EIA fuel snapshot: {error}", file=sys.stderr)
