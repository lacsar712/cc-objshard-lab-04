/* 分片完整性台 · 生命周期策略 */
(function () {
  const api = "/api/lifecycles";
  const title = "生命周期策略";
  async function refresh() {
    const rows = await OS.get(api);
    OS.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "status", "policy_no"]);
    const sum = await OS.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
    const chk = await OS.get(api + "/checks");
    document.getElementById("checks-box").textContent = "已跑 " + chk.checks + " 项核对\n" + (chk.sample || []).join("\n");
  }
  function bind() {
    OS.wireChrome();
    document.getElementById("btn-refresh").onclick = () => refresh().catch((err) => OS.flash(err, true));
    document.getElementById("action-form").onsubmit = async (ev) => {
      ev.preventDefault();
      try {
        const fd = new FormData(ev.target);
        const body = {};
        fd.forEach((value, key) => { body[key] = value; });
        await OS.post(api, body);
        OS.flash(title + "已写入", false);
        ev.target.reset();
        await refresh();
      } catch (ex) { OS.flash(ex, true); }
    };
    document.getElementById("btn-cross").onclick = async () => {
      try {
        const ref = document.getElementById("cross-ref").value.trim();
        const out = await OS.get("/api/gate/snapshot?ref=" + encodeURIComponent(ref));
        document.getElementById("cross-out").textContent = JSON.stringify(out, null, 2);
        OS.renderReadiness(document.getElementById("readiness-box"), out.readiness);
      } catch (ex) { OS.flash(ex, true); }
    };

    const bp = document.getElementById("btn-probe");
    if (bp) bp.onclick = async () => {
      try {
        const out = await OS.post("/api/shard/lifecycle", {
          abort_days: Number(document.getElementById("probe-abort").value || "0"),
          expire_days: Number(document.getElementById("probe-expire").value || "0"),
          age_days: Number(document.getElementById("probe-age").value || "0"),
          incomplete: document.getElementById("probe-open").value.trim() === "1",
          storage_class: "标准"
        });
        document.getElementById("probe-out").textContent = JSON.stringify(out, null, 2);
      } catch (ex) { OS.flash(ex, true); }
    };

  }
  function start() {
    bind();
    setTimeout(async () => {
      try { await OS.boot(title); await refresh(); }
      catch (err) { OS.flash(err, true); }
    }, 40);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
