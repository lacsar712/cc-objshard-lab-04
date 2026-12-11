# -*- coding: utf-8 -*-
from pathlib import Path


def test_seed_nonempty(tmp_path, monkeypatch):
    monkeypatch.setenv("OBJSHARD_DATA", str(tmp_path))
    from db import connect
    from seed import seed_data

    seed_data()
    seed_data()
    tables = [
        "bucket_book",
        "shard_session",
        "shard_part",
        "etag_chain",
        "merge_complete",
        "lifecycle_policy",
        "outbound_sign",
    ]
    with connect() as conn:
        buckets = conn.execute("SELECT COUNT(*) AS c FROM bucket_book").fetchone()["c"]
        for table in tables:
            count = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"]
            assert count >= 1, table
    assert buckets >= 5


def test_seed_etag_matches_fixtures(tmp_path, monkeypatch):
    monkeypatch.setenv("OBJSHARD_DATA", str(tmp_path / "etag"))
    from db import connect
    from seed import seed_data
    from services.shard_core import composite_etag, part_digest

    seed_data()
    root = Path(__file__).resolve().parents[1] / "backend" / "fixtures"
    digest_a = part_digest((root / "part_a.bin").read_bytes())
    digest_b = part_digest((root / "part_b.bin").read_bytes())
    expect = composite_etag([digest_a, digest_b])
    with connect() as conn:
        row = conn.execute("SELECT composite_etag FROM etag_chain WHERE chain_no='ET-OK'").fetchone()
        merge = conn.execute("SELECT object_etag, merged_bytes FROM merge_complete WHERE merge_no='MRG-OK'").fetchone()
    assert row["composite_etag"] == expect
    assert merge["object_etag"] == expect
    assert int(merge["merged_bytes"]) == len((root / "part_a.bin").read_bytes()) + len((root / "part_b.bin").read_bytes())


def test_page_bundle_runs_checks(tmp_path, monkeypatch):
    monkeypatch.setenv("OBJSHARD_DATA", str(tmp_path / "checks"))
    from seed import seed_data
    from services import buckets_svc

    seed_data()
    meta = buckets_svc.page_bundle()
    assert meta["checks"] >= 25
    assert meta["summary"]["total"] >= 5
    assert meta["sample"]


def test_gate_sees_gap(tmp_path, monkeypatch):
    monkeypatch.setenv("OBJSHARD_DATA", str(tmp_path / "gate"))
    from seed import seed_data
    from services.shard_gate import board

    seed_data()
    data = board()
    assert "分片" in data["chain"]
    texts = " ".join(item["text"] for item in data["triage"]["items"])
    assert "不连续" in texts or "不一致" in texts
