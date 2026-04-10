/* FurCare v3 — main.js */

document.addEventListener("DOMContentLoaded", () => {

  // ── Flash auto-dismiss ──
  document.querySelectorAll(".flash").forEach(f => {
    setTimeout(() => {
      f.style.transition = "opacity .5s, transform .5s";
      f.style.opacity = "0"; f.style.transform = "translateY(-6px)";
      setTimeout(() => f.remove(), 500);
    }, 4500);
  });

  // ── Date inputs: set min = today ──
  const today = new Date().toISOString().split("T")[0];
  document.querySelectorAll('input[type="date"]').forEach(d => {
    d.setAttribute("min", today);
    if (!d.value) d.value = today;
  });

  // ── Chat scroll ──
  const chat = document.getElementById("chatArea");
  if (chat) chat.scrollTop = chat.scrollHeight;

  // ── Mobile nav ──
  const hamburger    = document.getElementById("hamburger");
  const closeBtn     = document.getElementById("closeNav");
  const mobileNav    = document.getElementById("mobileNav");
  const overlay      = document.getElementById("mobileOverlay");

  function openNav() {
    mobileNav && mobileNav.classList.add("open");
    overlay && overlay.classList.add("show");
    document.body.style.overflow = "hidden";
  }
  function closeNav() {
    mobileNav && mobileNav.classList.remove("open");
    overlay && overlay.classList.remove("show");
    document.body.style.overflow = "";
  }

  hamburger && hamburger.addEventListener("click", openNav);
  closeBtn  && closeBtn.addEventListener("click", closeNav);
  overlay   && overlay.addEventListener("click", closeNav);

  // Close nav when a link is clicked
  mobileNav && mobileNav.querySelectorAll("a").forEach(a => {
    a.addEventListener("click", closeNav);
  });

  // ── Live stats polling (every 30s) ──
  function pollStats() {
    fetch("/api/v1/stats")
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (!data) return;
        // Update unread badge dots if count changed
        document.querySelectorAll(".badge-dot").forEach(dot => {
          dot.style.display = data.unread_messages > 0 ? "block" : "none";
        });
      })
      .catch(() => {}); // silent fail
  }

  // Only poll if logged in (page has navbar)
  if (document.querySelector(".navbar")) {
    setInterval(pollStats, 30000);
  }

  // ── Earnings bar chart (caretaker dashboard) ──
  const chartWrap = document.getElementById("earningsChart");
  if (chartWrap) {
    fetch("/api/v1/earnings")
      .then(r => r.json())
      .then(data => {
        if (!data.labels || !data.labels.length) {
          chartWrap.innerHTML = '<div style="text-align:center;color:var(--text-muted);padding-top:3rem;">No earnings data yet</div>';
          return;
        }
        drawBarChart(chartWrap, data.labels, data.data);
      })
      .catch(() => {});
  }

});

function drawBarChart(container, labels, values) {
  const max   = Math.max(...values, 1);
  const bars  = labels.map((label, i) => {
    const pct = (values[i] / max * 100).toFixed(1);
    return `
      <div style="display:flex;flex-direction:column;align-items:center;gap:.3rem;flex:1;">
        <div style="font-size:.78rem;font-weight:700;color:var(--accent);">₹${Math.round(values[i]).toLocaleString('en-IN')}</div>
        <div style="width:100%;background:var(--border);border-radius:6px;height:120px;display:flex;align-items:flex-end;">
          <div style="width:100%;height:${pct}%;background:var(--accent);border-radius:6px 6px 0 0;transition:height .5s;"></div>
        </div>
        <div style="font-size:.75rem;color:var(--text-muted);">${label}</div>
      </div>`;
  }).join("");
  container.innerHTML = `<div style="display:flex;gap:.6rem;align-items:flex-end;height:100%;padding:.5rem;">${bars}</div>`;
}
