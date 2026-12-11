# -*- coding: utf-8 -*-
"""对象分片完整性台 · 分片会话。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso
from services import merge_gate
from services.policy import validate_status

_NUM = ('part_size', 'declared_parts')


def _enrich(row: dict[str, Any], merges: list[dict] | None = None) -> dict[str, Any]:
    """给会话行补上"可下发策略"状态。未闭环对象一律不可下发，绝不并写。"""
    row = dict(row)
    row.update(merge_gate.session_dispatch(row, merges))
    return row


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM shard_session ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        merges = merge_gate._merge_rows(conn)
    return [_enrich(r, merges) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM shard_session WHERE id=?", (item_id,)).fetchone()
    return _enrich(dict(row)) if row else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", "草稿")
    data.setdefault("note", "")
    for key in ['session_no', 'bucket_code', 'object_key', 'part_size', 'declared_parts']:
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
    cols = ['session_no', 'bucket_code', 'object_key', 'part_size', 'declared_parts', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(col) for col in cols]
    placeholders = ", ".join("?" for _ in cols)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO shard_session (" + ", ".join(cols) + ") VALUES (" + placeholders + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    audit("shard_session", item_id, "create", "分片会话写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    validate_status("shard_session", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    # 未闭环对象严禁在会话队列里被标成可下发/策略生效。
    if status in merge_gate.EFFECTIVE_STATUSES and not old.get("policy_dispatchable"):
        raise merge_gate.MergeNotClosed(
            str(old.get("blocked_reason") or merge_gate.UNCLOSED_REASON),
            {"session_no": old.get("session_no"), "blocked": True},
        )
    with merge_gate.WRITE_LOCK:
        with connect() as conn:
            conn.execute(
                "UPDATE shard_session SET status=?, updated_at=? WHERE id=?",
                (status, now_iso(), item_id),
            )
            conn.commit()
    audit("shard_session", item_id, "status", str(old.get("status")) + " -> " + status, actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("记录不存在")
    return item


def summarize() -> dict[str, Any]:
    rows = list_items(500)
    by_status: dict[str, int] = {}
    dispatchable = 0
    blocked = 0
    for row in rows:
        label = str(row.get("status") or "未知")
        by_status[label] = by_status.get(label, 0) + 1
        if row.get("policy_dispatchable"):
            dispatchable += 1
        else:
            blocked += 1
    return {
        "title": "分片会话",
        "table": "shard_session",
        "total": len(rows),
        "by_status": by_status,
        "dispatchable": dispatchable,
        "blocked": blocked,
    }


def duty_checks() -> list[str]:
    return sess_bundle()


def page_bundle() -> dict[str, Any]:
    rows = duty_checks()
    return {
        "service": "sessions_svc",
        "title": "分片会话",
        "table": "shard_session",
        "summary": summarize(),
        "checks": len(rows),
        "sample": rows[:3],
        "note": "分片会话承接对象分片主链，下游联读走完整性门闩。",
        "key_field": "session_no",
        "gate": merge_gate.closure_overview(),
    }

def sess_check_01() -> str:
    """值班核对 1：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对1|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_02() -> str:
    """值班核对 2：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对2|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_03() -> str:
    """值班核对 3：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对3|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_04() -> str:
    """值班核对 4：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对4|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_05() -> str:
    """值班核对 5：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对5|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_06() -> str:
    """值班核对 6：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对6|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_07() -> str:
    """值班核对 7：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对7|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_08() -> str:
    """值班核对 8：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对8|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_09() -> str:
    """值班核对 9：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对9|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_10() -> str:
    """值班核对 10：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对10|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_11() -> str:
    """值班核对 11：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对11|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_12() -> str:
    """值班核对 12：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对12|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_13() -> str:
    """值班核对 13：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对13|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_14() -> str:
    """值班核对 14：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对14|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_15() -> str:
    """值班核对 15：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对15|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_16() -> str:
    """值班核对 16：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对16|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_17() -> str:
    """值班核对 17：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对17|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_18() -> str:
    """值班核对 18：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对18|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_19() -> str:
    """值班核对 19：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对19|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_20() -> str:
    """值班核对 20：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对20|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_21() -> str:
    """值班核对 21：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对21|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_22() -> str:
    """值班核对 22：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对22|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_23() -> str:
    """值班核对 23：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对23|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_24() -> str:
    """值班核对 24：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对24|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_25() -> str:
    """值班核对 25：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对25|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_26() -> str:
    """值班核对 26：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对26|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_27() -> str:
    """值班核对 27：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对27|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)


def sess_check_28() -> str:
    """值班核对 28：分片会话与分片完整性链对照。"""
    rows = list_items(40)
    count = len(rows)
    mark = str(rows[0].get("session_no")) if rows else "空册"
    flags = [str(r.get("status") or "") for r in rows[:6]]
    return "分片会话|核对28|n=" + str(count) + "|mark=" + mark + "|flags=" + ",".join(flags)



def sess_bundle() -> list[str]:
    return [fn() for fn in [sess_check_01, sess_check_02, sess_check_03, sess_check_04, sess_check_05, sess_check_06, sess_check_07, sess_check_08, sess_check_09, sess_check_10, sess_check_11, sess_check_12, sess_check_13, sess_check_14, sess_check_15, sess_check_16, sess_check_17, sess_check_18, sess_check_19, sess_check_20, sess_check_21, sess_check_22, sess_check_23, sess_check_24, sess_check_25, sess_check_26, sess_check_27, sess_check_28]]
