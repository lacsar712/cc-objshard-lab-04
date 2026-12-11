# -*- coding: utf-8 -*-
from __future__ import annotations

ALLOWED = {'bucket_book': ['草稿', '进行中', '待核', '已核对', '待合并', '已合并', '已过期', '已中止', '缺口', '摘要不符', '尺寸越界', '已完成', '已签发', '待出站', '策略生效', '观察中'], 'shard_session': ['草稿', '进行中', '待核', '已核对', '待合并', '已合并', '已过期', '已中止', '缺口', '摘要不符', '尺寸越界', '已完成', '已签发', '待出站', '策略生效', '观察中'], 'shard_part': ['草稿', '进行中', '待核', '已核对', '待合并', '已合并', '已过期', '已中止', '缺口', '摘要不符', '尺寸越界', '已完成', '已签发', '待出站', '策略生效', '观察中'], 'etag_chain': ['草稿', '进行中', '待核', '已核对', '待合并', '已合并', '已过期', '已中止', '缺口', '摘要不符', '尺寸越界', '已完成', '已签发', '待出站', '策略生效', '观察中'], 'merge_complete': ['草稿', '进行中', '待核', '已核对', '待合并', '已合并', '已过期', '已中止', '缺口', '摘要不符', '尺寸越界', '已完成', '已签发', '待出站', '策略生效', '观察中'], 'lifecycle_policy': ['草稿', '进行中', '待核', '已核对', '待合并', '已合并', '已过期', '已中止', '缺口', '摘要不符', '尺寸越界', '已完成', '已签发', '待出站', '策略生效', '观察中'], 'outbound_sign': ['草稿', '进行中', '待核', '已核对', '待合并', '已合并', '已过期', '已中止', '缺口', '摘要不符', '尺寸越界', '已完成', '已签发', '待出站', '策略生效', '观察中']}


def validate_status(table: str, status: str) -> None:
    allowed = ALLOWED.get(table)
    if allowed is None:
        return
    if status not in allowed:
        raise ValueError(f"状态不允许: {status}")


def transition_note(table: str, old: str, new: str) -> str:
    return f"{table} {old} -> {new}"


def policy_bundle() -> dict:
    return {
        "product": "cc-objshard-lab",
        "title": "对象分片上传与完整性链",
        "chain": "桶册登记 → 分片会话 → 分片落盘 → ETag链核验 → 合并完成 → 生命周期策略 → 出站签发",
        "tables": list(ALLOWED.keys()),
        "port": 15300,
    }
