"""Coverage-guided Atheris + standalone mutation fuzzer for SQL lineage parser."""

from __future__ import annotations

import argparse
import os
import random
import sys

from sqlglot.errors import SqlglotError

from src.lineage.sql_lineage import SQLLineageParser

PARSER = SQLLineageParser(dialect="duckdb")

SEEDS = [
    b"CREATE TABLE marts.revenue AS SELECT o.id, SUM(o.amount) AS total FROM orders o JOIN users u ON o.uid = u.id GROUP BY 1",
    b"SELECT CASE WHEN a > 0 THEN b ELSE c END AS outcome FROM src_tbl",
    b"INSERT INTO tgt SELECT x + y AS z FROM t1",
    b"SELECT 1",
    b"",
]


def test_one_input(data: bytes) -> None:
    sql = data.decode("utf-8", errors="ignore")
    if not sql.strip():
        return
    try:
        dag = PARSER.parse_query(sql)
        assert isinstance(dag.tables, list)
    except (SqlglotError, ValueError, RecursionError):
        return


def run_smoke(iterations: int) -> None:
    rng = random.Random(20261228)
    for seed in SEEDS:
        test_one_input(seed)
    for _ in range(iterations):
        base = bytearray(rng.choice(SEEDS))
        if base:
            idx = rng.randrange(len(base))
            base[idx] = rng.randrange(256)
        test_one_input(bytes(base))
        test_one_input(os.urandom(rng.randint(0, 256)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=0)
    args, rest = parser.parse_known_args()
    if args.iterations > 0:
        run_smoke(args.iterations)
        return
    import atheris

    atheris.instrument_all()
    atheris.Setup([sys.argv[0], *rest], test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
