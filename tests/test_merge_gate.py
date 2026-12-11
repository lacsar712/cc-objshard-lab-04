# -*- coding: utf-8 -*-
"""合并闭环顺序锁的回归与并发压测。

覆盖缺陷单点名的三类错误：
- 失败测甲：合并详情未闭环，策略列表主行却多了中止天数记录；
- 失败测乙：分片会话队列把未闭环对象错标成可下发策略；
- 争用失败测：两路并发抢存同一未闭环对象的中止天数，引发策略主行双写、会话计数被搅偏。
外加高并发压测：策略保存接口全程零失败。
"""
import json
import threading

import pytest


def _login(handle):
    status, body, _ctype, cookie, *_ = handle(
        "POST", "/api/login", {"username": "admin", "password": "admin123"}, {}, {}
    )
    assert status == 200
    return cookie[1]


def _call(handle, method, path, token, body=None):
    status, payload, ctype, _c, _d, _r = handle(
        method, path, body, {"objshard_session": token}, {}
    )
    data = json.loads(payload.decode("utf-8")) if payload else {}
    return status, data


def _make_object(handle, token, bucket, merge_status):
    """经 API 造一条 桶→会话→ETag链→合并完成 的链，合并状态由调用方给定。"""
    s, d = _call(handle, "POST", "/api/buckets", token, {
        "bucket_code": bucket, "region_code": "cn-north", "quota_gb": 100, "storage_class": "标准",
    })
    assert s == 200, d
    s, d = _call(handle, "POST", "/api/sessions", token, {
        "session_no": "SES-" + bucket, "bucket_code": bucket, "object_key": "obj/" + bucket,
        "part_size": 8, "declared_parts": 2,
    })
    assert s == 200, d
    s, d = _call(handle, "POST", "/api/etags", token, {
        "chain_no": "ET-" + bucket, "session_no": "SES-" + bucket, "part_count": 2,
        "composite_etag": "abc-2",
    })
    assert s == 200, d
    s, d = _call(handle, "POST", "/api/completes", token, {
        "merge_no": "MRG-" + bucket, "chain_no": "ET-" + bucket, "object_etag": "abc-2",
        "merged_bytes": 16, "status": merge_status,
    })
    assert s == 200, d


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("OBJSHARD_DATA", str(tmp_path / "gate"))
    from http_core import boot, handle

    boot()
    token = _login(handle)
    return handle, token


def test_unclosed_merge_blocks_policy_save(env):
    """失败测甲：未闭环时策略列表主行不得新增中止天数记录。"""
    handle, token = env
    _make_object(handle, token, "BKT-A", "待合并")  # 未闭环

    status, data = _call(handle, "POST", "/api/lifecycles", token, {
        "policy_no": "POL-A", "bucket_code": "BKT-A", "abort_days": 7, "expire_days": 30,
    })
    assert status == 409, data
    assert "未闭环" in data["error"]
    assert data.get("blocked") is True

    # 策略主行不得多出该桶的中止天数记录。
    _, lst = _call(handle, "GET", "/api/lifecycles", token)
    assert not [it for it in lst["items"] if it.get("bucket_code") == "BKT-A"]


def test_closed_merge_opens_policy_save(env):
    """合并闭环后，策略保存放行，三处状态一致。"""
    handle, token = env
    _make_object(handle, token, "BKT-B", "待出站")  # 已闭环

    status, data = _call(handle, "POST", "/api/lifecycles", token, {
        "policy_no": "POL-B", "bucket_code": "BKT-B", "abort_days": 7, "expire_days": 30,
    })
    assert status == 200, data
    assert data["item"]["merge_closed"] is True
    assert data["item"]["effective"] is True
    assert data["item"]["shadow"] is False


def test_session_queue_not_dispatchable_when_unclosed(env):
    """失败测乙：会话队列不得把未闭环对象错标成可下发策略。"""
    handle, token = env
    _make_object(handle, token, "BKT-C", "待合并")  # 未闭环

    _, lst = _call(handle, "GET", "/api/sessions", token)
    sess = [it for it in lst["items"] if it.get("bucket_code") == "BKT-C"]
    assert sess, "应能查到该对象的会话"
    for it in sess:
        assert it["policy_dispatchable"] is False
        assert it["dispatchable"] is False
        assert it["merge_closed"] is False
        assert "未闭环" in it["blocked_reason"]
        # 未闭环标记与可推策略标记严禁并写。
        assert not (it["merge_closed"] is False and it["policy_dispatchable"] is True)


def test_three_views_show_blocking_hint(env):
    """合并完成、生命周期策略、分片会话三处一并给出未闭环阻断提示。"""
    handle, token = env
    _make_object(handle, token, "BKT-D", "进行中")  # 未闭环

    _, comp = _call(handle, "GET", "/api/completes", token)
    m = [it for it in comp["items"] if it.get("merge_no") == "MRG-BKT-D"][0]
    assert m["merge_closed"] is False and m["closure_state"] == "未闭环"

    _, overview = _call(handle, "GET", "/api/gate/merge-closure", token)
    assert overview["blocked"] is True
    assert any(u.get("merge_no") == "MRG-BKT-D" for u in overview["unclosed"])

    _, tri = _call(handle, "GET", "/api/gate/triage", token)
    assert any(it["kind"] == "合并未闭环" for it in tri["items"])


def test_concurrent_saves_unclosed_no_double_write(env):
    """争用失败测：两路并发抢存同一未闭环对象，全部拒绝、无双写、计数不偏。"""
    handle, token = env
    _make_object(handle, token, "BKT-E", "待合并")  # 未闭环

    results = []

    def hit(i):
        results.append(_call(handle, "POST", "/api/lifecycles", token, {
            "policy_no": f"POL-E-{i}", "bucket_code": "BKT-E", "abort_days": 7, "expire_days": 30,
        })[0])

    threads = [threading.Thread(target=hit, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results and all(s == 409 for s in results), results
    _, lst = _call(handle, "GET", "/api/lifecycles", token)
    assert not [it for it in lst["items"] if it.get("bucket_code") == "BKT-E"]


def test_concurrent_saves_closed_single_main_row(env):
    """闭环对象并发抢存：零失败、策略主行只有一条（不双写）。"""
    handle, token = env
    _make_object(handle, token, "BKT-F", "待出站")  # 已闭环

    results = []

    def hit(i):
        results.append(_call(handle, "POST", "/api/lifecycles", token, {
            "policy_no": f"POL-F-{i}", "bucket_code": "BKT-F", "abort_days": 7, "expire_days": 30,
        })[0])

    threads = [threading.Thread(target=hit, args=(i,)) for i in range(16)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(results) == 16
    assert all(s == 200 for s in results), results  # 零失败
    _, lst = _call(handle, "GET", "/api/lifecycles", token)
    rows = [it for it in lst["items"] if it.get("bucket_code") == "BKT-F"]
    assert len(rows) == 1, f"策略主行应只有一条，实际 {len(rows)}"  # 无双写


def test_policy_save_zero_failure_under_load(env):
    """高并发吞吐压测：策略保存接口全程零失败（无 5xx、无错乱）。"""
    handle, token = env
    # 多个已闭环桶 + 一个未闭环桶混在一起压。
    for i in range(6):
        _make_object(handle, token, f"BKT-L{i}", "待出站")
    _make_object(handle, token, "BKT-LX", "待合并")

    outcomes = []

    def hit(i):
        bucket = f"BKT-L{i % 6}"
        outcomes.append(_call(handle, "POST", "/api/lifecycles", token, {
            "policy_no": f"POL-L{i}", "bucket_code": bucket, "abort_days": 5, "expire_days": 40,
        })[0])

    threads = [threading.Thread(target=hit, args=(i,)) for i in range(60)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(outcomes) == 60
    # 已闭环桶的保存必须全部成功，绝不允许 5xx。
    assert all(s == 200 for s in outcomes), outcomes
    # 每个闭环桶只有一条主行。
    _, lst = _call(handle, "GET", "/api/lifecycles", token)
    for i in range(6):
        rows = [it for it in lst["items"] if it.get("bucket_code") == f"BKT-L{i}"]
        assert len(rows) == 1
