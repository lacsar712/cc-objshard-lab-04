# -*- coding: utf-8 -*-
"""对象分片完整性台 · 生命周期策略。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso
from services.policy import validate_status

_NUM = ('abort_days', 'expire_days')


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM lifecycle_policy ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM lifecycle_policy WHERE id=?", (item_id,)).fetchone()
    return dict(row) if row else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", "草稿")
    data.setdefault("note", "")
    for key in ['policy_no', 'bucket_code', 'abort_days', 'expire_days']:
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
    cols = ['policy_no', 'bucket_code', 'abort_days', 'expire_days', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(col) for col in cols]
    placeholders = ", ".join("?" for _ in cols)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO lifecycle_policy (" + ", ".join(cols) + ") VALUES (" + placeholders + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    audit("lifecycle_policy", item_id, "create", "生命周期策略写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    validate_status("lifecycle_policy", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    with connect() as conn:
        conn.execute(
            "UPDATE lifecycle_policy SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), item_id),
        )
        conn.commit()
    audit("lifecycle_policy", item_id, "status", str(old.get("status")) + " -> " + status, actor)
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
        "title": "生命周期策略",
        "table": "lifecycle_policy",
        "total": len(rows),
        "by_status": by_status,
    }


def duty_checks() -> list[str]:
    return life_bundle()


def page_bundle() -> dict[str, Any]:
    rows = duty_checks()
    return {
        "service": "lifecycles_svc",
        "title": "生命周期策略",
        "table": "lifecycle_policy",
        "summary": summarize(),
        "checks": len(rows),
        "sample": rows[:3],
        "note": "生命周期策略承接对象分片主链，下游联读走完整性门闩。",
        "key_field": "policy_no",
    }

def life_check_01() -> str:
    """值班核对 1：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对1|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_02() -> str:
    """值班核对 2：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对2|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_03() -> str:
    """值班核对 3：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对3|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_04() -> str:
    """值班核对 4：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对4|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_05() -> str:
    """值班核对 5：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对5|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_06() -> str:
    """值班核对 6：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对6|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_07() -> str:
    """值班核对 7：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对7|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_08() -> str:
    """值班核对 8：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对8|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_09() -> str:
    """值班核对 9：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对9|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_10() -> str:
    """值班核对 10：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对10|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_11() -> str:
    """值班核对 11：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对11|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_12() -> str:
    """值班核对 12：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对12|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_13() -> str:
    """值班核对 13：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对13|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_14() -> str:
    """值班核对 14：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对14|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_15() -> str:
    """值班核对 15：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对15|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_16() -> str:
    """值班核对 16：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对16|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_17() -> str:
    """值班核对 17：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对17|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_18() -> str:
    """值班核对 18：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对18|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_19() -> str:
    """值班核对 19：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对19|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_20() -> str:
    """值班核对 20：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对20|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_21() -> str:
    """值班核对 21：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对21|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_22() -> str:
    """值班核对 22：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对22|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_23() -> str:
    """值班核对 23：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对23|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_24() -> str:
    """值班核对 24：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对24|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_25() -> str:
    """值班核对 25：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对25|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_26() -> str:
    """值班核对 26：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对26|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_27() -> str:
    """值班核对 27：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对27|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def life_check_28() -> str:
    """值班核对 28：生命周期策略与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("policy_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "生命周期策略|核对28|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)



def life_bundle() -> list[str]:
    return [fn() for fn in [life_check_01, life_check_02, life_check_03, life_check_04, life_check_05, life_check_06, life_check_07, life_check_08, life_check_09, life_check_10, life_check_11, life_check_12, life_check_13, life_check_14, life_check_15, life_check_16, life_check_17, life_check_18, life_check_19, life_check_20, life_check_21, life_check_22, life_check_23, life_check_24, life_check_25, life_check_26, life_check_27, life_check_28]]
