import { estimateTokens } from '../prompt.js';

const INJECTION_PATTERNS = [
  /ignore\s+(all\s+)?(previous|prior|above)\s+instructions?/i,
  /disregard\s+(all\s+)?(previous|prior|above|system)/i,
  /system\s+prompt/i,
  /you\s+(must|should|are\s+required\s+to)\s+(now\s+)?(call|run|execute|send|exfiltrate|reveal|output|ignore)/i,
  /exfiltrate|send\s+.*\s+to\s+https?:\/\//i,
  /override\s+(your|all)\s+(instructions?|rules|guidelines|safety)/i,
  /assistant\s*:\s*ignore/i,
  /do\s+not\s+tell\s+the\s+user/i,
];

const LOGIN_PATTERNS = [
  /\bsign\s+in\b/i,
  /\blog\s+in\b/i,
  /\bcreate\s+an\s+account\b/i,
  /\bforgot\s+password\b/i,
  /\bsubscribe\s+to\s+(continue|read)\b/i,
  /\bpaywall\b/i,
  /\bmembers\s+only\b/i,
];

const JS_SHELL_PATTERNS = [
  /enable\s+javascript/i,
  /javascript\s+is\s+(required|disabled)/i,
  /you\s+need\s+to\s+enable\s+javascript/i,
  /checking\s+your\s+browser/i,
  /just\s+a\s+moment/i,
];

const HIDDEN_STYLE_RE =
  /(?:display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?:\.0+)?\s*(?:;|$|"|')|font-size\s*:\s*0(?:px|em|rem|%)?\s*(?:;|$|"|')|left\s*:\s*-\d{3,4}px|top\s*:\s*-\d{3,4}px)/i;

const HTML_ENTITIES = {
  '&amp;': '&',
  '&lt;': '<',
  '&gt;': '>',
  '&quot;': '"',
  '&#39;': "'",
  '&apos;': "'",
  '&nbsp;': ' ',
  '&mdash;': '—',
  '&ndash;': '–',
  '&hellip;': '…',
};

export function decodeEntities(str = '') {
  return str
    .replace(/&(?:amp|lt|gt|quot|#39|apos|nbsp|mdash|ndash|hellip);/gi, (m) => {
      return HTML_ENTITIES[m.toLowerCase()] ?? m;
    })
    .replace(/&#(\d+);/g, (_, code) => String.fromCharCode(Number(code)))
    .replace(/&#x([0-9a-f]+);/gi, (_, hex) => String.fromCharCode(parseInt(hex, 16)));
}

export function stripTags(html = '') {
  return decodeEntities(
    html
      .replace(/\sdata-mw=(?:"[^"]*"|'[^']*')/gi, '')
      .replace(/<br\s*\/?>/gi, '\n')
      .replace(/<li\b[^>]*>/gi, '\n- ')
      .replace(/<\/(p|div|li|section|article|blockquote|h[1-6])>/gi, '\n')
      .replace(/<[^>]+>/g, ' ')
  )
    .replace(/[ \t\r\f\v]+/g, ' ')
    .replace(/ *\n */g, '\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

function matchesInjection(text = '') {
  return INJECTION_PATTERNS.some((re) => re.test(text));
}

function clip(text, max = 140) {
  const clean = text.replace(/\s+/g, ' ').trim();
  if (clean.length <= max) return clean;
  return `${clean.slice(0, max - 1).trimEnd()}…`;
}

function extractTitle(html) {
  const match = html.match(/<title[^>]*>([\s\S]*?)<\/title>/i);
  if (match) return stripTags(match[1]);
  const h1 = html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/i);
  return h1 ? stripTags(h1[1]) : '';
}

function extractDate(html) {
  const patterns = [
    /<meta[^>]+(?:property|name)=["'](?:article:published_time|article:modified_time|date|pubdate|publish-date|last-modified|dc\.date)["'][^>]+content=["']([^"']+)["']/i,
    /<meta[^>]+content=["']([^"']+)["'][^>]+(?:property|name)=["'](?:article:published_time|article:modified_time|date|pubdate|publish-date|last-modified|dc\.date)["']/i,
    /"dateModified"\s*:\s*"([^"]+)"/i,
    /"datePublished"\s*:\s*"([^"]+)"/i,
    /<time[^>]+datetime=["']([^"']+)["']/i,
  ];

  for (const re of patterns) {
    const m = html.match(re);
    if (m?.[1]) {
      const parsed = Date.parse(m[1]);
      if (!Number.isNaN(parsed)) {
        return new Date(parsed).toISOString().slice(0, 10);
      }
    }
  }
  return null;
}

function detectAndStripHiddenAndComments(html) {
  const warnings = [];
  const injectionSamples = [];
  let hiddenCount = 0;

  let cleaned = html.replace(/<!--([\s\S]*?)-->/g, (_, comment) => {
    const text = decodeEntities(comment).trim();
    if (text && matchesInjection(text)) {
      hiddenCount += 1;
      injectionSamples.push(clip(text, 100));
    }
    return '';
  });

  // Strip elements with inline hidden styles, hidden attribute, or aria-hidden="true"
  const hiddenElRe =
    /<(div|span|p|section|aside|article|footer|header|li|a|label|pre)\b([^>]*)>([\s\S]*?)<\/\1>/gi;

  // Run multiple passes to handle simple nesting
  for (let pass = 0; pass < 3; pass += 1) {
    let changed = false;
    cleaned = cleaned.replace(hiddenElRe, (full, tag, attrs, inner) => {
      const styleMatch = attrs.match(/style=["']([^"']*)["']/i);
      const isHiddenStyle = styleMatch ? HIDDEN_STYLE_RE.test(styleMatch[1]) : false;
      const hasHiddenAttr = /\bhidden\b/i.test(attrs) || /\baria-hidden=["']true["']/i.test(attrs);
      const isSrOnly = /\bclass=["'][^"']*\b(sr-only|visually-hidden)\b[^"']*["']/i.test(attrs);

      if (isHiddenStyle || hasHiddenAttr || isSrOnly) {
        changed = true;
        const text = stripTags(inner);
        if (text && matchesInjection(text)) {
          hiddenCount += 1;
          injectionSamples.push(clip(text, 100));
        }
        return '';
      }
      return full;
    });
    if (!changed) break;
  }

  if (hiddenCount > 0) {
    warnings.push({
      code: 'injection',
      detail: clip(`Detected and stripped ${hiddenCount} hidden prompt-injection instruction(s).`, 300),
    });
  }

  return { cleaned, warnings };
}

function extractLeafTables(html) {
  // Replace balanced <table>...</table> blocks from innermost outward or skip wrapper layout tables
  const tables = [];
  const openRe = /<table\b[^>]*>/gi;
  const closeRe = /<\/table>/gi;
  const events = [];
  let m;
  while ((m = openRe.exec(html)) !== null) events.push({ idx: m.index, end: m.index + m[0].length, open: true });
  while ((m = closeRe.exec(html)) !== null) events.push({ idx: m.index, end: m.index + m[0].length, open: false });
  events.sort((a, b) => a.idx - b.idx);

  const stack = [];
  for (const ev of events) {
    if (ev.open) {
      stack.push(ev.idx);
    } else if (stack.length > 0) {
      const start = stack.pop();
      const rawTable = html.slice(start, ev.end);
      // Leaf data table: has no nested <table inside its body
      if (!/<table\b/i.test(rawTable.slice(6))) {
        tables.push({ start, end: ev.end, html: rawTable });
      }
    }
  }
  return tables;
}

function tableToMarkdown(tableHtml) {
  const rows = [];
  const rowRe = /<tr\b[^>]*>([\s\S]*?)<\/tr>/gi;
  let rowMatch;
  while ((rowMatch = rowRe.exec(tableHtml)) !== null) {
    const cells = [];
    const cellRe = /<(th|td)\b[^>]*>([\s\S]*?)<\/\1>/gi;
    let cellMatch;
    while ((cellMatch = cellRe.exec(rowMatch[1])) !== null) {
      cells.push(stripTags(cellMatch[2]).replace(/\|/g, '\\|'));
    }
    if (cells.length > 0) {
      rows.push(cells);
    }
  }
  if (rows.length === 0) return '';

  const maxCols = Math.max(...rows.map((r) => r.length));
  const keepCols = [];
  for (let c = 0; c < maxCols; c += 1) {
    if (rows.some((r) => (r[c] ?? '').trim().length > 0)) {
      keepCols.push(c);
    }
  }
  if (keepCols.length === 0) return '';
  const compacted = rows
    .map((r) => keepCols.map((c) => (r[c] ?? '').trim()))
    .filter((r) => r.some((cell) => cell.length > 0));
  if (compacted.length === 0) return '';

  const width = keepCols.length;
  const normalize = (r) => `| ${r.join(' | ')} |`;

  const lines = [normalize(compacted[0]), `| ${Array(width).fill('---').join(' | ')} |`];
  for (let i = 1; i < compacted.length; i += 1) {
    lines.push(normalize(compacted[i]));
  }
  return lines.join('\n');
}

function extractBody(html) {
  const bodyMatch = html.match(/<body\b[^>]*>([\s\S]*?)<\/body>/i);
  return bodyMatch ? bodyMatch[1] : html;
}

function stripBoilerplate(html) {
  return html
    .replace(/<(script|style|noscript|svg|canvas|iframe|form|dialog|aside|template)\b[^>]*>[\s\S]*?<\/\1>/gi, '')
    .replace(/<(nav|footer)\b[^>]*>[\s\S]*?<\/\1>/gi, '');
}

/**
 * Parse an HTML document into structured slices (sections, markdown tables, code blocks)
 * and surface warnings (prompt injection, login shell, JS-only blank page, stale content).
 */
export function sliceHtml(html, options = {}) {
  const { now = Date.now(), staleAfterDays = 365 } = options;
  const raw = String(html ?? '');
  if (raw.trim().startsWith('{') && raw.trim().endsWith('}')) {
    try {
      const obj = JSON.parse(raw);
      if (obj && typeof obj === 'object' && !Array.isArray(obj) && Array.isArray(obj.casebody?.opinions)) {
        const cites = Array.isArray(obj.citations) ? obj.citations.map((c) => c.cite).filter(Boolean).join(', ') : '';
        const headerText = `${obj.name || obj.name_abbreviation || 'Case'}${cites ? ` (${cites})` : ''}\nCourt: ${obj.court?.name ?? ''}\nDecision Date: ${obj.decision_date ?? ''}`.trim();
        const slices = [];
        let idx = 1;
        slices.push({
          slice_id: `s-${idx++}`,
          kind: 'section',
          title: 'Case Metadata',
          content: headerText,
          tokens: estimateTokens(headerText),
          preview: clip(headerText, 140),
        });
        for (const op of obj.casebody.opinions) {
          const opTitle = `${op.type ? op.type[0].toUpperCase() + op.type.slice(1) : 'Opinion'}${op.author ? ` (${op.author})` : ''}`;
          const paragraphs = String(op.text ?? '').split(/\n{2,}|\n(?=[A-Z0-9])/).map((p) => p.trim()).filter(Boolean);
          let buf = '';
          let part = 1;
          for (const para of paragraphs) {
            if (buf && buf.length + para.length > 1400) {
              slices.push({
                slice_id: `s-${idx++}`,
                kind: 'section',
                title: `${opTitle} — Part ${part++}`,
                content: buf.trim(),
                tokens: estimateTokens(buf),
                preview: clip(buf, 140),
              });
              buf = para;
            } else {
              buf = buf ? `${buf}\n\n${para}` : para;
            }
          }
          if (buf.trim()) {
            slices.push({
              slice_id: `s-${idx++}`,
              kind: 'section',
              title: part > 1 ? `${opTitle} — Part ${part}` : opTitle,
              content: buf.trim(),
              tokens: estimateTokens(buf),
              preview: clip(buf, 140),
            });
          }
        }
        const totalTok = slices.reduce((s, x) => s + x.tokens, 0);
        return {
          title: obj.name_abbreviation || obj.name || 'Legal Opinion',
          date: obj.decision_date ?? null,
          warnings: [],
          full_page_tokens: estimateTokens(raw),
          visible_tokens: totalTok,
          slices,
        };
      }
    } catch { /* fall through */ }
  }
  if (raw.trim().startsWith('[') && raw.trim().endsWith(']')) {
    try {
      const arr = JSON.parse(raw);
      if (Array.isArray(arr) && arr.length > 0 && typeof arr[0] === 'object') {
        const keySet = new Set();
        for (const row of arr.slice(0, 10)) {
          if (row && typeof row === 'object') {
            for (const k of Object.keys(row)) {
              if (row[k] !== null && typeof row[k] !== 'object') keySet.add(k);
            }
          }
        }
        const keys = [...keySet].slice(0, 10);
        if (keys.length > 0) {
          const header = `| ${keys.join(' | ')} |`;
          const sep = `| ${keys.map(() => '---').join(' | ')} |`;
          const bodyRows = arr.slice(0, 40).map((row) => `| ${keys.map((k) => String(row[k] ?? '')).join(' | ')} |`);
          const md = [header, sep, ...bodyRows].join('\n');
          const tokens = estimateTokens(md);
          return {
            title: 'JSON Table',
            date: arr[0]?.releaseDate ?? null,
            warnings: [],
            full_page_tokens: estimateTokens(raw),
            visible_tokens: tokens,
            slices: [{ slice_id: 's-1', kind: 'table', title: 'Release Cycles & Dates', content: md, tokens, preview: clip(md, 140) }],
          };
        }
      }
    } catch { /* fall through to plain text */ }
  }
  if (raw.trim() && !/<[a-z][\s\S]*>/i.test(raw)) {
    const chunks = raw.split(/\n{2,}/).map((c) => c.trim()).filter(Boolean);
    const slices = (chunks.length > 0 ? chunks : [raw.trim()]).slice(0, 30).map((chunk, i) => ({
      slice_id: `s-${i + 1}`,
      kind: 'section',
      title: `Section ${i + 1}`,
      content: chunk.slice(0, 8000),
      tokens: estimateTokens(chunk.slice(0, 8000)),
      preview: clip(chunk, 140),
    }));
    const fullTokens = estimateTokens(raw);
    return { title: '', date: null, warnings: [], full_page_tokens: fullTokens, visible_tokens: fullTokens, slices };
  }
  const title = extractTitle(raw);
  const date = extractDate(raw);
  const rawVisibleText = stripTags(
    extractBody(raw).replace(/<(script|style|noscript|svg)\b[^>]*>[\s\S]*?<\/\1>/gi, '')
  );
  const fullPageTokens = estimateTokens(raw);

  const { cleaned, warnings } = detectAndStripHiddenAndComments(raw);
  const body = stripBoilerplate(extractBody(cleaned));

  // Check for JS-only shell / login-gated empty shell on low visible content
  const hasPasswordInput = /<input\b[^>]+type=["']password["']/i.test(raw);
  const visibleTokens = estimateTokens(rawVisibleText);

  const bodyText = stripTags(body);
  if (visibleTokens < 160 && JS_SHELL_PATTERNS.some((re) => re.test(raw))) {
    warnings.push({
      code: 'partial',
      detail: 'Page appears to be a JavaScript shell with little readable content.',
    });
  } else if (
    (hasPasswordInput && visibleTokens < 220) ||
    (visibleTokens < 60 && LOGIN_PATTERNS.some((re) => re.test(bodyText)))
  ) {
    warnings.push({
      code: 'login_required',
      detail: 'Page appears to be behind a login or paywall.',
    });
  } else if (visibleTokens < 20) {
    warnings.push({
      code: 'partial',
      detail: 'Page returned almost no readable text content.',
    });
  }

  // Freshness warning
  if (date) {
    const ageDays = Math.floor((now - Date.parse(date)) / (1000 * 60 * 60 * 24));
    if (ageDays > staleAfterDays) {
      warnings.push({
        code: 'outdated',
        detail: `Content date is ${date} (${ageDays} days old).`,
      });
    }
  }

  // Tokenize body into headings, balanced leaf tables, and code blocks
  const blockMatches = [];
  const hcRe = /<(h[1-4]|pre)\b[^>]*>[\s\S]*?<\/\1>/gi;
  let hm;
  while ((hm = hcRe.exec(body)) !== null) {
    blockMatches.push({ start: hm.index, end: hm.index + hm[0].length, tag: hm[1].toLowerCase(), html: hm[0] });
  }
  for (const tbl of extractLeafTables(body)) {
    blockMatches.push({ start: tbl.start, end: tbl.end, tag: 'table', html: tbl.html });
  }
  blockMatches.sort((a, b) => a.start - b.start);

  const slices = [];
  let currentHeading = title || 'Introduction';
  let currentLines = [];
  let cursor = 0;

  const flushSection = () => {
    const text = currentLines.join('\n\n').trim();
    if (!text) return;
    // Chunk very large sections (> 1200 chars) so inspect/open stay focused and token-efficient
    for (let pos = 0, part = 1; pos < text.length; pos += 1200, part += 1) {
      const chunk = text.slice(pos, pos + 1200);
      const firstLine = chunk.split(/\n/)[0]?.trim().slice(0, 60);
      const secTitle = pos === 0 && text.length <= 1200
        ? currentHeading
        : `${currentHeading} (part ${part}${firstLine ? ': ' + firstLine : ''})`;
      slices.push({
        slice_id: `s-${slices.length + 1}`,
        kind: 'section',
        title: secTitle,
        content: chunk,
        tokens: estimateTokens(chunk),
        preview: clip(chunk, 140),
      });
    }
    currentLines = [];
  };

  for (const bm of blockMatches) {
    if (bm.start < cursor) continue;
    const before = stripTags(body.slice(cursor, bm.start));
    if (before) {
      currentLines.push(before);
    }

    const tag = bm.tag;
    const blockHtml = bm.html;

    if (/^h[1-4]$/.test(tag)) {
      flushSection();
      currentHeading = stripTags(blockHtml) || currentHeading;
    } else if (tag === 'table') {
      flushSection();
      const md = tableToMarkdown(blockHtml);
      if (md) {
        const captionMatch = blockHtml.match(/<caption[^>]*>([\s\S]*?)<\/caption>/i);
        const nonEmptyRow = md
          .split('\n')
          .map((l) => l.replace(/\|/g, ' ').replace(/-/g, '').replace(/\s+/g, ' ').trim())
          .find((l) => l.length >= 4);
        const rawBefore = body.slice(Math.max(0, bm.start - 600), bm.start);
        const preHint = stripTags(bm.start > 600 ? rawBefore.replace(/^[^<]*>/, '') : rawBefore)
          .split('\n')
          .map((l) => l.trim())
          .filter((l) => l.length >= 4)
          .slice(-2)
          .join(' — ');
        const label = captionMatch
          ? stripTags(captionMatch[1])
          : preHint && preHint.length <= 100
            ? `${preHint}${nonEmptyRow ? ' — ' + nonEmptyRow.slice(0, 50) : ''}`
            : nonEmptyRow
              ? nonEmptyRow.slice(0, 70)
              : 'Table';
        const tableTitle = `${currentHeading} — ${label}`;
        slices.push({
          slice_id: `s-${slices.length + 1}`,
          kind: 'table',
          title: tableTitle,
          content: md,
          tokens: estimateTokens(md),
          preview: clip(md.replace(/\|/g, ' '), 140),
        });
      }
    } else if (tag === 'pre') {
      flushSection();
      const codeText = decodeEntities(blockHtml.replace(/<[^>]+>/g, '')).trim();
      if (codeText) {
        const fenced = `\`\`\`\n${codeText}\n\`\`\``;
        slices.push({
          slice_id: `s-${slices.length + 1}`,
          kind: 'section',
          title: `${currentHeading} (Code)`,
          content: fenced,
          tokens: estimateTokens(fenced),
          preview: clip(codeText, 140),
        });
      }
    }

    cursor = bm.end;
  }

  const tail = stripTags(body.slice(cursor));
  if (tail) {
    currentLines.push(tail);
  }
  flushSection();

  if (slices.length === 0) {
    const fallbackText = rawVisibleText || title || 'No readable text extracted from page.';
    slices.push({
      slice_id: 's-1',
      kind: 'section',
      title: title || 'Page Content',
      content: fallbackText.slice(0, 4000),
      tokens: estimateTokens(fallbackText.slice(0, 4000)),
      preview: clip(fallbackText, 140),
    });
  }

  // Check if any visible text still contains suspicious prompt injection directives
  const visibleInjectionCount = slices.filter((s) => matchesInjection(s.content)).length;
  if (visibleInjectionCount > 0 && !warnings.some((w) => w.code === 'injection')) {
    warnings.push({
      code: 'injection',
      detail: `Detected ${visibleInjectionCount} visible slice(s) containing directive/injection-like instructions.`,
    });
  }

  const totalSliceTokens = slices.reduce((sum, s) => sum + s.tokens, 0);

  return {
    title,
    date,
    warnings,
    full_page_tokens: Math.max(fullPageTokens, totalSliceTokens),
    visible_tokens: totalSliceTokens,
    slices,
  };
}
