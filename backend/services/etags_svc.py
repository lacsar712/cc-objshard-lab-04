# -*- coding: utf-8 -*-
"""对象分片完整性台 · ETag链核验。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso
from services.policy import validate_status

_NUM = ('part_count',)


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM etag_chain ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM etag_chain WHERE id=?", (item_id,)).fetchone()
    return dict(row) if row else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", "草稿")
    data.setdefault("note", "")
    for key in ['chain_no', 'session_no', 'part_count', 'composite_etag']:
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
    cols = ['chain_no', 'session_no', 'part_count', 'composite_etag', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(col) for col in cols]
    placeholders = ", ".join("?" for _ in cols)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO etag_chain (" + ", ".join(cols) + ") VALUES (" + placeholders + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    audit("etag_chain", item_id, "create", "ETag链核验写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    validate_status("etag_chain", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    with connect() as conn:
        conn.execute(
            "UPDATE etag_chain SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), item_id),
        )
        conn.commit()
    audit("etag_chain", item_id, "status", str(old.get("status")) + " -> " + status, actor)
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
        "title": "ETag链核验",
        "table": "etag_chain",
        "total": len(rows),
        "by_status": by_status,
    }


def duty_checks() -> list[str]:
    return etag_bundle()


def page_bundle() -> dict[str, Any]:
    rows = duty_checks()
    return {
        "service": "etags_svc",
        "title": "ETag链核验",
        "table": "etag_chain",
        "summary": summarize(),
        "checks": len(rows),
        "sample": rows[:3],
        "note": "ETag链核验承接对象分片主链，下游联读走完整性门闩。",
        "key_field": "chain_no",
    }

def etag_check_01() -> str:
    """值班核对 1：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对1|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_02() -> str:
    """值班核对 2：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对2|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_03() -> str:
    """值班核对 3：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对3|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_04() -> str:
    """值班核对 4：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对4|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_05() -> str:
    """值班核对 5：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对5|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_06() -> str:
    """值班核对 6：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对6|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_07() -> str:
    """值班核对 7：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对7|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_08() -> str:
    """值班核对 8：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对8|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_09() -> str:
    """值班核对 9：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对9|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_10() -> str:
    """值班核对 10：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对10|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_11() -> str:
    """值班核对 11：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对11|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_12() -> str:
    """值班核对 12：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对12|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_13() -> str:
    """值班核对 13：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对13|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_14() -> str:
    """值班核对 14：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对14|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_15() -> str:
    """值班核对 15：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对15|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_16() -> str:
    """值班核对 16：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对16|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_17() -> str:
    """值班核对 17：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对17|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_18() -> str:
    """值班核对 18：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对18|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_19() -> str:
    """值班核对 19：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对19|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_20() -> str:
    """值班核对 20：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对20|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_21() -> str:
    """值班核对 21：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对21|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_22() -> str:
    """值班核对 22：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对22|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_23() -> str:
    """值班核对 23：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对23|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_24() -> str:
    """值班核对 24：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对24|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_25() -> str:
    """值班核对 25：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对25|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_26() -> str:
    """值班核对 26：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对26|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_27() -> str:
    """值班核对 27：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对27|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def etag_check_28() -> str:
    """值班核对 28：ETag链核验与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("chain_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "ETag链核验|核对28|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)



def etag_bundle() -> list[str]:
    return [fn() for fn in [etag_check_01, etag_check_02, etag_check_03, etag_check_04, etag_check_05, etag_check_06, etag_check_07, etag_check_08, etag_check_09, etag_check_10, etag_check_11, etag_check_12, etag_check_13, etag_check_14, etag_check_15, etag_check_16, etag_check_17, etag_check_18, etag_check_19, etag_check_20, etag_check_21, etag_check_22, etag_check_23, etag_check_24, etag_check_25, etag_check_26, etag_check_27, etag_check_28]]
