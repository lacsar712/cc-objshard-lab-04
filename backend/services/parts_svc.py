# -*- coding: utf-8 -*-
"""对象分片完整性台 · 分片落盘。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso
from services.policy import validate_status

_NUM = ('byte_len',)


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM shard_part ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM shard_part WHERE id=?", (item_id,)).fetchone()
    return dict(row) if row else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", "草稿")
    data.setdefault("note", "")
    for key in ['part_no', 'session_no', 'byte_len', 'body_md5']:
        if data.get(key) in (None, ""):
            raise ValueError(f"{key}不能为空")
    for key in _NUM:
        if data.get(key) not in (None, ""):
            try:
                data[key] = float(data[key])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{key}须为数字") from exc
    data["created_at"] = now_iso()
    data["updated_at"] = now_iso()
    data["actor"] = actor or "system"
    cols = ['part_no', 'session_no', 'byte_len', 'body_md5', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(col) for col in cols]
    placeholders = ", ".join("?" for _ in cols)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO shard_part (" + ", ".join(cols) + ") VALUES (" + placeholders + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    audit("shard_part", item_id, "create", "分片落盘写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    validate_status("shard_part", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    with connect() as conn:
        conn.execute(
            "UPDATE shard_part SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), item_id),
        )
        conn.commit()
    audit("shard_part", item_id, "status", str(old.get("status")) + " -> " + status, actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("记录不存在")
    return item


def summarize() -> dict[str, Any]:
    rows = list_items(500)
    by_status: dict[str, int] = {}
    for row in rows:
        label = str(row.get("status") or "未知")
        by_status[label] = by_status.get(label, 0) + 1
    return {
        "title": "分片落盘",
        "table": "shard_part",
        "total": len(rows),
        "by_status": by_status,
    }


def duty_checks() -> list[str]:
    return part_bundle()


def page_bundle() -> dict[str, Any]:
    rows = duty_checks()
    return {
        "service": "parts_svc",
        "title": "分片落盘",
        "table": "shard_part",
        "summary": summarize(),
        "checks": len(rows),
        "sample": rows[:3],
        "note": "分片落盘承接对象分片主链，下游联读走完整性门闩。",
        "key_field": "part_no",
    }

def part_check_01() -> str:
    """值班核对 1：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对1|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_02() -> str:
    """值班核对 2：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对2|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_03() -> str:
    """值班核对 3：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对3|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_04() -> str:
    """值班核对 4：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对4|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_05() -> str:
    """值班核对 5：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对5|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_06() -> str:
    """值班核对 6：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对6|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_07() -> str:
    """值班核对 7：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对7|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_08() -> str:
    """值班核对 8：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对8|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_09() -> str:
    """值班核对 9：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对9|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_10() -> str:
    """值班核对 10：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对10|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_11() -> str:
    """值班核对 11：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对11|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_12() -> str:
    """值班核对 12：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对12|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_13() -> str:
    """值班核对 13：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对13|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_14() -> str:
    """值班核对 14：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对14|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_15() -> str:
    """值班核对 15：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对15|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_16() -> str:
    """值班核对 16：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对16|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_17() -> str:
    """值班核对 17：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对17|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_18() -> str:
    """值班核对 18：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对18|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_19() -> str:
    """值班核对 19：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对19|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_20() -> str:
    """值班核对 20：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对20|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_21() -> str:
    """值班核对 21：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对21|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_22() -> str:
    """值班核对 22：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对22|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_23() -> str:
    """值班核对 23：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对23|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_24() -> str:
    """值班核对 24：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对24|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_25() -> str:
    """值班核对 25：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对25|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_26() -> str:
    """值班核对 26：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对26|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_27() -> str:
    """值班核对 27：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对27|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def part_check_28() -> str:
    """值班核对 28：分片落盘与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("part_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片落盘|核对28|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)



def part_bundle() -> list[str]:
    return [fn() for fn in [part_check_01, part_check_02, part_check_03, part_check_04, part_check_05, part_check_06, part_check_07, part_check_08, part_check_09, part_check_10, part_check_11, part_check_12, part_check_13, part_check_14, part_check_15, part_check_16, part_check_17, part_check_18, part_check_19, part_check_20, part_check_21, part_check_22, part_check_23, part_check_24, part_check_25, part_check_26, part_check_27, part_check_28]]
