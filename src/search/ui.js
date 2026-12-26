/**
 * Produck-styled dashboard HTML served at GET / on the Agent Search Engine.
 * Zero external dependencies; talks directly to /find, /inspect, /open, /diagnose, and /stats.
 */
export const DASHBOARD_HTML = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ShipGuard × Produck · Agent Search & Safety Console</title>
  <style>
    :root {
      --bg: #0a0a0c;
      --panel: #121216;
      --border: #24242c;
      --text: #f4f4f5;
      --muted: #a1a1aa;
      --accent: #ff7a1a;
      --accent-dim: rgba(255, 122, 26, 0.14);
      --green: #22c55e;
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      --sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    }
    * { box-sizing: border-box; }
    body { margin: 0; background: var(--bg); color: var(--text); font-family: var(--sans); line-height: 1.5; }
    header { border-bottom: 1px solid var(--border); padding: 18px 24px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
    .brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 18px; }
    .dot { width: 10px; height: 10px; border-radius: 99px; background: var(--accent); box-shadow: 0 0 12px var(--accent); }
    .badge { font-family: var(--mono); font-size: 12px; padding: 3px 8px; border-radius: 6px; background: var(--accent-dim); color: var(--accent); border: 1px solid rgba(255,122,26,.35); }
    main { max-width: 1120px; margin: 0 auto; padding: 24px; display: grid; gap: 20px; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }
    .card { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 16px; }
    .stat-label { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
    .stat-val { font-family: var(--mono); font-size: 22px; font-weight: 700; margin-top: 4px; color: var(--text); }
    .row { display: flex; gap: 10px; flex-wrap: wrap; }
    input, select { flex: 1; min-width: 200px; background: #09090b; border: 1px solid var(--border); color: var(--text); padding: 10px 12px; border-radius: 8px; font-family: var(--sans); font-size: 14px; }
    button { background: var(--accent); color: #09090b; border: 0; padding: 10px 16px; border-radius: 8px; font-weight: 600; cursor: pointer; font-size: 14px; }
    button.secondary { background: transparent; color: var(--text); border: 1px solid var(--border); }
    table { width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 13px; }
    th, td { text-align: left; padding: 10px 8px; border-bottom: 1px solid var(--border); vertical-align: top; }
    th { color: var(--muted); font-weight: 600; font-size: 12px; text-transform: uppercase; }
    .bar { display: inline-block; width: 64px; height: 6px; background: #1f1f27; border-radius: 99px; overflow: hidden; vertical-align: middle; margin-left: 6px; }
    .fill { display: block; height: 100%; background: var(--accent); }
    pre { background: #09090b; border: 1px solid var(--border); padding: 12px; border-radius: 8px; overflow-x: auto; font-family: var(--mono); font-size: 12px; white-space: pre-wrap; max-height: 320px; }
    .ok { color: var(--green); font-family: var(--mono); font-size: 12px; }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <header>
    <div class="brand"><span class="dot"></span> ShipGuard × Produck <span class="badge">agent-search/1</span></div>
    <div class="ok" id="health">● checking…</div>
  </header>
  <main>
    <section class="stats" id="stats"></section>

    <section class="card">
      <h2 style="margin:0 0 10px;font-size:16px">Search &amp; Slice (/find → /inspect → /open)</h2>
      <div class="row">
        <input id="q" placeholder="Ask a technical, 10-K, RFC, PEP, or developer question…" value="agent search pricing">
        <select id="role" style="flex:0 0 150px">
          <option value="engineering">engineering</option>
          <option value="security">security</option>
          <option value="sales">sales</option>
          <option value="general">general</option>
        </select>
        <button onclick="runFind()">Run /find</button>
        <button class="secondary" onclick="runDiagnose()">Diagnose Problem</button>
      </div>
      <div id="results"></div>
    </section>

    <section class="card" id="inspector" hidden>
      <h2 style="margin:0 0 8px;font-size:16px">Page Outline (/inspect) &amp; Slice (/open)</h2>
      <div id="outline"></div>
      <pre id="sliceContent" hidden></pre>
    </section>
  </main>
  <script>
    async function refreshStats() {
      const [h, s] = await Promise.all([fetch('/health').then(r=>r.json()), fetch('/stats').then(r=>r.json())]);
      document.getElementById('health').textContent = h.ok ? '● engine ready' : '● offline';
      const items = [
        ['Finds', s.finds], ['Inspects', s.inspects], ['Opens', s.opens],
        ['Tokens Saved', s.tokensSaved], ['Avg Latency', s.avgLatencyMs + ' ms'],
        ['Gemini API', s.geminiConfigured ? 'Connected (' + s.geminiCalls + ')' : 'Offline Ready']
      ];
      document.getElementById('stats').innerHTML = items.map(([k, v]) =>
        '<div class="card"><div class="stat-label">' + k + '</div><div class="stat-val">' + v + '</div></div>'
      ).join('');
    }
    async function runFind() {
      const query = document.getElementById('q').value;
      const role = document.getElementById('role').value;
      const data = await fetch('/find', { method: 'POST', headers: {'content-type':'application/json'}, body: JSON.stringify({ contract: 'agent-search/1', query, role, freshness: null }) }).then(r=>r.json());
      const rows = (data.results || []).map((r, i) =>
        '<tr><td>' + (i+1) + '</td><td><a href="' + r.url + '" target="_blank">' + r.title + '</a><div style="color:var(--muted);font-size:12px">' + r.why + '</div></td>' +
        '<td>' + Math.round((r.trust||0)*100) + '%<span class="bar"><span class="fill" style="width:' + Math.round((r.trust||0)*100) + '%"></span></span></td>' +
        '<td><button class="secondary" onclick="runInspect(' + JSON.stringify(r.url) + ')">Inspect</button></td></tr>'
      ).join('');
      document.getElementById('results').innerHTML = '<table><thead><tr><th>#</th><th>Source</th><th>Trust</th><th>Action</th></tr></thead><tbody>' + rows + '</tbody></table>';
      refreshStats();
    }
    async function runInspect(url) {
      const query = document.getElementById('q').value;
      const data = await fetch('/inspect', { method: 'POST', headers: {'content-type':'application/json'}, body: JSON.stringify({ contract: 'agent-search/1', url, query }) }).then(r=>r.json());
      document.getElementById('inspector').hidden = false;
      document.getElementById('sliceContent').hidden = true;
      const rows = (data.outline || []).slice(0, 12).map(s =>
        '<tr><td><code>' + s.slice_id + '</code></td><td>' + s.kind + '</td><td>' + s.title + '</td><td>' + s.tokens + '</td>' +
        '<td><button class="secondary" onclick="runOpen(' + JSON.stringify(url) + ',' + JSON.stringify(s.slice_id) + ')">Open</button></td></tr>'
      ).join('');
      document.getElementById('outline').innerHTML = '<table><thead><tr><th>ID</th><th>Kind</th><th>Title</th><th>Tokens</th><th>Action</th></tr></thead><tbody>' + rows + '</tbody></table>';
      refreshStats();
    }
    async function runOpen(url, slice_id) {
      const data = await fetch('/open', { method: 'POST', headers: {'content-type':'application/json'}, body: JSON.stringify({ contract: 'agent-search/1', url, slice_id }) }).then(r=>r.json());
      const pre = document.getElementById('sliceContent');
      pre.hidden = false;
      pre.textContent = data.content || JSON.stringify(data, null, 2);
      refreshStats();
    }
    async function runDiagnose() {
      const problem = document.getElementById('q').value;
      const data = await fetch('/diagnose', { method: 'POST', headers: {'content-type':'application/json'}, body: JSON.stringify({ problem }) }).then(r=>r.json());
      document.getElementById('results').innerHTML = '<pre>' + JSON.stringify(data, null, 2) + '</pre>';
      refreshStats();
    }
    refreshStats();
  </script>
</body>
</html>`;
