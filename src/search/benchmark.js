#!/usr/bin/env node
import { AgentSearchEngine } from './engine.js';

async function runBenchmark() {
  const engine = new AgentSearchEngine();
  const started = performance.now();

  console.log('=== Hack the Flame 2.0: Agent Search Engine Benchmark ===\n');

  // 1. Role & freshness ranking
  const foundSales = await engine.find('agent search pricing', 'sales', 'month');
  const topSales = foundSales.results[0];
  console.log(`[find] sales/month -> #1: ${topSales.title}`);
  console.log(`       trust=${topSales.trust_score}, date=${topSales.date}, why="${topSales.why_it_fits}"`);

  const foundSec = await engine.find('prompt injection web search', 'security', 'month');
  const topSec = foundSec.results[0];
  console.log(`[find] security/month -> #1: ${topSec.title}`);
  console.log(`       trust=${topSec.trust_score}, date=${topSec.date}\n`);

  // 2. Token reduction + table preservation
  const inspected = await engine.inspect(topSales.url, 'pricing table');
  const topSlice = inspected.outline[0];
  const opened = await engine.open(topSales.url, topSlice.slice_id);
  console.log(`[inspect] ${topSales.url}`);
  console.log(`          full=${inspected.full_page_tokens} tok, outline=${inspected.outline_tokens} tok, top=${topSlice.slice_id} (${topSlice.type})`);
  console.log(`[open]    ${opened.slice_id}: ${opened.tokens} tok (saved ${opened.tokens_saved} tok / ${opened.savings_pct}%)\n`);

  // 3. Prompt injection stripping
  const secInspect = await engine.inspect(topSec.url, 'mitigations');
  const injWarning = secInspect.warnings.find((w) => w.code === 'prompt_injection_detected');
  console.log(`[safety]  prompt_injection_detected: ${injWarning ? `PASS (stripped ${injWarning.count})` : 'FAIL'}`);

  // 4. Login shell warning
  const loginInspect = await engine.inspect('https://benchmark.local/portal/private-dashboard', 'metrics');
  const loginWarning = loginInspect.warnings.find((w) => w.code === 'login_required');
  console.log(`[safety]  login_required: ${loginWarning ? 'PASS' : 'FAIL'}`);

  // 5. Stale content warning
  const staleInspect = await engine.inspect('https://benchmark.local/blog/search-api-pricing-2022', 'pricing');
  const staleWarning = staleInspect.warnings.find((w) => w.code === 'stale_content');
  console.log(`[fresh]   stale_content: ${staleWarning ? `PASS (${staleWarning.age_days}d old)` : 'FAIL'}`);

  const elapsedMs = (performance.now() - started).toFixed(1);
  console.log(`\nCompleted in ${elapsedMs}ms`);
}

runBenchmark().catch((err) => {
  console.error(err);
  process.exit(1);
});
