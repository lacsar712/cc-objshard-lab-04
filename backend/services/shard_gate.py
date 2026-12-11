# -*- coding: utf-8 -*-
"""联读门闩 · 对象分片上传与完整性链。"""
from __future__ import annotations

from typing import Any

from db import connect
from services.shard_core import probe_manifest, session_decision

TABLES = [('buckets', 'bucket_book', '桶册登记'), ('sessions', 'shard_session', '分片会话'), ('parts', 'shard_part', '分片落盘'), ('etags', 'etag_chain', 'ETag链核验'), ('completes', 'merge_complete', '合并完成'), ('lifecycles', 'lifecycle_policy', '生命周期策略'), ('releases', 'outbound_sign', '出站签发')]
BAD = ("缺口", "摘要不符", "尺寸越界", "已中止", "已过期")


def snapshot(ref: str = "") -> dict[str, Any]:
    with connect() as conn:
        packs = {
            "buckets": conn.execute("SELECT * FROM bucket_book ORDER BY id DESC LIMIT 8").fetchall(),
            "sessions": conn.execute("SELECT * FROM shard_session ORDER BY id DESC LIMIT 8").fetchall(),
            "parts": conn.execute("SELECT * FROM shard_part ORDER BY id DESC LIMIT 8").fetchall(),
            "etags": conn.execute("SELECT * FROM etag_chain ORDER BY id DESC LIMIT 8").fetchall(),
            "completes": conn.execute("SELECT * FROM merge_complete ORDER BY id DESC LIMIT 8").fetchall(),
            "lifecycles": conn.execute("SELECT * FROM lifecycle_policy ORDER BY id DESC LIMIT 8").fetchall(),
            "releases": conn.execute("SELECT * FROM outbound_sign ORDER BY id DESC LIMIT 8").fetchall(),
        }
    out = {key: [dict(row) for row in rows] for key, rows in packs.items()}
    checks = []
    for key, rows in out.items():
        ok = bool(rows)
        detail = "已有记录" if ok else "尚无记录"
        if ref:
            detail += " · 引用=" + ref
        checks.append({"title": key, "ok": ok, "detail": detail})
    from services.rules import rules_bundle

    return {
        "ref": ref,
        "pages": out,
        "rules": rules_bundle(),
        "readiness": {"summary_zh": "分片完整性链齐套概览", "checks": checks},
    }


def _review_sessions() -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    with connect() as conn:
        sessions = [dict(row) for row in conn.execute("SELECT * FROM shard_session").fetchall()]
        for item in sessions:
            sno = str(item.get("session_no") or "")
            parts = [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM shard_part WHERE session_no=? ORDER BY id",
                    (sno,),
                ).fetchall()
            ]
            try:
                numbers = sorted(int(float(part["part_no"])) for part in parts)
            except (TypeError, ValueError):
                found.append({"kind": "尺寸越界", "ref": sno, "text": "分片号无法读取"})
                continue
            if parts and numbers != list(range(1, len(numbers) + 1)):
                found.append({"kind": "缺口", "ref": sno, "text": "分片序号不连续"})
            try:
                declared = int(float(item.get("declared_parts") or 0))
            except (TypeError, ValueError):
                declared = 0
            decision = session_decision(str(item.get("status") or ""), len(parts), declared)
            if decision.get("status") != "成功":
                found.append({"kind": "已中止", "ref": sno, "text": str(decision.get("reason") or "")})
            elif decision.get("next_status") == "待核" and str(item.get("status")) == "进行中":
                found.append({"kind": "待核", "ref": sno, "text": str(decision.get("reason") or "")})
            chains = [
                dict(row)
                for row in conn.execute("SELECT * FROM etag_chain WHERE session_no=?", (sno,)).fetchall()
            ]
            for chain in chains:
                etag = str(chain.get("composite_etag") or "")
                if "-" not in etag:
                    found.append({"kind": "摘要不符", "ref": chain.get("chain_no"), "text": "组合摘要缺少片数后缀"})
                    continue
                suffix = etag.rsplit("-", 1)[-1]
                try:
                    recorded = int(float(chain.get("part_count") or 0))
                except (TypeError, ValueError):
                    recorded = -1
                if suffix.isdigit() and int(suffix) != recorded:
                    found.append(
                        {
                            "kind": "摘要不符",
                            "ref": chain.get("chain_no"),
                            "text": "组合摘要片数后缀与登记片数不一致",
                        }
                    )
    return found


def triage() -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    snap = snapshot()
    for check in snap["readiness"]["checks"]:
        if not check["ok"]:
            items.append({"kind": "缺册", "ref": check["title"], "text": check["detail"]})
    marks = ",".join("'" + item + "'" for item in BAD)
    for _slug, table, title in TABLES:
        with connect() as conn:
            bad = conn.execute(
                f"SELECT count(*) AS c FROM {table} WHERE status IN ({marks})"
            ).fetchone()["c"]
        if bad:
            items.append({"kind": "链上异常", "ref": title, "text": f"有{bad}条异常状态"})
    items.extend(_review_sessions())
    # 合并未闭环：合并完成、生命周期策略、分片会话三处一并给出阻断提示。
    from services import merge_gate

    for m in merge_gate.unclosed_merges():
        obj = str(m.get("object_key") or m.get("bucket_code") or "未知对象")
        items.append(
            {
                "kind": "合并未闭环",
                "ref": str(m.get("merge_no") or ""),
                "text": (
                    f"{obj} 分片字节流重组未闭环，生命周期策略禁止新增规则，"
                    "分片会话队列不可下发策略"
                ),
            }
        )
    from services.rules import all_rule_entries

    for entry in all_rule_entries():
        if entry.get("status") in {"草稿", "缺口", "失败"}:
            items.append({"kind": "规则提示", "ref": entry["slug"], "text": entry["hint"]})
    return {"count": len(items), "items": items}


def board() -> dict[str, Any]:
    from services.rules import rules_bundle

    return {
        "title": "对象分片上传与完整性链",
        "triage": triage(),
        "chain": "桶册登记 → 分片会话 → 分片落盘 → ETag链核验 → 合并完成 → 生命周期策略 → 出站签发",
        "rules": rules_bundle(),
    }


def run_probe(manifest: dict | None) -> dict[str, Any]:
    return probe_manifest(manifest or {})
