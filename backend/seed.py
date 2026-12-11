# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

from auth import ensure_users
from db import connect, ensure_db, now_iso

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def ensure_fixtures() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    expected = {
        "part_a.bin": b"shard-part-alpha-01",
        "part_b.bin": b"shard-part-bravo-02!!",
        "part_gap.bin": b"gap-part-three!!",
        "part_short.bin": b"ab",
        "part_empty.bin": b"",
    }
    for name, blob in expected.items():
        path = FIXTURES / name
        if not path.is_file():
            path.write_bytes(blob)


def seed_data() -> None:
    ensure_users()
    ensure_db()
    ensure_fixtures()
    with connect() as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM bucket_book").fetchone()["c"]
        if count:
            return
        ts = now_iso()
        buckets = [
            ("BKT-HOT", "华东", 200.0, "标准", "进行中", "种子：热档桶", "seeder"),
            ("BKT-COLD", "华北", 80.0, "冷档", "草稿", "种子：冷档桶", "seeder"),
            ("BKT-EDGE", "华南", 40.0, "边缘", "观察中", "种子：边缘桶", "seeder"),
            ("BKT-HOLD", "西南", 20.0, "标准", "待核", "种子：待核桶", "seeder"),
            ("BKT-GAP", "西北", 10.0, "低频", "缺口", "种子：缺口桶", "seeder"),
        ]
        for row in buckets:
            conn.execute(
                "INSERT INTO bucket_book(bucket_code, region_code, quota_gb, storage_class, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                [*row, ts, ts],
            )
        conn.execute(
            "INSERT INTO shard_session(session_no, bucket_code, object_key, part_size, declared_parts, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ["SES-OK", "BKT-HOT", "reports/2026/daily.bin", float(19), 2.0, "进行中", "种子：两片齐全", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO shard_session(session_no, bucket_code, object_key, part_size, declared_parts, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ["SES-GAP", "BKT-GAP", "reports/2026/gap.bin", 8.0, 3.0, "缺口", "种子：序号跳号", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO shard_part(part_no, session_no, byte_len, body_md5, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["1", "SES-OK", float(19), "d56b7aeafd0b3ea2509baf8de0718f99", "已核对", "种子：第一片", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO shard_part(part_no, session_no, byte_len, body_md5, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["2", "SES-OK", float(21), "42832c1a347dbf5731800352be6acb35", "已核对", "种子：第二片", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO shard_part(part_no, session_no, byte_len, body_md5, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["1", "SES-GAP", float(19), "d56b7aeafd0b3ea2509baf8de0718f99", "缺口", "种子：缺口第一片", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO shard_part(part_no, session_no, byte_len, body_md5, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["3", "SES-GAP", float(16), "d2009465ee86b8d6cf13d516589d6c78", "缺口", "种子：跳号第三片", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO etag_chain(chain_no, session_no, part_count, composite_etag, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["ET-OK", "SES-OK", 2.0, "3140d96e4fb7e14a804bf633b6dac118-2", "已核对", "种子：两片组合摘要", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO etag_chain(chain_no, session_no, part_count, composite_etag, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["ET-GAP", "SES-GAP", 2.0, "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-9", "摘要不符", "种子：后缀片数对不上", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO merge_complete(merge_no, chain_no, object_etag, merged_bytes, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["MRG-OK", "ET-OK", "3140d96e4fb7e14a804bf633b6dac118-2", float(40), "待出站", "种子：已合并待出站", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO lifecycle_policy(policy_no, bucket_code, abort_days, expire_days, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["POL-HOT", "BKT-HOT", 3.0, 30.0, "策略生效", "种子：三日中止、三十日到期", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO lifecycle_policy(policy_no, bucket_code, abort_days, expire_days, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["POL-BAD", "BKT-GAP", 20.0, 10.0, "已过期", "种子：中止天数倒挂", "seeder", ts, ts],
        )
        conn.execute(
            "INSERT INTO outbound_sign(sign_no, merge_no, signer, ticket, status, note, actor, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ["OUT-OK", "MRG-OK", "值班员", "OPEN-1", "草稿", "种子：待签发", "seeder", ts, ts],
        )
        conn.commit()
