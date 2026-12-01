import pytest

from bem import reference


def test_office_2017_measures_match_hand_calculation(con):
    m = reference.measures(con, year=2017, primary_use="Office")
    assert m["Total kWh"] == pytest.approx(72 + 36)
    assert m["Total kWh PY"] == pytest.approx(48)
    assert m["YoY %"] == pytest.approx((108 - 48) / 48)
    # building D has no valid reading, so its 300 m2 are not counted
    assert m["Metered Floor Area m2"] == pytest.approx(200)
    assert m["EUI kWh per m2"] == pytest.approx(108 / 200)
    assert m["Complete Building Days"] == 2
    assert m["Weekend to Weekday Ratio"] == pytest.approx(36 / 72)


def test_degree_days_ignore_building_filter(con):
    office = reference.measures(con, year=2017, primary_use="Office")
    edu = reference.measures(con, year=2017, primary_use="Education")
    assert office["Cooling Degree Days"] == edu["Cooling Degree Days"] == pytest.approx(26 - 18)
    assert office["Heating Degree Days"] == pytest.approx(18 - 12)


def test_no_previous_year_gives_blank(con):
    m = reference.measures(con, year=2016)
    assert m["Total kWh PY"] is None and m["YoY %"] is None


def test_coverage_counts_rejected_and_missing_hours(con):
    m = reference.measures(con, year=2017, primary_use="Office")
    assert m["Data Coverage %"] == pytest.approx(48 / 72)
    assert m["Rejected Hours"] == 24
