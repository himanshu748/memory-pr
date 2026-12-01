import { witnessColumns } from './witness.js';

const $ = (id) => document.getElementById(`history-${id}`);
const rev = $('rev');
const fact = $('fact');

function text(tag, value) {
  const el = document.createElement(tag);
  el.textContent = value;
  return el;
}

async function init() {
  const response = await fetch('data/demo.json');
  if (!response.ok) throw Error('Demo data unavailable');
  const { history, pulls, challenge } = await response.json();
  const bySha = new Map(history.map(commit => [commit.sha, commit]));
  const edgeKey = (r) => JSON.stringify(r);
  let cy;
  let nodes;
  let edges;
  let entities;

  function title(node) {
    if (node?.label === 'Fact' && node.props.predicate) {
      return [entities.get(node.id), node.props.predicate, node.props.value].filter(Boolean).join(' · ');
    }
    return node?.props.uri ?? node?.props.name ?? node?.id;
  }

  function inspect() {
    const selected = nodes.get(fact.value);
    if (!selected) return;
    const detail = $('evidence');
    detail.replaceChildren(text('h3', title(selected)), text('p', selected.file ?? 'Referenced fact has no note.'));
    const list = text('ul', '');
    for (const r of edges) {
      if (r.source !== selected.id && r.target !== selected.id) continue;
      const outgoing = r.source === selected.id;
      list.append(text('li', `${outgoing ? '→' : '←'} ${r.type} · ${title(nodes.get(outgoing ? r.target : r.source))}`));
    }
    detail.append(list);
    cy?.nodes().toggleClass('picked', false);
    cy?.getElementById(selected.id).addClass('picked');
  }

  function render() {
    const index = rev.selectedIndex;
    const commit = history[index];
    const parent = bySha.get(commit.parent);
    const before = new Map(parent?.graph.nodes.map(n => [n.id, n]));
    const priorEdges = new Set(parent?.graph.rels.map(edgeKey));
    nodes = new Map(commit.graph.nodes.map(n => [n.id, n]));
    edges = commit.graph.rels;
    entities = new Map(edges.filter(r => r.type === 'ABOUT').map(r => [r.source, nodes.get(r.target)?.props.name]));
    const changed = new Set([...nodes.values()].filter(n => n.label === 'Fact' && JSON.stringify(before.get(n.id)) !== JSON.stringify(n)).map(n => n.id));
    const review = pulls.find(pull => pull.review.head === commit.sha);
    const hits = new Set(review?.problems.flatMap(problem => problem.nodes).filter(id => nodes.get(id)?.label === 'Fact'));
    const effects = [];
    for (const r of edges) {
      if (priorEdges.has(edgeKey(r)) || !['DERIVED_FROM', 'SUPERSEDES'].includes(r.type)) continue;
      if (!parent) continue;
      const verb = r.type === 'SUPERSEDES' ? 'replaces' : 'depends on';
      effects.push(`${title(nodes.get(r.source))} ${verb} ${title(nodes.get(r.target))}`);
      for (const id of [r.source, r.target]) if (nodes.get(id)?.label === 'Fact') changed.add(id);
    }
    for (const problem of review?.problems ?? []) effects.push(`Proposed merge review: ${problem.title} — ${problem.text}`);
    $('impact').replaceChildren(text('h3', 'What changed'));
    if (effects.length) {
      const list = text('ul', '');
      list.append(...effects.map(effect => text('li', effect)));
      $('impact').append(list);
    } else {
      $('impact').append(text('p', parent ? 'No new replacement or dependency edges, and no blocked findings in the demo review.' : 'Starting snapshot. No parent to compare.'));
    }
    $('status').textContent = `${commit.sha.slice(0, 10)} · ${commit.ref}${parent ? ` · parent ${parent.sha.slice(0, 10)}` : ' · root'} · ${nodes.size} nodes, ${edges.length} edges`;
    $('prev').disabled = index === 0;
    $('next').disabled = index === history.length - 1;
    const priorFact = fact.value;
    const facts = [...nodes.values()].filter(n => n.label === 'Fact');
    fact.replaceChildren(...facts.map(n => new Option(title(n), n.id)));
    fact.value = (facts.find(n => hits.has(n.id)) ?? facts.find(n => changed.has(n.id)) ?? nodes.get(priorFact) ?? facts[0]).id;
    fact.disabled = false;
    cy?.destroy();
    if (typeof cytoscape === 'function') {
      cy = cytoscape({
        container: $('map'), userPanningEnabled: false, userZoomingEnabled: false,
        elements: [
          ...[...nodes.values()].map(n => ({
            data: { id: n.id, label: n.label === 'Fact' ? n.props.value ?? n.props.name : n.props.name },
            classes: hits.has(n.id) ? 'impact' : changed.has(n.id) ? 'changed' : n.label.toLowerCase(),
          })),
          ...edges.map((r, i) => ({ data: { id: `edge-${i}`, source: r.source, target: r.target }, classes: r.type === 'SUPERSEDES' || r.type === 'DERIVED_FROM' ? 'lineage' : '' })),
        ],
        layout: { name: 'circle', padding: 35 },
        style: [
          { selector: 'node', style: { 'font-size': 10, 'background-color': '#8a8983', width: 14, height: 14, 'text-valign': 'bottom', 'text-margin-y': 4 } },
          { selector: '.fact, .changed, .impact, .picked', style: { label: 'data(label)', 'text-outline-width': 2, 'text-outline-color': '#faf9f5' } },
          { selector: '.fact', style: { 'background-color': '#1f3fff' } },
          { selector: '.changed', style: { 'background-color': '#0b6e45', width: 23, height: 23 } },
          { selector: '.impact', style: { 'background-color': '#c8321e', width: 23, height: 23 } },
          { selector: '.picked', style: { 'border-color': '#141412', 'border-width': 3 } },
          { selector: 'edge', style: { width: 1, 'line-color': '#c8c4ba', 'curve-style': 'bezier' } },
          { selector: '.lineage', style: { width: 2, 'line-color': '#5c5a54', 'target-arrow-shape': 'triangle', 'target-arrow-color': '#5c5a54' } },
        ],
      });
      cy.on('tap', 'node', (event) => {
        if (nodes.get(event.target.id())?.label !== 'Fact') return;
        fact.value = event.target.id();
        inspect();
      });
    }
    inspect();
  }

  rev.replaceChildren(...history.map(c => new Option(c.subject, c.sha)));
  rev.disabled = false;
  rev.selectedIndex = 1;
  rev.addEventListener('change', render);
  fact.addEventListener('change', inspect);
  $('prev').addEventListener('click', () => { rev.selectedIndex--; render(); });
  $('next').addEventListener('click', () => { rev.selectedIndex++; render(); });
  render();
  if (challenge) {
    const proposal = pulls.find(pull => pull.id === challenge.proposal);
    if (proposal) installChallenge(challenge, proposal, (head) => {
      rev.value = head;
      render();
    });
  }
}

function installChallenge(challenge, proposal, showCommit) {
  const result = $('challenge-result');
  const actions = $('challenge-actions');
  const steps = [
    ['Check Git merge', () => {
      const clean = challenge.proposal_merge_tree;
      showCommit(proposal.review.head);
      result.append(text('h4', clean ? 'Git-clean' : 'Git conflict'));
      if (clean) result.append(text('p', `git merge-tree produced ${clean}. No text conflict.`));
    }],
    ['Check the graph', () => showReview(proposal, challenge.proposal_merge_tree)],
    ['Replay the repair', () => showReview(challenge.repair, challenge.repair_merge_tree, true)],
  ];
  function showReview(pull, tree, repaired = false) {
    showCommit(pull.review.head);
    result.append(text('h4', pull.blocked ? 'Graph-blocked' : repaired ? 'Repaired · graph passes' : 'Graph passes'));
    result.append(text('p', `Commit ${pull.review.head.slice(0, 10)} · Git ${tree ? 'clean' : 'conflict'} · ${pull.review.problems} blocking findings or merge problems`));
    if (repaired) {
      result.append(text('p', 'The repair retires the old Postgres procedures without inventing replacements. Their historical DERIVED_FROM links remain.'));
      const facts = text('ul', '');
      facts.append(...challenge.retired.map(name => {
        const node = pull.after.nodes.find(entry => entry.label === 'Fact' && entry.props.name === name);
        return text('li', `${name}: ${node?.props.status ?? 'not present'}`);
      }));
      result.append(facts);
    }
    const findings = pull.review.findings.filter(finding => finding.severity === 'block');
    if (!findings.length) return;
    const query = text('details', '');
    query.open = true;
    query.append(text('summary', `Exact Cypher witness · ${findings[0].rule}`), text('pre', findings[0].cypher));
    const rows = text('ol', '');
    rows.append(...findings.map(({ row }) => {
      const item = text('li', '');
      const columns = text('dl', '');
      for (const [name, value] of witnessColumns(row)) {
        columns.append(text('dt', name), text('dd', value));
      }
      item.append(columns);
      return item;
    }));
    query.append(text('h5', 'Rows returned by Relate'), rows);
    result.append(query);
  }
  let completed = -1;
  for (const [index, [label, step]] of steps.entries()) {
    const button = text('button', label);
    button.type = 'button';
    button.disabled = index > 0;
    button.addEventListener('click', () => {
      result.replaceChildren();
      step();
      completed = Math.max(index, completed);
      if (actions.children[completed + 1]) actions.children[completed + 1].disabled = false;
      for (const action of actions.children) action.setAttribute('aria-pressed', String(action === button));
    });
    button.setAttribute('aria-pressed', 'false');
    actions.append(button);
  }
  $('challenge').hidden = false;
}

init().catch(() => { $('status').textContent = 'Could not load the bundled commit graph.'; });
