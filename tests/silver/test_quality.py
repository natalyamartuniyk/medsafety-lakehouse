from unittest.mock import MagicMock

import pytest
from databricks.labs.dqx.engine import DQEngine

from medsafety.silver.quality import check, exists_in, expression, not_null, one_of, quarantine, unique, valid


@pytest.fixture(scope="module")
def engine(spark):
    """A DQX engine with a fake Databricks client, so the tests need no workspace."""
    return DQEngine(MagicMock(), spark=spark)


def ids(df):
    return sorted(row.patient_id for row in df.collect())


def test_rule_has_a_readable_name():
    rule = not_null("patients", "patient_id", "error")
    assert rule["name"] == "patients.patient_id.not_null"
    assert rule["criticality"] == "error"


def test_error_goes_only_to_quarantine(spark, engine):
    df = spark.createDataFrame([("p1", "M"), ("p2", None)], "patient_id string, gender string")
    checked = check(df, [not_null("patients", "gender", "error")], engine)
    assert ids(valid(checked)) == ["p1"]
    assert ids(quarantine(checked)) == ["p2"]


def test_warning_goes_to_both(spark, engine):
    df = spark.createDataFrame([("p1", "M"), ("p2", "X")], "patient_id string, gender string")
    checked = check(df, [one_of("patients", "gender", ["M", "F"], "warn")], engine)
    assert ids(valid(checked)) == ["p1", "p2"]
    assert ids(quarantine(checked)) == ["p2"]


def test_quarantine_keeps_the_reason(spark, engine):
    df = spark.createDataFrame([("p1", None)], "patient_id string, gender string")
    checked = check(df, [not_null("patients", "gender", "error")], engine)
    row = quarantine(checked).first()
    assert [error["name"] for error in row["_errors"]] == ["patients.gender.not_null"]


def test_valid_has_no_result_columns(spark, engine):
    df = spark.createDataFrame([("p1", "M")], "patient_id string, gender string")
    checked = check(df, [not_null("patients", "gender", "error")], engine)
    assert valid(checked).columns == ["patient_id", "gender"]


def test_unique_rejects_every_copy(spark, engine):
    df = spark.createDataFrame([("p1",), ("p1",), ("p2",)], "patient_id string")
    checked = check(df, [unique("patients", ["patient_id"], "error")], engine)
    assert ids(valid(checked)) == ["p2"]
    assert ids(quarantine(checked)) == ["p1", "p1"]


def test_exists_in_finds_missing_patient(spark, engine):
    patients = spark.createDataFrame([("p1",)], "patient_id string")
    medications = spark.createDataFrame([("m1", "p1"), ("m2", "p9")], "medication_id string, patient_id string")
    rules = [exists_in("medications", "patient_id", "patients", "patient_id", "error")]
    checked = check(medications, rules, engine, ref_dfs={"patients": patients})
    assert ids(valid(checked)) == ["p1"]
    assert ids(quarantine(checked)) == ["p9"]


def test_empty_value_passes_expression(spark, engine):
    df = spark.createDataFrame(
        [("p1", "2000-01-01", "2020-01-01"), ("p2", "2000-01-01", "1990-01-01"), ("p3", None, "1990-01-01")],
        "patient_id string, birth_date string, death_date string",
    )
    rule = expression(
        "patients", "death_date", "after_birth", "error", "death_date >= birth_date", "Death date is before birth date"
    )
    checked = check(df, [rule], engine)
    assert ids(valid(checked)) == ["p1", "p3"]
