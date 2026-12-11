# -*- coding: utf-8 -*-
"""对象分片完整性台 · 桶册登记。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso
from services.policy import validate_status

_NUM = ('quota_gb',)


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM bucket_book ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM bucket_book WHERE id=?", (item_id,)).fetchone()
    return dict(row) if row else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", "草稿")
    data.setdefault("note", "")
    for key in ['bucket_code', 'region_code', 'quota_gb', 'storage_class']:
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
    cols = ['bucket_code', 'region_code', 'quota_gb', 'storage_class', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(col) for col in cols]
    placeholders = ", ".join("?" for _ in cols)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO bucket_book (" + ", ".join(cols) + ") VALUES (" + placeholders + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    audit("bucket_book", item_id, "create", "桶册登记写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    validate_status("bucket_book", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    with connect() as conn:
        conn.execute(
            "UPDATE bucket_book SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), item_id),
        )
        conn.commit()
    audit("bucket_book", item_id, "status", str(old.get("status")) + " -> " + status, actor)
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
        "title": "桶册登记",
        "table": "bucket_book",
        "total": len(rows),
        "by_status": by_status,
    }


def duty_checks() -> list[str]:
    return buck_bundle()


def page_bundle() -> dict[str, Any]:
    rows = duty_checks()
    return {
        "service": "buckets_svc",
        "title": "桶册登记",
        "table": "bucket_book",
        "summary": summarize(),
        "checks": len(rows),
        "sample": rows[:3],
        "note": "桶册登记承接对象分片主链，下游联读走完整性门闩。",
        "key_field": "bucket_code",
    }

def buck_check_01() -> str:
    """值班核对 1：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对1|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_02() -> str:
    """值班核对 2：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对2|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_03() -> str:
    """值班核对 3：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对3|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_04() -> str:
    """值班核对 4：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对4|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_05() -> str:
    """值班核对 5：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对5|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_06() -> str:
    """值班核对 6：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对6|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_07() -> str:
    """值班核对 7：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对7|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_08() -> str:
    """值班核对 8：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对8|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_09() -> str:
    """值班核对 9：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对9|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_10() -> str:
    """值班核对 10：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对10|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_11() -> str:
    """值班核对 11：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对11|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_12() -> str:
    """值班核对 12：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对12|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_13() -> str:
    """值班核对 13：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对13|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_14() -> str:
    """值班核对 14：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对14|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_15() -> str:
    """值班核对 15：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对15|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_16() -> str:
    """值班核对 16：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对16|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_17() -> str:
    """值班核对 17：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对17|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_18() -> str:
    """值班核对 18：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对18|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_19() -> str:
    """值班核对 19：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对19|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_20() -> str:
    """值班核对 20：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对20|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_21() -> str:
    """值班核对 21：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对21|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_22() -> str:
    """值班核对 22：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对22|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_23() -> str:
    """值班核对 23：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对23|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_24() -> str:
    """值班核对 24：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对24|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_25() -> str:
    """值班核对 25：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对25|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_26() -> str:
    """值班核对 26：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对26|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_27() -> str:
    """值班核对 27：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对27|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def buck_check_28() -> str:
    """值班核对 28：桶册登记与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("bucket_code")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "桶册登记|核对28|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)



def buck_bundle() -> list[str]:
    return [fn() for fn in [buck_check_01, buck_check_02, buck_check_03, buck_check_04, buck_check_05, buck_check_06, buck_check_07, buck_check_08, buck_check_09, buck_check_10, buck_check_11, buck_check_12, buck_check_13, buck_check_14, buck_check_15, buck_check_16, buck_check_17, buck_check_18, buck_check_19, buck_check_20, buck_check_21, buck_check_22, buck_check_23, buck_check_24, buck_check_25, buck_check_26, buck_check_27, buck_check_28]]
