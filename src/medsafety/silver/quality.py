"""Data quality helpers built on DQX: define rules, check a table once, split good and bad rows."""

from databricks.labs.dqx.engine import DQEngine
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

ERRORS = "_errors"
WARNINGS = "_warnings"


def build_check(table: str, label: str, rule: str, level: str, function: str, **arguments) -> dict:
    """One DQX rule, named <table>.<label>.<rule>. The level is "error" or "warn"."""
    return {
        "name": f"{table}.{label}.{rule}",
        "criticality": level,
        "check": {"function": function, "arguments": arguments},
    }


def not_null(table: str, column: str, level: str) -> dict:
    """The column has a value."""
    return build_check(table, column, "not_null", level, "is_not_null", column=column)


def unique(table: str, columns: list[str], level: str) -> dict:
    """No two rows share the same values in these columns."""
    return build_check(table, "+".join(columns), "unique", level, "is_unique", columns=columns)


def one_of(table: str, column: str, allowed: list[str], level: str) -> dict:
    """The value is in the list. Empty values pass: add not_null to catch them."""
    # DQX reads a bare string as a column name, so each value is quoted as a SQL literal.
    literals = [f"'{value}'" for value in allowed]
    return build_check(table, column, "allowed_values", level, "is_in_list", column=column, allowed=literals)


def exists_in(table: str, column: str, ref_name: str, ref_column: str, level: str) -> dict:
    """The value exists in another table (foreign key). Empty values pass."""
    return build_check(
        table, column, "exists", level, "foreign_key", columns=[column], ref_columns=[ref_column], ref_df_name=ref_name
    )


def expression(table: str, column: str, rule: str, level: str, sql: str, message: str) -> dict:
    """Any other rule, written as a SQL condition that a good row meets."""
    return build_check(table, column, rule, level, "sql_expression", expression=sql, msg=message, columns=[column])


def check(
    df: DataFrame, checks: list[dict], engine: DQEngine, ref_dfs: dict[str, DataFrame] | None = None
) -> DataFrame:
    """Apply all rules and add the _errors and _warnings columns. No row is removed here."""
    return engine.apply_checks_by_metadata(df, checks, ref_dfs=ref_dfs)


def valid(checked: DataFrame) -> DataFrame:
    """Rows without errors: they go to silver. Rows with warnings only stay."""
    return checked.filter(F.col(ERRORS).isNull()).drop(ERRORS, WARNINGS)


def quarantine(checked: DataFrame) -> DataFrame:
    """Rows with an error or a warning, together with the reasons."""
    return checked.filter(F.col(ERRORS).isNotNull() | F.col(WARNINGS).isNotNull())
