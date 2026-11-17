(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  let selected = null, busy = false, activeRun = false, timer = null, viewMode = 'setup', lastRun = null, datasets = [];
  let loadingRun = null, deleteTarget = null, deleteBusy = false, refreshVersion = 0;
  const finished = new Set(['answered', 'judged', 'judge_failed', 'answer_failed', 'ingestion_failed', 'context_limit_exceeded']);
  const names = {compaction:'Compaction', sliding_window:'Sliding Window', full_context:'Full Context', question_only:'Question Only'};
  const node = (tag, text, className) => { const n = document.createElement(tag); n.textContent = text; if (className) n.className = className; return n; };
  const percent = n => typeof n === 'number' ? `${(100 * n).toFixed(1)}%` : '—';
  function conditionName(run) {
    const condition = run.config?.condition || {};
    return condition.module === 'compaction' ? `Compaction | ${condition.retain_percent ?? '—'}% | ${condition.compaction_mode || 'Unknown mode'}` : names[condition.module] || condition.module || 'Memory';
  }
  function configuration(run) {
    const config = run.config || {};
    return {...(config.condition || {}), variant:config.variant, dataset_revision:config.dataset_revision,
      question_selection:config.scope, question_ids:run.selected_question_ids || config.question_ids,
      repeat:config.repeat, scoring:config.evaluate ? 'Adapted DeepSeek judge' : 'Answers only', background:true};
  }
  function setting(value) {
    return value == null ? 'Not specified' : typeof value === 'object' ? JSON.stringify(value) : String(value);
  }
  function configSummary(run) {
    const config = run.config?.condition || {};
    return [['memory_context_tokens','Context'],['max_stored_entries','Capacity'],['retain_percent','Retain'],['compaction_mode','Mode'],['compaction_trigger_tokens','Trigger']]
      .filter(([key]) => Object.hasOwn(config, key))
      .map(([key,label]) => `${label}: ${setting(config[key])}${key === 'retain_percent' ? '%' : ''}`).join(' · ');
  }
  function updateSelection() {
    for (const row of $('runs').children) {
      const id = row.dataset.runId, button = row.children[0];
      row.className = `saved-run${id === selected ? ' selected' : ''}`;
      button.setAttribute('aria-pressed', String(id === selected));
      button.setAttribute('aria-busy', String(id === loadingRun));
      const status = button.children[3];
      status.hidden = id !== loadingRun; status.textContent = id === loadingRun ? 'Loading…' : '';
    }
  }
  async function download(id, button) {
    button.disabled = true; button.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch(`/api/longmemeval/runs/${encodeURIComponent(id)}/export`);
      if (!response.ok) { const error = await response.json(); throw new Error(error.error || 'Could not export this run.'); }
      const blob = await response.blob(), url = URL.createObjectURL(blob), link = node('a', '');
      link.href = url; link.download = `${id}.json`; link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) { notice(error.message, true); }
    finally { button.disabled = false; button.setAttribute('aria-busy', 'false'); }
  }
  function remember(id) { try { localStorage.setItem('kai3-longmemeval-run', id || ''); } catch {} }
  function notice(text, error = false) { $('notice').textContent = text; $('notice').dataset.error = error; }
  function display(view, focus = false) {
    for (const id of ['setup', 'running', 'runDetail']) $(id).hidden = id !== view;
    if (focus) {
      $('benchmarkScroll').scrollTop = 0;
      $({setup:'setupTitle', running:'progressTitle', runDetail:'detailTitle'}[view]).focus({preventScroll:true});
    }
  }
  function newRun() {
    $('sidebarBackdrop').click();
    selected = null; lastRun = null; viewMode = 'setup'; remember(null);
    display('setup', true); controls();
    notice(activeRun ? 'A run is active. You can configure the next run while it finishes.' : 'Choose settings, then Run benchmark.');
    refresh().catch(e => notice(e.message, true));
  }
  async function api(path, options) {
    const response = await fetch(`/api/longmemeval/${path}`, options);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
    return data;
  }
  function controls() {
    const module = $('module').value, compaction = module === 'compaction';
    const baseline = ['full_context', 'question_only'].includes(module);
    $('memorySettings').hidden = baseline; $('budget').disabled = baseline;
    $('compactionFields').hidden = !compaction; $('compactionFields').disabled = !compaction;
    $('triggerField').hidden = $('mode').value !== 'repeated';
    $('trigger').disabled = !compaction || $('mode').value !== 'repeated';
    $('windowField').hidden = module !== 'sliding_window'; $('window').disabled = module !== 'sliding_window';
    $('customField').hidden = $('scope').value !== 'custom';
    $('start').disabled = busy || activeRun || !$('dataset').value;
    const dataset = datasets.find(d => d.variant === $('dataset').value);
    $('datasetFileName').textContent = dataset?.filename || 'No dataset selected';
    $('datasetHint').textContent = dataset?.available ? `${(dataset.bytes / 1e6).toFixed(1)} MB · Ready on this computer` : 'Place a dataset in data/longmemeval, then reload this page.';
    const scope = $('scope').value === 'baseline50' ? 'Fixed baseline - 50 varied questions' : $('scope').value === 'pilot5' ? 'Diagnostic pilot - same first 5 questions' : $('scope').value === 'baseline100' ? 'Fixed baseline - 100 varied questions' : $('scope').value === 'smoke' ? 'One question per task type' : $('scope').value === 'all' ? 'All questions in the dataset' : `${$('questionIds').value.split(/[,\n]+/).map(s => s.trim()).filter(Boolean).length} selected question IDs`;
    const memory = compaction ? `${$('retain').value}% retained · ${$('mode').value === 'repeated' ? `Repeated at ${$('trigger').value} tokens` : 'One time before QA'}` : baseline ? 'No persistent memory' : `${$('window').value} recent messages`;
    $('runSummary').replaceChildren(node('strong', `${names[module]} · ${scope}`), node('p', memory), node('small', activeRun ? 'Another run is active. Open it from Saved runs or wait for completion.' : `${$('evaluate').value === 'yes' ? 'DeepSeek answers and adapted judging' : 'Answers only; export for official scoring'} · Runs in background`));
  }
  function renderRun(value, focus = false) {
    lastRun = value;
    if (viewMode === 'setup') return;
    display(value.active && viewMode !== 'report' ? 'running' : 'runDetail', focus);
    $('runState').textContent = `RUN REPORT · ${value.status.replaceAll('_', ' ').toUpperCase()}`;
    const config = value.config || {}, condition = config.condition || {};
    $('runDescription').textContent = `${conditionName(value)} · ${config.variant || ''} · Repeat ${config.repeat || 1} · ${value.id}`;
    $('runError').textContent = value.error || ''; $('runError').hidden = !value.error;
    $('stop').hidden = !value.active; $('stopReport').hidden = !value.active;
    $('resume').hidden = !value.resumable;
    $('exportReport').disabled = !value.exportable;
    const cases = value.cases || [];
    const done = cases.filter(c => finished.has(c.status) && !(config.evaluate && c.status === 'answered')).length;
    const overall = value.summary?.overall || {};
    $('progress').setAttribute('aria-valuemax', String(cases.length || 1));
    $('progress').setAttribute('aria-valuenow', String(done));
    $('progressBar').style.width = `${cases.length ? 100 * done / cases.length : 0}%`;
    $('progressText').textContent = `${done} / ${cases.length} questions`;
    const current = cases.find(c => ['ingesting','answering','judging'].includes(c.status));
    const titles = {ingesting:'Building conversation memory', answering:'Answering questions', judging:'Evaluating answers'};
    $('progressTitle').textContent = current ? titles[current.status] : cases.length ? 'Running your benchmark' : 'Preparing your run';
    $('progressDetail').textContent = `${names[condition.module] || 'Memory'} · ${config.variant || 'LongMemEval'} · ${config.evaluate ? 'Answers and adapted judging' : 'Answers only'}`;
    $('progressActivity').textContent = current ? `${current.question_id} · ${current.status === 'ingesting' ? `${current.ingested_messages} messages ingested` : current.status}` : cases.length ? 'Loading models or preparing the next question…' : 'Validating the dataset and saving the run configuration…';
    $('metrics').replaceChildren();
    for (const [label, amount, hint] of [
      ['Judged accuracy', percent(overall.judged_accuracy), 'Correct / valid judgments'],
      ['Evaluation coverage', percent(overall.evaluation_coverage), 'Judged / selected questions'],
      ['Confirmed success', percent(overall.confirmed_success), 'Correct / selected questions'],
      ['Saved answers', cases.filter(c => c.prediction != null).length, `${cases.length} selected questions`]
    ]) {
      const cell = node('div', '', 'metric-card'); cell.append(node('span', label), node('strong', String(amount)), node('small', hint)); $('metrics').append(cell);
    }
    $('runConfig').replaceChildren();
    for (const [label, text] of Object.entries(configuration(value))) {
      const field = node('div', '', 'detail-field'); field.append(node('span', label.replaceAll('_', ' ')), node('div', setting(text))); $('runConfig').append(field);
    }
    const body = document.createDocumentFragment();
    for (const c of cases) {
      const row = node('tr', '');
      for (const text of [c.question_id, c.question_type, c.status.replaceAll('_', ' '), c.ingested_messages, c.judgment ? (c.judgment.correct ? 'Correct' : 'Incorrect') : '—']) row.append(node('td', String(text)));
      body.append(row);
    }
    $('cases').replaceChildren(body);
    const expanded = new Set([...$('answers').querySelectorAll('details[open]')].map(n => n.dataset.id));
    $('answers').replaceChildren();
    const answers = cases.filter(c => c.prediction != null || c.error);
    $('answersEmpty').hidden = answers.length > 0;
    for (const c of answers) {
      const detail = node('details', '', 'question-item'); detail.dataset.id = c.question_id; detail.open = expanded.has(c.question_id);
      const summary = node('summary', '');
      summary.append(node('small', c.question_type), node('span', c.question_id), node('b', c.judgment ? (c.judgment.correct ? 'Correct' : 'Incorrect') : c.status.replaceAll('_', ' ')));
      const content = node('div', '', 'question-detail');
      if (c.prediction != null) {
        const answer = node('div', '', 'case-detail-row'); answer.append(node('strong', 'Answer'), node('div', c.prediction)); content.append(answer);
      }
      if (c.error) content.append(node('p', c.error, 'case-error'));
      detail.append(summary, content); $('answers').append(detail);
    }
    $('predictions').hidden = !cases.some(c => c.prediction != null);
    $('predictions').href = `/api/longmemeval/runs/${encodeURIComponent(value.id)}/predictions`;
  }
  async function select(id, open = false) {
    selected = id; remember(id);
    if (open) { viewMode = 'auto'; $('sidebarBackdrop').click(); }
    loadingRun = id; updateSelection();
    try {
      const value = await api(`runs/${encodeURIComponent(id)}`);
      if (selected === id) renderRun(value, open);
    } finally { if (loadingRun === id) loadingRun = null; updateSelection(); }
  }
  async function refresh() {
    const version = ++refreshVersion;
    const {runs} = await api('runs');
    if (version !== refreshVersion) return;
    activeRun = runs.some(r => r.active);
    $('savedRunStatus').textContent = runs.length ? '' : 'No saved runs yet.';
    const expanded = new Set([...$('runs').children].filter(row => row.children[1]?.open).map(row => row.dataset.runId));
    const scroll = $('runs').scrollTop;
    $('runs').replaceChildren();
    for (const run of runs) {
      const item = node('div', '', `saved-run${run.id === selected ? ' selected' : ''}`);
      item.dataset.runId = run.id;
      const button = node('button', '', 'saved-run-open'); button.type = 'button'; button.setAttribute('aria-pressed', String(run.id === selected));
      const progress = run.progress?.percent ?? 0;
      button.append(node('strong', conditionName(run)), node('small', `${run.status.replaceAll('_', ' ')} · ${progress.toFixed(1)}%`),
        node('small', configSummary(run), 'saved-run-config-summary'), node('span', '', 'saved-run-state'));
      button.onclick = () => select(run.id, true).then(refresh).catch(e => notice(e.message, true));
      const details = node('details', '', 'saved-run-config'); details.open = expanded.has(run.id);
      details.append(node('summary', 'Run configuration'));
      const fields = node('dl', '');
      for (const [key, value] of Object.entries(configuration(run))) fields.append(node('dt', key.replaceAll('_', ' ')), node('dd', setting(value)));
      details.append(fields);
      const actions = node('div', '', 'saved-run-actions');
      const exportButton = node('button', 'Export'); exportButton.type = 'button'; exportButton.disabled = !run.exportable;
      exportButton.title = run.exportable ? 'Download the complete report JSON' : 'Available after the first report checkpoint';
      exportButton.onclick = () => download(run.id, exportButton); actions.append(exportButton);
      if (run.resumable) {
        const resume = node('button', 'Resume'); resume.type = 'button';
        resume.onclick = async () => { resume.disabled = true; try { await select(run.id, true); if (selected === run.id) await $('resume').onclick(); } catch (error) { notice(error.message, true); } finally { resume.disabled = false; } };
        actions.append(resume);
      }
      const remove = node('button', 'Delete', 'delete-run'); remove.type = 'button'; remove.disabled = !run.deletable;
      remove.title = run.deletable ? 'Delete this saved run and its stored files' : 'Wait until the run has stopped or finished exporting before deleting';
      remove.onclick = () => {
        if (remove.disabled) return;
        deleteTarget = run.id; $('benchmarkDeleteName').textContent = `${conditionName(run)} · ${run.id}`;
        $('benchmarkDeleteError').textContent = ''; $('benchmarkDeleteDialog').showModal(); $('benchmarkDeleteCancel').focus();
      };
      actions.append(remove); item.append(button, details, actions); $('runs').append(item);
    }
    $('runs').scrollTop = scroll; updateSelection();
    if (selected && runs.some(r => r.id === selected)) await select(selected);
    else if (selected) { selected = null; viewMode = 'setup'; remember(null); display('setup'); }
    controls();
  }
  async function poll() {
    clearTimeout(timer);
    try { await refresh(); } catch (e) { notice(`Could not refresh: ${e.message}. Retrying…`, true); }
    timer = setTimeout(poll, 4000);
  }
  $('runForm').onsubmit = async event => {
    event.preventDefault();
    if (busy || activeRun) return;
    busy = true; controls();
    try {
      const condition = {module: $('module').value, memory_context_tokens: +$('budget').value || 10000, max_output_tokens: +$('outputTokens').value, context_limit: +$('contextLimit').value};
      if (condition.module === 'compaction') {
        Object.assign(condition, {retain_percent: +$('retain').value, compaction_mode: $('mode').value});
        if ($('mode').value === 'repeated') condition.compaction_trigger_tokens = +$('trigger').value;
      }
      if (condition.module === 'sliding_window') condition.max_stored_entries = +$('window').value;
      const payload = {variant: $('dataset').value, dataset_revision: $('revision').value.trim(), condition, scope: $('scope').value, repeat: +$('repeat').value, evaluate: $('evaluate').value === 'yes', question_ids: $('questionIds').value.split(/[,\n]+/).map(s => s.trim()).filter(Boolean)};
      const value = await api('runs', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
      selected = value.id; remember(selected); viewMode = 'auto'; activeRun = true; renderRun(value, true);
      notice('Run started. You can leave this page and return to Saved runs.'); await refresh();
    } catch (e) { notice(e.message, true); }
    finally { busy = false; controls(); }
  };
  for (const name of ['module', 'mode', 'scope', 'dataset', 'evaluate', 'retain', 'trigger', 'window', 'questionIds']) $(name).onchange = controls;
  document.querySelectorAll('input[name="longmemModule"]').forEach(radio => { radio.onchange = () => { if (radio.checked) { $('module').value = radio.value; controls(); } }; });
  $('refresh').onclick = () => refresh().catch(e => notice(e.message, true));
  $('newRun').onclick = newRun; $('newReportRun').onclick = newRun;
  $('exportReport').onclick = () => selected && download(selected, $('exportReport'));
  $('benchmarkDeleteCancel').onclick = () => { if (!deleteBusy) { deleteTarget = null; $('benchmarkDeleteDialog').close(); } };
  $('benchmarkDeleteDialog').oncancel = event => { if (deleteBusy) event.preventDefault(); };
  $('benchmarkDeleteDialog').onclose = () => { deleteTarget = null; };
  $('benchmarkDeleteForm').onsubmit = async event => {
    event.preventDefault(); if (!deleteTarget || deleteBusy) return;
    const id = deleteTarget; deleteBusy = true;
    $('benchmarkDeleteConfirm').disabled = true; $('benchmarkDeleteCancel').disabled = true; $('benchmarkDeleteError').textContent = '';
    try {
      await api(`runs/${encodeURIComponent(id)}`, {method:'DELETE'});
      if (selected === id) { selected = null; lastRun = null; loadingRun = null; viewMode = 'setup'; remember(null); display('setup', true); }
      $('benchmarkDeleteDialog').close(); await refresh(); notice('Saved run and its stored files deleted.');
    } catch (error) { $('benchmarkDeleteError').textContent = error.message; }
    finally { deleteBusy = false; $('benchmarkDeleteConfirm').disabled = false; $('benchmarkDeleteCancel').disabled = false; }
  };
  $('viewResults').onclick = () => { viewMode = 'report'; if (lastRun) renderRun(lastRun, true); };
  $('toggleAdvanced').onclick = () => { const show = $('advancedSettings').hidden; $('advancedSettings').hidden = !show; $('toggleAdvanced').setAttribute('aria-expanded', String(show)); };
  $('runForm').addEventListener('invalid', event => {
    if ($('advancedSettings').contains(event.target)) { $('advancedSettings').hidden = false; $('toggleAdvanced').setAttribute('aria-expanded', 'true'); }
  }, true);
  for (const [button, action] of [['stop', 'cancel'], ['stopReport', 'cancel'], ['resume', 'resume']]) $(button).onclick = async () => {
    if (!selected) return;
    $(button).disabled = true;
    try {
      const result = await api(`runs/${encodeURIComponent(selected)}/${action}`, {method: 'POST'});
      if (action === 'resume') viewMode = 'auto';
      notice(result.message || 'Run resumed.'); await refresh();
    } catch (e) { notice(e.message, true); }
    finally { $(button).disabled = false; }
  };
  async function init() {
    try {
      const data = await api('datasets'); datasets = data.datasets;
      $('dataset').replaceChildren();
      for (const d of datasets) {
        const option = node('option', `${d.variant === 's_cleaned' ? 'S' : d.variant === 'm_cleaned' ? 'M' : 'Oracle'} · ${d.available ? (d.bytes / 1e6).toFixed(1) + ' MB' : 'not downloaded'}`);
        option.value = d.variant; option.disabled = !d.available; $('dataset').append(option);
      }
      const first = datasets.find(d => d.available);
      $('dataset').value = first?.variant || ''; $('revision').value = data.revision;
      try { selected = localStorage.getItem('kai3-longmemeval-run') || null; } catch {}
      viewMode = selected ? 'auto' : 'setup';
      notice(first ? 'Your local dataset is ready.' : 'Download a dataset into data/longmemeval, then reload this page.');
      controls(); await poll();
    } catch (e) { notice(e.message, true); }
  }
  init();
})();
