# -*- coding: utf-8 -*-
from __future__ import annotations

RULES = [{'slug': 'buckets', 'table': 'bucket_book', 'title': '桶册登记', 'hint': '桶册登记后才能开分片会话，配额与存储档写在桶上。', 'status': '提示'}, {'slug': 'sessions', 'table': 'shard_session', 'title': '分片会话', 'hint': '分片会话须绑定已登记桶，并写明对象键、标称片长和声明片数。', 'status': '提示'}, {'slug': 'parts', 'table': 'shard_part', 'title': '分片落盘', 'hint': '分片落盘按会话号挂接，序号从 1 连续，非末片不得短于最小片长。', 'status': '提示'}, {'slug': 'etags', 'table': 'etag_chain', 'title': 'ETag链核验', 'hint': 'ETag 链把各片摘要按序号拼接后再取摘要，后缀片数必须与登记片数一致。', 'status': '提示'}, {'slug': 'completes', 'table': 'merge_complete', 'title': '合并完成', 'hint': '合并完成只接受已经对上的组合摘要，合并字节等于各片长度之和。', 'status': '提示'}, {'slug': 'lifecycles', 'table': 'lifecycle_policy', 'title': '生命周期策略', 'hint': '生命周期里未完成会话的中止天数必须小于对象到期天数。', 'status': '提示'}, {'slug': 'releases', 'table': 'outbound_sign', 'title': '出站签发', 'hint': '出站签发只引用已合并的对象，票面写签发人与出站票。', 'status': '提示'}]


def rules_bundle() -> dict:
    return {"count": len(RULES), "items": RULES}


def all_rule_entries() -> list[dict]:
    return list(RULES)
