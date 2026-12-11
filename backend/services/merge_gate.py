# -*- coding: utf-8 -*-
"""合并闭环门闩：合并完成 → 生命周期策略 → 分片会话 的顺序锁。

设计目标（对应缺陷单）：
- 合并完成详情只要还停在"分片字节流重组未闭环"，生命周期策略就不得新增任何规则记录；
- 合并完成详情、生命周期策略列表、分片会话队列三处一并给出"合并未闭环"阻断提示；
- 分片会话队列不得把未闭环对象提前标成"可下发策略"；
- "合并未闭环"标记与"可推策略"标记严禁并写，二者由同一数据源推导，绝不双边并存；
- 并发抢存同一对象的中止天数时，用互斥锁 + 唯一约束兜底，避免策略主行双写、会话侧计数被搅偏。
"""
from __future__ import annotations

import threading
from typing import Any

from db import connect

# 合并完成状态里，哪些算"分片字节流重组已闭环"。
# 已合并/已完成/待出站/已签发/策略生效：字节流重组已定稿，可以承接生命周期策略。
CLOSED_STATUSES = {"已合并", "已完成", "待出站", "已签发", "策略生效"}

# 这些状态代表"策略已生效/已下发"，未闭环时严禁落到这些状态。
EFFECTIVE_STATUSES = {"策略生效"}

UNCLOSED_REASON = "分片字节流重组未闭环"
GATE_REASON = "合并未闭环，禁止新增生命周期策略"
NO_MERGE_REASON = "尚无合并完成记录，分片字节流重组未闭环"

# 进程内写互斥锁：所有"看合并状态 → 写策略主行"的临界区都走它，
# 保证两路并发请求不会交错造成策略主行双写、会话侧统计计数被搅偏。
WRITE_LOCK = threading.RLock()


class MergeNotClosed(ValueError):
    """合并未闭环时抛出的阻断异常。携带结构化门闩信息，HTTP 层映射为 409。"""

    status_code = 409

    def __init__(self, reason: str, gate: dict | None = None):
        super().__init__(reason)
        self.gate = gate or {}


def is_closed_status(status: Any) -> bool:
    return str(status or "") in CLOSED_STATUSES


def _merge_rows(conn=None) -> list[dict]:
    """合并完成联读 ETag链 → 分片会话，带上归属桶与对象键。"""
    sql = (
        "SELECT m.*, "
        "e.session_no AS session_no, "
        "s.bucket_code AS bucket_code, "
        "s.object_key AS object_key "
        "FROM merge_complete m "
        "LEFT JOIN etag_chain e ON e.chain_no = m.chain_no "
        "LEFT JOIN shard_session s ON s.session_no = e.session_no "
        "ORDER BY m.id DESC"
    )
    if conn is not None:
        rows = conn.execute(sql).fetchall()
    else:
        with connect() as c:
            rows = c.execute(sql).fetchall()
    return [dict(r) for r in rows]


def merges_view(conn=None) -> list[dict]:
    return [enrich_merge(r) for r in _merge_rows(conn)]


def enrich_merge(row: dict) -> dict:
    """给合并完成行补上闭环状态字段（单一数据源，严禁与可推策略并写）。"""
    closed = is_closed_status(row.get("status"))
    row["merge_closed"] = closed
    row["closed"] = closed
    row["closure_state"] = "已闭环" if closed else "未闭环"
    row["blocked_reason"] = "" if closed else UNCLOSED_REASON
    row["policy_blocked"] = not closed
    return row


def unclosed_merges(conn=None) -> list[dict]:
    return [m for m in merges_view(conn) if not m["merge_closed"]]


def bucket_states(conn=None) -> dict[str, dict]:
    """每个桶的合并闭环门闩状态。桶内有任一未闭环合并即视为被阻断。"""
    states: dict[str, dict] = {}
    for row in _merge_rows(conn):
        bucket = str(row.get("bucket_code") or "")
        if not bucket:
            continue
        st = states.setdefault(
            bucket,
            {"bucket_code": bucket, "blocked": False, "unclosed": [], "merge_total": 0},
        )
        st["merge_total"] += 1
        if not is_closed_status(row.get("status")):
            st["blocked"] = True
            st["unclosed"].append(enrich_merge(dict(row)))
    for st in states.values():
        st["reason"] = GATE_REASON if st["blocked"] else ""
    return states


def bucket_gate(bucket_code: str, conn=None) -> dict:
    """某个桶是否允许新增生命周期策略。桶内有未闭环合并 → 阻断。"""
    bucket = str(bucket_code or "")
    st = bucket_states(conn).get(bucket)
    if st is None:
        return {"bucket_code": bucket, "blocked": False, "reason": "", "unclosed": [], "merge_total": 0}
    return st


def session_dispatch(session_row: dict, merges: list[dict] | None = None) -> dict:
    """分片会话队列里某个对象的"可下发策略"状态。

    只有归属对象的合并完成已闭环，才可下发策略；否则一律不可，
    并写明未闭环原因。未闭环标记与可推策略标记由这里统一推导，绝不并写。
    """
    if merges is None:
        merges = _merge_rows()
    session_no = str(session_row.get("session_no") or "")
    bucket = str(session_row.get("bucket_code") or "")
    related = [m for m in merges if str(m.get("session_no") or "") == session_no]
    if not related and bucket:
        related = [m for m in merges if str(m.get("bucket_code") or "") == bucket]
    if not related:
        return {
            "policy_dispatchable": False,
            "dispatchable": False,
            "merge_closed": False,
            "closure_state": "未闭环",
            "blocked_reason": NO_MERGE_REASON,
        }
    if any(not is_closed_status(m.get("status")) for m in related):
        return {
            "policy_dispatchable": False,
            "dispatchable": False,
            "merge_closed": False,
            "closure_state": "未闭环",
            "blocked_reason": UNCLOSED_REASON,
        }
    return {
        "policy_dispatchable": True,
        "dispatchable": True,
        "merge_closed": True,
        "closure_state": "已闭环",
        "blocked_reason": "",
    }


def closure_overview(conn=None) -> dict:
    """给 HTTP/前端用的总览：是否整体阻断 + 未闭环明细。"""
    unclosed = unclosed_merges(conn)
    return {
        "blocked": bool(unclosed),
        "reason": GATE_REASON if unclosed else "",
        "unclosed": unclosed,
        "unclosed_count": len(unclosed),
    }
