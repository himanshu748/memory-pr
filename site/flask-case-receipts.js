const decisions = {
  direct: 'Read the target source',
  recall: 'Used the reviewed memory with an exact target citation',
  defer: 'Deferred: no exact target citation and direct reading unavailable',
};

export function groupReceipts(rows) {
  const cases = new Map();
  for (const {question, field, historical, target, direct_available, reviewed_update, arm, ...outcome} of rows) {
    const item = cases.get(question) ?? {question, field, historical, target, direct_available, reviewed_update, arms: {}};
    item.arms[arm] = outcome;
    cases.set(question, item);
  }
  return cases;
}

export function receiptOutcome({arms: {historical, reviewed}}) {
  if (!historical.exact_citation && reviewed.exact_citation) return 'recovered';
  if (historical.exact_citation && reviewed.exact_citation && reviewed.reads < historical.reads) return 'saved-read';
  if (historical.action === 'defer' && reviewed.action === 'defer') return 'both-defer';
  return 'other';
}

function node(tag, content, parent) {
  const element = document.createElement(tag);
  element.textContent = content;
  parent.append(element);
  return element;
}

function source(parent, url, label) {
  if (!/^https:\/\/github\.com\/pallets\/flask\/blob\/[a-f0-9]{40}\/pyproject\.toml$/.test(url)) return;
  const link = node('a', `${label} · ${url.split('/').at(-2).slice(0, 8)}`, parent);
  link.href = url;
}

export function replayCommand(question) {
  if (!/^[a-z0-9-]+$/.test(question)) throw Error('Invalid receipt ID');
  return `python demo/ab/held_out_repo_history.py --archive demo/ab/held-out-round-3-source-archive.json --case ${question} --output ${question}.json`;
}

function showCase(item, target) {
  target.replaceChildren();
  node('p', `Direct read ${item.direct_available ? 'available' : 'unavailable'}; target update ${item.reviewed_update ? 'seeded' : 'not seeded'}.`, target);
  const arms = node('div', '', target);
  arms.className = 'flask-case-arms';
  for (const [arm, title] of [['historical', 'Historical memory'], ['reviewed', 'Reviewed memory']]) {
    const outcome = item.arms[arm];
    const card = node('article', '', arms);
    card.className = 'flask-case-arm';
    node('h5', title, card);
    node('p', decisions[outcome.action], card);
    node('p', `${outcome.answer ?? 'No answer'} · ${outcome.exact_citation ? 'exact citation' : 'no exact citation'} · ${outcome.reads} direct reads`, card);
    if (outcome.citation) source(node('p', '', card), outcome.citation, 'Cited source');
    for (const url of outcome.recalledSources) source(node('p', '', card), url, 'Recalled source');
  }
  const reproducibility = node('details', '', target);
  node('summary', 'Reproduce this case offline', reproducibility);
  node('p', 'Run from an installed checkout of Memory PR. The result contains this case’s two replayed decisions, not a new agent run.', reproducibility);
  const command = node('pre', '', reproducibility);
  node('code', replayCommand(item.question), command);
}

async function mount() {
  const select = document.getElementById('flask-case');
  const filter = document.getElementById('flask-outcome');
  const target = document.getElementById('flask-case-result');
  try {
    const response = await fetch(new URL('./data/flask-case-receipts.json', import.meta.url));
    if (!response.ok) throw Error('Case file unavailable');
    const cases = groupReceipts(await response.json());
    const grouped = [...cases.values()];
    const outcomes = [
      ['all', 'All recorded cases'],
      ['recovered', 'Exact citation recovered'],
      ['saved-read', 'Exact citation, fewer reads'],
      ['both-defer', 'Both arms deferred'],
      ['other', 'Other outcomes'],
    ];
    for (const [value, label] of outcomes) {
      const count = value === 'all' ? grouped.length : grouped.filter(item => receiptOutcome(item) === value).length;
      if (count) node('option', `${label} (${count})`, filter).value = value;
    }
    function populate(preferred) {
      select.replaceChildren();
      for (const item of grouped) {
        if (filter.value !== 'all' && receiptOutcome(item) !== filter.value) continue;
        node('option', `${item.field} · ${item.historical} → ${item.target}`, select).value = item.question;
      }
      if ([...select.options].some(option => option.value === preferred)) select.value = preferred;
      showCase(cases.get(select.value), target);
    }
    filter.addEventListener('change', () => populate(select.value));
    select.addEventListener('change', () => showCase(cases.get(select.value), target));
    populate('click-3-0-0-3-1-0');
    filter.disabled = false;
    select.disabled = false;
  } catch {
    target.textContent = 'Case receipts are unavailable. Use the Round 3 raw cases link above.';
  }
}

if (typeof document !== 'undefined') void mount();
