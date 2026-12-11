# -*- coding: utf-8 -*-
"""对象分片完整性台 · 生命周期策略。"""
from __future__ import annotations

import threading
from typing import Any

from db import audit, connect, now_iso
from services import merge_gate
from services.policy import validate_status

_NUM = ('abort_days', 'expire_days')

# 每个桶一把锁：针对同一未闭环对象的两路并发抢存互斥，
# 配合全局 WRITE_LOCK 与数据库唯一索引，杜绝策略主行双写。
_BUCKET_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()


def _bucket_lock(bucket: str) -> threading.Lock:
    with _LOCKS_GUARD:
        lock = _BUCKET_LOCKS.get(bucket)
        if lock is None:
            lock = threading.Lock()
            _BUCKET_LOCKS[bucket] = lock
    return lock


def _enrich(row: dict[str, Any], states: dict[str, dict] | None = None) -> dict[str, Any]:
    """给策略主行补上"与合并状态账实相符"的核对字段。

    未闭环下的策略属于影子策略，不能当作生效规则。
    """
    row = dict(row)
    if states is None:
        states = merge_gate.bucket_states()
    st = states.get(str(row.get("bucket_code") or ""), {"blocked": False, "reason": ""})
    blocked = bool(st.get("blocked"))
    row["merge_closed"] = not blocked
    row["closure_state"] = "未闭环" if blocked else "已闭环"
    row["shadow"] = blocked
    row["effective"] = not blocked
    row["blocked_reason"] = str(st.get("reason") or "")
    return row


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM lifecycle_policy ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        states = merge_gate.bucket_states(conn)
    return [_enrich(r, states) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM lifecycle_policy WHERE id=?", (item_id,)).fetchone()
    return _enrich(dict(row)) if row else None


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
    bucket = str(data["bucket_code"])
    now = now_iso()
    data["created_at"] = now
    data["updated_at"] = now
    data["actor"] = actor or "system"
    cols = ['policy_no', 'bucket_code', 'abort_days', 'expire_days', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(col) for col in cols]
    placeholders = ", ".join("?" for _ in cols)
    # 互斥临界区：同一桶串行 + 全局写锁 + 数据库事务，门闩判定与主行落库同生共死。
    with _bucket_lock(bucket):
        with merge_gate.WRITE_LOCK:
            conn = connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                gate = merge_gate.bucket_gate(bucket, conn=conn)
                if gate["blocked"]:
                    raise merge_gate.MergeNotClosed(gate["reason"], gate)
                # 策略主行 upsert：同一桶只留一条主行，并发抢存幂等，绝不双写。
                conn.execute(
                    "INSERT INTO lifecycle_policy (" + ", ".join(cols) + ") VALUES (" + placeholders + ") "
                    "ON CONFLICT(bucket_code) DO UPDATE SET "
                    "policy_no=excluded.policy_no, abort_days=excluded.abort_days, "
                    "expire_days=excluded.expire_days, status=excluded.status, "
                    "note=excluded.note, actor=excluded.actor, updated_at=excluded.updated_at",
                    values,
                )
                conn.commit()
                row = conn.execute(
                    "SELECT id FROM lifecycle_policy WHERE bucket_code=?", (bucket,)
                ).fetchone()
                item_id = int(row["id"])
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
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
    # 未闭环的影子策略严禁落成生效规则。
    if status in merge_gate.EFFECTIVE_STATUSES:
        gate = merge_gate.bucket_gate(str(old.get("bucket_code") or ""))
        if gate["blocked"]:
            raise merge_gate.MergeNotClosed(gate["reason"], gate)
    with merge_gate.WRITE_LOCK:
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
    effective = 0
    shadow = 0
    for row in rows:
        label = str(row.get("status") or "未知")
        by_status[label] = by_status.get(label, 0) + 1
        if row.get("shadow"):
            shadow += 1
        else:
            effective += 1
    overview = merge_gate.closure_overview()
    return {
        "title": "生命周期策略",
        "table": "lifecycle_policy",
        "total": len(rows),
        "by_status": by_status,
        "effective": effective,
        "shadow": shadow,
        "reconciled": effective,
        "merge_blocked": overview["blocked"],
        "unclosed_count": overview["unclosed_count"],
        "blocked_reason": overview["reason"],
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
        "gate": merge_gate.closure_overview(),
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
