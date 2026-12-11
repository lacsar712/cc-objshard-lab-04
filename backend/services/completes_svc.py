# -*- coding: utf-8 -*-
"""对象分片完整性台 · 合并完成。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso
from services import merge_gate
from services.policy import validate_status

_NUM = ('merged_bytes',)


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    # 合并完成联读 ETag链 → 分片会话，带出归属桶/对象键与闭环状态。
    return merge_gate.merges_view()[:limit]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM merge_complete WHERE id=?", (item_id,)).fetchone()
        if not row:
            return None
        merges = merge_gate._merge_rows(conn)
    base = dict(row)
    for m in merges:
        if m.get("id") == base.get("id"):
            base = m
            break
    return merge_gate.enrich_merge(base)


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", "草稿")
    data.setdefault("note", "")
    for key in ['merge_no', 'chain_no', 'object_etag', 'merged_bytes']:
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
    cols = ['merge_no', 'chain_no', 'object_etag', 'merged_bytes', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(col) for col in cols]
    placeholders = ", ".join("?" for _ in cols)
    # 与策略写口共用同一把写锁：详情写口与策略写口并发时互斥，避免状态被交错搅偏。
    with merge_gate.WRITE_LOCK:
        with connect() as conn:
            cur = conn.execute(
                "INSERT INTO merge_complete (" + ", ".join(cols) + ") VALUES (" + placeholders + ")",
                values,
            )
            conn.commit()
            item_id = int(cur.lastrowid)
    audit("merge_complete", item_id, "create", "合并完成写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    validate_status("merge_complete", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    with merge_gate.WRITE_LOCK:
        with connect() as conn:
            conn.execute(
                "UPDATE merge_complete SET status=?, updated_at=? WHERE id=?",
                (status, now_iso(), item_id),
            )
            conn.commit()
    audit("merge_complete", item_id, "status", str(old.get("status")) + " -> " + status, actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("记录不存在")
    return item


def summarize() -> dict[str, Any]:
    rows = list_items(500)
    by_status: dict[str, int] = {}
    closed = 0
    unclosed = 0
    for row in rows:
        label = str(row.get("status") or "未知")
        by_status[label] = by_status.get(label, 0) + 1
        if row.get("merge_closed"):
            closed += 1
        else:
            unclosed += 1
    return {
        "title": "合并完成",
        "table": "merge_complete",
        "total": len(rows),
        "by_status": by_status,
        "closed": closed,
        "unclosed": unclosed,
        "merge_blocked": unclosed > 0,
    }


def duty_checks() -> list[str]:
    return comp_bundle()


def page_bundle() -> dict[str, Any]:
    rows = duty_checks()
    return {
        "service": "completes_svc",
        "title": "合并完成",
        "table": "merge_complete",
        "summary": summarize(),
        "checks": len(rows),
        "sample": rows[:3],
        "note": "合并完成承接对象分片主链，下游联读走完整性门闩。",
        "key_field": "merge_no",
        "gate": merge_gate.closure_overview(),
    }

def comp_check_01() -> str:
    """值班核对 1：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对1|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_02() -> str:
    """值班核对 2：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对2|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_03() -> str:
    """值班核对 3：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对3|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_04() -> str:
    """值班核对 4：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对4|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_05() -> str:
    """值班核对 5：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对5|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_06() -> str:
    """值班核对 6：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对6|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_07() -> str:
    """值班核对 7：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对7|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_08() -> str:
    """值班核对 8：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对8|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_09() -> str:
    """值班核对 9：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对9|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_10() -> str:
    """值班核对 10：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对10|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_11() -> str:
    """值班核对 11：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对11|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_12() -> str:
    """值班核对 12：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对12|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_13() -> str:
    """值班核对 13：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对13|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_14() -> str:
    """值班核对 14：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对14|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_15() -> str:
    """值班核对 15：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对15|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_16() -> str:
    """值班核对 16：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对16|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_17() -> str:
    """值班核对 17：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对17|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_18() -> str:
    """值班核对 18：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对18|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_19() -> str:
    """值班核对 19：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对19|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_20() -> str:
    """值班核对 20：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对20|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_21() -> str:
    """值班核对 21：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对21|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_22() -> str:
    """值班核对 22：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对22|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_23() -> str:
    """值班核对 23：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对23|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_24() -> str:
    """值班核对 24：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对24|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_25() -> str:
    """值班核对 25：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对25|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_26() -> str:
    """值班核对 26：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对26|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_27() -> str:
    """值班核对 27：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对27|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def comp_check_28() -> str:
    """值班核对 28：合并完成与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("merge_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "合并完成|核对28|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)



def comp_bundle() -> list[str]:
    return [fn() for fn in [comp_check_01, comp_check_02, comp_check_03, comp_check_04, comp_check_05, comp_check_06, comp_check_07, comp_check_08, comp_check_09, comp_check_10, comp_check_11, comp_check_12, comp_check_13, comp_check_14, comp_check_15, comp_check_16, comp_check_17, comp_check_18, comp_check_19, comp_check_20, comp_check_21, comp_check_22, comp_check_23, comp_check_24, comp_check_25, comp_check_26, comp_check_27, comp_check_28]]
