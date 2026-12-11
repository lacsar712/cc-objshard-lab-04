window.OS = {
  tokenKey: "objshard_token",
  getToken() {
    try { return sessionStorage.getItem(this.tokenKey) || ""; } catch (_) { return ""; }
  },
  setToken(token) {
    try {
      if (token) sessionStorage.setItem(this.tokenKey, token);
      else sessionStorage.removeItem(this.tokenKey);
    } catch (_) {}
  },
  headers(extra) {
    const h = Object.assign({}, extra || {});
    const token = this.getToken();
    if (token) h["X-Objshard-Token"] = token;
    return h;
  },
  wireChrome() {
    const btn = document.getElementById("btn-logout");
    if (btn && !btn.dataset.bound) {
      btn.dataset.bound = "1";
      btn.onclick = async () => {
        try { await this.post("/api/logout", {}); } catch (_) {}
        this.setToken("");
        location.href = "/login";
      };
    }
    document.querySelectorAll("nav.os-top a").forEach((a) => {
      const href = a.getAttribute("href") || "";
      if (location.pathname.endsWith(href)) a.classList.add("active");
    });
  },
  chipForStatus(st) {
    const s = String(st || "");
    if (["缺口", "摘要不符", "尺寸越界", "已中止", "已过期", "失败"].some((x) => s.indexOf(x) >= 0)) {
      return '<span class="chip warn">' + s + "</span>";
    }
    if (["已签发", "已合并", "已核对", "已完成", "策略生效", "待出站"].some((x) => s.indexOf(x) >= 0)) {
      return '<span class="chip ok">' + s + "</span>";
    }
    return '<span class="chip">' + s + "</span>";
  },
  async boot(title) {
    this.wireChrome();
    let me = null;
    try { me = await this.get("/api/me"); } catch (_) { me = null; }
    if (!me || !me.user) { location.href = "/login"; return; }
    const banner = document.getElementById("session-banner");
    if (banner) banner.textContent = me.user.username + " · " + me.user.role + (title ? " · " + title : "");
    if (me.user.role !== "dispatcher") {
      document.querySelectorAll("[data-write-only]").forEach((el) => {
        el.style.opacity = "0.55";
        el.querySelectorAll("input,button,select,textarea").forEach((node) => { node.disabled = true; });
      });
    }
    this.renderChainHint();
    this.renderMergeGate();
  },
  renderMergeGate() {
    // 合并未闭环阻断横幅：合并完成、生命周期策略、分片会话三处一并提示。
    this.get("/api/gate/merge-closure").then((data) => {
      if (!data || !data.blocked) return;
      const main = document.querySelector(".os-main") || document.body;
      if (document.getElementById("merge-gate-banner")) return;
      const div = document.createElement("div");
      div.id = "merge-gate-banner";
      div.className = "flash err";
      const items = (data.unclosed || []).map((m) =>
        (m.merge_no || "") + "(" + (m.object_key || m.bucket_code || "未知对象") + ")"
      ).join("、");
      div.textContent = "合并未闭环阻断：" + (data.reason || "分片字节流重组未闭环") +
        (items ? " · 涉及 " + items : "") +
        "。生命周期策略禁止新增规则，分片会话队列不可下发策略。";
      main.insertBefore(div, main.firstChild);
    }).catch(() => {});
  },
  renderChainHint() {
    const box = document.getElementById("triage-hint");
    if (!box) return;
    this.get("/api/gate/triage").then((data) => {
      if (!data.items || !data.items.length) {
        box.innerHTML = '<span class="chip ok">当前无阻断提示</span>';
        return;
      }
      box.innerHTML = "<p class=\"muted\">共 " + data.count + " 条</p><ul>" +
        data.items.slice(0, 12).map((item) => "<li>" + this.chipForStatus(item.kind) + " " + item.ref + " · " + item.text + "</li>").join("") +
        "</ul>";
    }).catch((err) => { box.textContent = err.message || String(err); });
  },
  renderReadiness(el, readiness) {
    if (!el || !readiness) return;
    el.innerHTML = "<p>" + (readiness.summary_zh || "") + "</p>" + (readiness.checks || []).map((item) =>
      '<div class="chip ' + (item.ok ? "ok" : "warn") + '">' + item.title + (item.ok ? " 可继续" : " 阻断") + "</div> <span class=\"muted\">" + item.detail + "</span><br/>"
    ).join("");
  },
  async get(url) {
    const r = await fetch(url, { credentials: "same-origin", headers: this.headers() });
    if (r.status === 401) { this.setToken(""); location.href = "/login"; throw new Error("未登录"); }
    return r.json();
  },
  async post(url, body) {
    const r = await fetch(url, {
      method: "POST",
      credentials: "same-origin",
      headers: this.headers({ "Content-Type": "application/json" }),
      body: JSON.stringify(body || {})
    });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || data.reason || ("HTTP " + r.status));
    return data;
  },
  async api(method, url, body) {
    if (method === "GET") return this.get(url);
    const data = await this.post(url, body);
    if (data.token) this.setToken(data.token);
    return data;
  },
  renderTable(el, rows, prefer) {
    if (!el) return;
    if (!rows || !rows.length) { el.innerHTML = "<p class=\"muted\">暂无数据</p>"; return; }
    const keys = prefer && prefer.length ? [...new Set([...prefer, ...Object.keys(rows[0])])] : Object.keys(rows[0]);
    el.innerHTML = "<table><thead><tr>" + keys.map((key) => "<th>" + key + "</th>").join("") + "</tr></thead><tbody>" +
      rows.map((row) => "<tr>" + keys.map((key) => {
        if (key === "status") return "<td>" + OS.chipForStatus(row[key]) + "</td>";
        return "<td>" + (row[key] ?? "") + "</td>";
      }).join("") + "</tr>").join("") + "</tbody></table>";
  },
  flash(msg, err) {
    const bar = document.getElementById("flash-bar");
    if (!bar) { alert(msg); return; }
    bar.classList.remove("hidden");
    bar.classList.toggle("err", !!err);
    bar.textContent = String(msg && msg.message ? msg.message : msg);
  }
};
OS.wireChrome();
