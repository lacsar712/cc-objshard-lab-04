# -*- coding: utf-8 -*-
"""分片会话、分片摘要、组合 ETag、合并与生命周期。"""
from __future__ import annotations

import hashlib
import time
from typing import Any

MIN_PART = 8
MAX_PARTS = 10000
MAX_PART_BYTES = 8_000_000
CLASS_ORDER = ("标准", "低频", "冷档", "边缘")


def _fail(reason: str) -> dict[str, Any]:
    return {"status": "失败", "reason": reason}


def _ok(**kwargs: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"status": "成功"}
    out.update(kwargs)
    return out


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "是"}


def part_digest(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def composite_etag(digests: list[str]) -> str:
    raw = b"".join(bytes.fromhex(item) for item in digests)
    return hashlib.md5(raw).hexdigest() + "-" + str(len(digests))


def public_dict(result: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in result.items():
        if isinstance(value, (bytes, bytearray)):
            out["preview"] = bytes(value)[:24].hex()
            continue
        if isinstance(value, dict):
            out[key] = public_dict(value)
            continue
        if isinstance(value, list):
            out[key] = [public_dict(item) if isinstance(item, dict) else item for item in value]
            continue
        out[key] = value
    return out


def new_upload_id(bucket: str, object_key: str) -> dict[str, Any]:
    try:
        if not str(bucket or "").strip() or not str(object_key or "").strip():
            return _fail("桶代号或对象键为空")
        if len(object_key) > 512:
            return _fail("对象键过长")
        raw = (bucket + "\n" + object_key + "\n" + str(time.time_ns())).encode("utf-8")
        upload_id = hashlib.sha256(raw).hexdigest()[:24]
        return _ok(upload_id=upload_id, bucket=bucket, object_key=object_key)
    except Exception as exc:
        return _fail("会话号生成异常：" + str(exc))


def session_decision(status: str, part_count: int, declared: int) -> dict[str, Any]:
    try:
        if status in {"已中止", "已过期"}:
            return _fail("会话已关闭，拒绝继续落盘")
        if status in {"已合并", "已签发", "已完成"}:
            return _fail("会话已合并，拒绝改分片")
        if declared < 1:
            return _fail("声明片数必须为正")
        if part_count > declared:
            return _fail("落盘片数超过声明")
        if part_count == declared and status in {"进行中", "草稿"}:
            return _ok(next_status="待核", reason="片数已齐，转入链核验")
        return _ok(next_status=status or "进行中", reason="仍可继续落盘")
    except Exception as exc:
        return _fail("会话判定异常：" + str(exc))


def transition_class(current: str, age_days: int, to_cold_days: int) -> dict[str, Any]:
    try:
        if int(to_cold_days) < 1:
            return _fail("转冷天数必须为正")
        cur = current or "标准"
        if cur not in CLASS_ORDER:
            return _fail("未知存储档")
        age = int(age_days)
        cold = int(to_cold_days)
        if age >= cold and cur == "标准":
            return _ok(storage_class="低频", moved=True, reason="达到转冷天数")
        if age >= cold * 2 and cur == "低频":
            return _ok(storage_class="冷档", moved=True, reason="达到冷档天数")
        return _ok(storage_class=cur, moved=False, reason="未到转换点")
    except Exception as exc:
        return _fail("存储档转换异常：" + str(exc))


def accept_part(part_number: Any, data: bytes, *, is_last: bool = False, declared_size: Any = None) -> dict[str, Any]:
    try:
        try:
            number = int(part_number)
        except (TypeError, ValueError):
            return _fail("分片序号无法读取")
        if number < 1 or number > MAX_PARTS:
            return _fail("分片序号越界")
        if data is None:
            return _fail("分片体缺失")
        if len(data) == 0:
            return _fail("空分片拒绝落盘")
        if len(data) > MAX_PART_BYTES:
            return _fail("单片超过上限")
        if not is_last and len(data) < MIN_PART:
            return _fail(f"非末片小于最小分片{MIN_PART}字节")
        if declared_size not in (None, ""):
            try:
                want = int(declared_size)
            except (TypeError, ValueError):
                return _fail("声明长度无法读取")
            if want != len(data):
                return _fail("声明长度与实体不符")
        return _ok(part_number=number, byte_len=len(data), body_md5=part_digest(data), is_last=bool(is_last))
    except Exception as exc:
        return _fail("落盘异常：" + str(exc))


def load_parts(spec: Any) -> dict[str, Any]:
    try:
        if not isinstance(spec, list) or not spec:
            return _fail("未提供分片列表")
        parts = []
        for item in spec:
            if not isinstance(item, dict):
                return _fail("分片条目格式不对")
            if isinstance(item.get("data"), (bytes, bytearray)):
                data = bytes(item["data"])
            else:
                hx = str(item.get("hex") or "")
                try:
                    data = bytes.fromhex(hx) if hx else b""
                except ValueError:
                    return _fail("分片十六进制无法解析")
            packed = {"part_number": item.get("part_number"), "data": data}
            if item.get("declared_size") not in (None, ""):
                packed["declared_size"] = item.get("declared_size")
            parts.append(packed)
        return _ok(parts=parts)
    except Exception as exc:
        return _fail("分片装载异常：" + str(exc))


def assemble_chain(parts: list[dict[str, Any]]) -> dict[str, Any]:
    try:
        if not parts:
            return _fail("没有可拼接的分片")
        ordered = sorted(parts, key=lambda item: int(item["part_number"]))
        numbers = [int(item["part_number"]) for item in ordered]
        if len(numbers) != len(set(numbers)):
            return _fail("分片序号重复")
        if numbers != list(range(1, len(numbers) + 1)):
            return _fail("分片序号不连续，存在缺口")
        digests: list[str] = []
        total = 0
        blobs: list[bytes] = []
        for index, item in enumerate(ordered):
            is_last = index == len(ordered) - 1
            if "data" in item:
                accepted = accept_part(
                    item["part_number"],
                    item["data"],
                    is_last=is_last,
                    declared_size=item.get("declared_size"),
                )
                if accepted.get("status") != "成功":
                    return accepted
                digests.append(str(accepted["body_md5"]))
                total += int(accepted["byte_len"])
                blobs.append(item["data"])
            else:
                digest = str(item.get("body_md5") or "")
                if len(digest) != 32:
                    return _fail("分片摘要长度不对")
                digests.append(digest)
                total += int(item.get("byte_len") or 0)
        etag = composite_etag(digests)
        merged = b"".join(blobs) if blobs else b""
        return _ok(
            part_count=len(ordered),
            composite_etag=etag,
            merged_bytes=len(merged) if blobs else total,
            merged=merged,
            digests=digests,
        )
    except Exception as exc:
        return _fail("拼链异常：" + str(exc))


def verify_etag(parts: list[dict[str, Any]], expect: str | None = None) -> dict[str, Any]:
    chain = assemble_chain(parts)
    if chain.get("status") != "成功":
        return chain
    wanted = (expect or "").strip().lower()
    if wanted and str(chain.get("composite_etag")) != wanted:
        return _fail("ETag链与期望不符：期望" + wanted + " 实得" + str(chain.get("composite_etag")))
    return chain


def complete_merge(parts: list[dict[str, Any]], expect: str | None = None) -> dict[str, Any]:
    chain = verify_etag(parts, expect)
    if chain.get("status") != "成功":
        return public_dict(chain)
    blob = chain.get("merged") or b""
    merged_bytes = len(blob) if isinstance(blob, (bytes, bytearray)) and blob else chain.get("merged_bytes")
    preview = blob[:24].hex() if isinstance(blob, (bytes, bytearray)) else ""
    return _ok(
        object_etag=chain.get("composite_etag"),
        merged_bytes=merged_bytes,
        part_count=chain.get("part_count"),
        preview=preview,
    )


def judge_lifecycle(
    abort_days: Any,
    expire_days: Any,
    age_days: Any,
    incomplete: Any,
    storage_class: str = "标准",
    to_cold_days: Any = 14,
) -> dict[str, Any]:
    try:
        abort_i = int(abort_days)
        expire_i = int(expire_days)
        age_i = int(age_days)
        cold_i = int(to_cold_days)
        open_session = _as_bool(incomplete)
        if abort_i < 1 or expire_i < 1:
            return _fail("天数必须为正")
        if age_i < 0:
            return _fail("已过天数不能为负")
        if abort_i >= expire_i:
            return _fail("未完成会话中止天数不得大于等于对象到期天数")
        moved = transition_class(storage_class or "标准", age_i, cold_i)
        if moved.get("status") != "成功":
            return moved
        actions: list[str] = []
        if open_session and age_i >= abort_i:
            actions.append("中止未完成会话")
        if (not open_session) and age_i >= expire_i:
            actions.append("对象到期清理")
        if open_session and age_i >= expire_i:
            actions.append("会话已超对象到期仍未合并")
        decision = "已触发" if actions else "观察中"
        return _ok(decision=decision, actions=actions, transition=moved)
    except Exception as exc:
        return _fail("生命周期判定异常：" + str(exc))


def probe_manifest(manifest: dict[str, Any] | None) -> dict[str, Any]:
    try:
        if not isinstance(manifest, dict):
            return _fail("探测体须为对象")
        loaded = load_parts(manifest.get("parts") or [])
        if loaded.get("status") != "成功":
            merge = loaded
        else:
            merge = complete_merge(loaded.get("parts") or [], manifest.get("expect_etag") or "")
        life = judge_lifecycle(
            manifest.get("abort_days") or 7,
            manifest.get("expire_days") or 30,
            manifest.get("age_days") or 0,
            manifest.get("incomplete"),
            str(manifest.get("storage_class") or "标准"),
            manifest.get("to_cold_days") or 14,
        )
        ok = merge.get("status") == "成功" and life.get("status") == "成功"
        return {
            "status": "成功" if ok else "失败",
            "merge": public_dict(merge),
            "lifecycle": life,
        }
    except Exception as exc:
        return _fail("探测异常：" + str(exc))
