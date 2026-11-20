// Exercise the browser controller with a DOM fixture and mocked network only.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.dataset = {}; this.attrs = {}; this.style = {}; this.value = ''; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(key, value) { this.attrs[key] = value; }
  querySelectorAll(selector) { return this.children.filter(c => selector === 'details[open]' && c.tag === 'details' && c.open); }
  scrollIntoView() {}
  focus() { this.focused = true; }
  click() { this.clicked = true; this.onclick?.(); }
  showModal() { this.open = true; }
  close() { this.open = false; this.onclose?.(); }
  addEventListener() {}
  contains(target) { return this === target || this.children.some(child => child.contains(target)); }
}
const elements = new Map();
const get = id => { if (!elements.has(id)) elements.set(id, new Element('div')); return elements.get(id); };
for (const [id, value] of Object.entries({module:'compaction', scope:'baseline50', mode:'repeated', retain:'50', trigger:'10000', budget:'10000', outputTokens:'8192', contextLimit:'1000000', repeat:'1', evaluate:'yes', window:'100'})) get(id).value = value;
const requests = [], storage = new Map();
const radios = ['compaction','sliding_window','full_context','question_only'].map(value => Object.assign(new Element('input'), {value, checked:value === 'compaction'}));
let runs = [], rejectStart = false, rejectDelete = false, scheduled;
const downloads = [];
function capabilities(run) {
  return {...run, deletable:!run.active, exportable:!!run.cases,
    resumable:!run.active && (run.status !== 'completed' || run.cases?.some(c => c.prediction == null || (run.config.evaluate && !c.judgment))),
    progress:{percent:run.status === 'completed' ? 100 : 0}};
}
const context = vm.createContext({
  document: {getElementById:get, createElement:tag => new Element(tag), createDocumentFragment:() => new Element('fragment'), querySelectorAll:() => radios},
  localStorage: {getItem:key => storage.get(key), setItem:(key,value) => storage.set(key,value)},
  setTimeout:(fn,delay) => { if (delay === 4000) scheduled = fn; else fn(); return 1; }, clearTimeout:() => {},
  URL:{createObjectURL:blob => { downloads.push(blob); return 'blob:report'; }, revokeObjectURL:() => {}},
  fetch: async (url, options = {}) => {
    requests.push({url, ...options});
    const result = data => ({ok:true, json:async () => structuredClone(data)});
    if (url.endsWith('/datasets')) return result({revision:'pinned', datasets:[{variant:'s_cleaned', available:true, bytes:277000000},{variant:'m_cleaned',available:false}]});
    if (url.endsWith('/runs') && options.method === 'POST') {
      if (rejectStart) return {ok:false, json:async () => ({error:'Invalid question selection'})};
      const config = JSON.parse(options.body);
      const run = {id:`run-${runs.length+1}`, status:'starting', active:true, updated_at:1, config};
      runs.push(run); return result(run);
    }
    if (options.method === 'DELETE') {
      if (rejectDelete) return {ok:false,json:async () => ({error:'Worker still finishing'})};
      const id = url.split('/').at(-1); runs = runs.filter(run => run.id !== id); return result({deleted:id});
    }
    if (url.endsWith('/runs')) return result({runs:runs.map(capabilities)});
    if (url.endsWith('/export')) return {ok:true,blob:async () => 'portable-report-json'};
    if (url.endsWith('/cancel')) { runs.at(-1).status = 'cancelled'; runs.at(-1).active = false; return result({message:'Stop requested'}); }
    if (url.endsWith('/resume')) { runs.at(-1).status = 'starting'; runs.at(-1).active = true; return result(runs.at(-1)); }
    return result(capabilities(runs.find(r => url.endsWith('/'+r.id))));
  }
});
vm.runInContext(fs.readFileSync('src/longmemeval.js', 'utf8'), context);
const submit = () => get('runForm').onsubmit({preventDefault(){}});
(async () => {
  await new Promise(setImmediate);
  assert.equal(get('dataset').value, 's_cleaned');
  assert.equal(get('dataset').children[1].disabled, true);
  assert.equal(get('start').disabled, false);
  assert.equal(requests.some(r => r.method === 'POST'), false, 'Opening the page never starts paid execution');
  await submit();
  const payload = JSON.parse(requests.find(r => r.method === 'POST').body);
  assert.equal(payload.scope, 'baseline50');
  assert.equal(payload.evaluate, true);
  assert.deepEqual(payload.condition, {module:'compaction',memory_context_tokens:10000,max_output_tokens:8192,context_limit:1000000,retain_percent:50,compaction_mode:'repeated',compaction_trigger_tokens:10000});
  assert.equal(get('start').disabled, true, 'No concurrent run from the form');
  assert.equal(get('stop').hidden, false);
  assert.equal(get('resume').hidden, true);
  assert.equal(get('setup').hidden, true);
  assert.equal(get('running').hidden, false);
  assert.equal(get('runDetail').hidden, true);
  assert.equal(get('runs').children[0].children[2].children.find(b => b.textContent === 'Delete').disabled, true, 'Active runs cannot be deleted');
  get('viewResults').onclick();
  assert.equal(get('runDetail').hidden, false, 'Partial results use the report view');
  await get('stop').onclick();
  assert.equal(get('resume').hidden, false);
  assert.equal(get('start').disabled, false);
  await get('resume').onclick();
  assert.equal(get('stop').hidden, false);
  assert.equal(get('running').hidden, false, 'Resume returns to progress');
  Object.assign(runs[0], {status:'completed',active:false,summary:{overall:{judged_accuracy:1,evaluation_coverage:0.5}},cases:[
    {question_id:'q1',question_type:'knowledge-update',status:'judged',ingested_messages:12,prediction:'<script>data only</script>',judgment:{correct:1}},
    {question_id:'q2',question_type:'temporal-reasoning',status:'context_limit_exceeded',ingested_messages:10,error:'Too long'}
  ]});
  await scheduled();
  assert.equal(get('progress').attrs['aria-valuenow'], '2');
  assert.equal(get('progress').attrs['aria-valuemax'], '2');
  assert.equal(get('progressBar').style.width, '100%');
  assert.equal(get('running').hidden, true);
  assert.equal(get('runDetail').hidden, false, 'Completion opens the report');
  const firstRow = get('runs').children[0];
  assert.match(firstRow.children[0].children[0].textContent, /Compaction \| 50% \| Repeated/);
  assert.match(firstRow.children[0].children[1].textContent, /100.0%/);
  assert.match(firstRow.children[0].children[2].textContent, /Context: 10000/);
  firstRow.children[1].open = true;
  await scheduled();
  assert.equal(get('runs').children[0].children[1].open, true, 'Expanded configuration survives polling');
  assert.ok(get('runs').children[0].children[1].children[1].children.some(n => n.textContent === 'Compaction threshold (tokens)'));
  await get('runs').children[0].children[2].children.find(b => b.textContent === 'Download JSON').onclick();
  assert.deepEqual(downloads, ['portable-report-json']);
  assert.equal(get('predictions').hidden, false);
  assert.equal(get('predictions').href, '/api/longmemeval/runs/run-1/predictions');
  assert.equal(get('answers').children[0].children[1].children[0].children[1].textContent, '<script>data only</script>', 'Answers are rendered as plain text');
  get('answers').children[0].open = true;
  await scheduled();
  assert.equal(get('answers').children[0].open, true, 'Polling preserves expanded answers');
  get('newReportRun').onclick();
  await new Promise(setImmediate);
  await scheduled();
  assert.equal(get('setup').hidden, false, 'Polling does not leave a new configuration');
  assert.equal(get('sidebarBackdrop').clicked, true, 'Navigation closes the mobile sidebar');
  assert.equal(get('runDetail').hidden, true);
  radios[1].checked = true; radios[1].onchange();
  assert.equal(get('module').value, 'sliding_window', 'Architecture cards select the submitted module');
  assert.equal(get('compactionFields').disabled, true);
  assert.equal(get('windowField').hidden, false);
  get('advancedSettings').hidden = true;
  get('toggleAdvanced').onclick();
  assert.equal(get('advancedSettings').hidden, false);
  assert.equal(get('toggleAdvanced').attrs['aria-expanded'], 'true');
  get('scope').value = 'custom'; get('scope').onchange();
  get('questionIds').value = 'q1, q2\nq3'; get('evaluate').value = 'no';
  await submit();
  const last = JSON.parse(requests.filter(r => r.url.endsWith('/runs') && r.method === 'POST').at(-1).body);
  assert.deepEqual(last.question_ids, ['q1','q2','q3']);
  assert.equal(last.evaluate, false);
  assert.equal(last.condition.max_stored_entries, 100);
  assert.equal('retain_percent' in last.condition, false);
  await get('stop').onclick(); rejectStart = true;
  get('newRun').onclick(); await new Promise(setImmediate);
  await submit();
  assert.equal(get('notice').textContent, 'Invalid question selection');
  assert.equal(get('start').disabled, false);
  await get('runs').children[0].children[0].onclick();
  assert.equal(get('runDetail').hidden, false, 'Saved runs reopen from the sidebar');
  const remove = () => get('runs').children[0].children[2].children.find(b => b.textContent === 'Delete');
  remove().onclick();
  assert.equal(get('benchmarkDeleteDialog').open, true);
  assert.equal(get('benchmarkDeleteCancel').focused, true);
  get('benchmarkDeleteCancel').onclick();
  assert.equal(requests.filter(r => r.method === 'DELETE').length, 0, 'Keeping a run sends no delete request');
  remove().onclick(); rejectDelete = true;
  await get('benchmarkDeleteForm').onsubmit({preventDefault(){}});
  assert.equal(get('benchmarkDeleteError').textContent, 'Worker still finishing');
  assert.equal(get('benchmarkDeleteDialog').open, true, 'Delete errors stay in the confirmation dialog');
  rejectDelete = false;
  await get('benchmarkDeleteForm').onsubmit({preventDefault(){}});
  assert.equal(get('benchmarkDeleteDialog').open, false);
  assert.equal(get('setup').hidden, false, 'Deleting the selected run returns to setup');
  assert.equal(storage.get('kai3-longmemeval-run'), '');
  console.log('LongMemEval UI lifecycle checks passed.');
})().catch(error => { console.error(error); process.exitCode = 1; });
