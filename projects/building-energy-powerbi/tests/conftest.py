import sys
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bem import pipeline  # noqa: E402

START = datetime(2016, 1, 4)  # Monday


def hours(day: datetime, values):
    return [(day + timedelta(hours=i), v) for i, v in enumerate(values)]


@pytest.fixture()
def con():
    """A small hand-made data set with one known fault per rule."""
    rows = []
    # A: 4 days of normal readings 10..16, plus one fault of each type on day 2
    a = [str(10 + (i % 7)) for i in range(96)]
    a[30], a[31], a[32], a[33] = "<missing>", "-5", "abc", "1000"
    rows += [("A", t, v) for t, v in hours(START, a)]
    # B: a 30-hour flat line (flagged) and a 23-hour flat line (not flagged)
    b = [str(20 + (i % 5)) for i in range(96)]
    for i in range(10, 40):
        b[i] = "7"
    for i in range(60, 83):
        b[i] = "9"
    rows += [("B", t, v) for t, v in hours(START, b)]
    # C (office), values alternate so no flat line: Mon 2016-01-04 = 48 kWh; Mon 2017-01-02 = 72 kWh; Sat 2017-01-07 = 36 kWh
    rows += [("C", t, v) for t, v in hours(datetime(2016, 1, 4), ["1.5", "2.5"] * 12)]
    rows += [("C", t, v) for t, v in hours(datetime(2017, 1, 2), ["2.5", "3.5"] * 12)]
    rows += [("C", t, v) for t, v in hours(datetime(2017, 1, 7), ["1", "2"] * 12)]
    # D (office): metered but every reading missing
    rows += [("D", t, v) for t, v in hours(datetime(2017, 1, 2), ["<missing>"] * 24)]
    c = duckdb.connect()
    c.execute("create table src_electricity_hourly (building_id varchar, ts timestamp, raw varchar)")
    c.executemany("insert into src_electricity_hourly values (?, ?, ?)", rows)
    c.execute("""create table src_metadata as select * from (values
        ('A', 'S1', 'Education', 'Lab', 1000.0, '1990', 'Europe/Berlin', 'Yes'),
        ('B', 'S1', 'Education', 'Class', 500.0, null, 'Europe/Berlin', 'Yes'),
        ('C', 'S2', 'Office', 'Office', 200.0, '2001', 'Europe/Berlin', 'Yes'),
        ('D', 'S2', 'Office', 'Office', 300.0, '2005', 'Europe/Berlin', 'Yes'),
        ('E', 'S2', 'Office', 'Office', 300.0, '2005', 'Europe/Berlin', 'No'))
        t(building_id, site_id, primaryspaceusage, sub_primaryspaceusage, sqm, yearbuilt, timezone, electricity)""")
    c.execute("""create table src_weather as select * from (values
        (timestamp '2017-01-02 00:00:00', 'S2', 10.0), (timestamp '2017-01-02 12:00:00', 'S2', 14.0),
        (timestamp '2017-01-07 00:00:00', 'S2', 25.0), (timestamp '2017-01-07 12:00:00', 'S2', 27.0))
        t(timestamp, site_id, airTemperature)""")
    pipeline.build(c)
    return c
