def reasons(con, building):
    return dict(con.execute("select reject_reason, count(*) from stg_rejects where building_id = ? group by 1", [building]).fetchall())


def test_each_injected_fault_is_rejected_with_its_reason(con):
    assert reasons(con, "A") == {"missing": 1, "negative": 1, "unparseable": 1, "spike": 1}


def test_flat_line_of_30_hours_is_rejected_but_23_hours_is_kept(con):
    assert reasons(con, "B") == {"flatline": 30}
    kept = con.execute("select count(*) from stg_hourly_checked where building_id = 'B' and kwh_raw = 9 and reject_reason is null").fetchone()[0]
    assert kept == 23


def test_valid_readings_are_untouched(con):
    a = [10 + (i % 7) for i in range(96)]
    expected = sum(v for i, v in enumerate(a) if i not in (30, 31, 32, 33))
    got = con.execute("select sum(kwh) from fact_electricity_daily f join dim_building b using (building_key) where b.building_id = 'A'").fetchone()[0]
    assert got == expected


def test_all_model_checks_pass(con):
    from bem import pipeline
    res = pipeline.checks(con)
    assert len(res) == 9 and all(c["pass"] for c in res), res


def test_reconciliation_check_catches_a_changed_fact_value(con):
    con.execute("update fact_electricity_daily set kwh = kwh + 1 where building_key = 1 and date_key = 20160104")
    from bem import pipeline
    pipeline.run_sql(con, "05_checks.sql")
    failed = [c["check"] for c in pipeline.checks(con) if not c["pass"]]
    assert failed == ["valid kWh in staging = kWh in fact (difference)"]


def test_grain_check_catches_a_duplicate_fact_row(con):
    con.execute("insert into fact_electricity_daily select * from fact_electricity_daily limit 1")
    from bem import pipeline
    pipeline.run_sql(con, "05_checks.sql")
    failed = {c["check"] for c in pipeline.checks(con) if not c["pass"]}
    assert "fact grain unique (date_key, building_key)" in failed


def test_buildings_without_electricity_meter_are_not_in_the_model(con):
    ids = {r[0] for r in con.execute("select building_id from dim_building").fetchall()}
    assert ids == {"A", "B", "C", "D"}
