# -*- coding: utf-8 -*-
from pathlib import Path

from services.shard_core import (
    accept_part,
    assemble_chain,
    complete_merge,
    judge_lifecycle,
    new_upload_id,
    probe_manifest,
    public_dict,
    session_decision,
    transition_class,
    verify_etag,
)


def _fixtures():
    root = Path(__file__).resolve().parents[1] / "backend" / "fixtures"
    return (root / "part_a.bin").read_bytes(), (root / "part_b.bin").read_bytes()


def test_two_part_merge_and_expect():
    part_a, part_b = _fixtures()
    parts = [{"part_number": 1, "data": part_a}, {"part_number": 2, "data": part_b}]
    first = complete_merge(parts, "")
    assert first["status"] == "成功"
    assert first["merged_bytes"] == len(part_a) + len(part_b)
    again = complete_merge(parts, first["object_etag"])
    assert again["status"] == "成功"
    bad = complete_merge(parts, "deadbeef" * 4 + "-2")
    assert bad["status"] == "失败"
    chain = assemble_chain(parts)
    pub = public_dict(chain)
    assert "merged" not in pub
    assert pub["preview"]


def test_gap_empty_and_short():
    gap = assemble_chain(
        [
            {"part_number": 1, "data": b"12345678"},
            {"part_number": 3, "data": b"abcdefgh"},
        ]
    )
    assert gap["status"] == "失败"
    assert "缺口" in gap["reason"]
    assert accept_part(1, b"", is_last=True)["status"] == "失败"
    assert accept_part(1, b"ab", is_last=False)["status"] == "失败"
    assert accept_part(0, b"12345678", is_last=True)["status"] == "失败"
    mismatch = accept_part(1, b"12345678", is_last=True, declared_size=4)
    assert mismatch["status"] == "失败"


def test_lifecycle_and_session_rules():
    bad = judge_lifecycle(30, 7, 1, True)
    assert bad["status"] == "失败"
    negative = judge_lifecycle(2, 10, -1, True)
    assert negative["status"] == "失败"
    hit = judge_lifecycle(2, 10, 3, True, "标准", 14)
    assert hit["status"] == "成功"
    assert any("中止" in item for item in hit["actions"])
    assert transition_class("标准", 3, 14)["moved"] is False
    assert transition_class("标准", 14, 14)["storage_class"] == "低频"
    assert session_decision("已中止", 1, 2)["status"] == "失败"
    ready = session_decision("进行中", 2, 2)
    assert ready["next_status"] == "待核"
    opened = new_upload_id("BKT-HOT", "a/b.bin")
    assert opened["status"] == "成功" and len(opened["upload_id"]) == 24
    assert new_upload_id("", "a")["status"] == "失败"


def test_probe_manifest_graceful():
    part_a, part_b = _fixtures()
    good = probe_manifest(
        {
            "parts": [
                {"part_number": 1, "hex": part_a.hex()},
                {"part_number": 2, "hex": part_b.hex()},
            ],
            "abort_days": 3,
            "expire_days": 30,
            "age_days": 0,
            "incomplete": False,
        }
    )
    assert good["status"] == "成功"
    broken = probe_manifest({"parts": [{"part_number": 1, "hex": "zz"}], "abort_days": 1, "expire_days": 2})
    assert broken["status"] == "失败"
    expect = verify_etag([{"part_number": 1, "data": part_a}], "00" * 16 + "-1")
    assert expect["status"] == "失败"
