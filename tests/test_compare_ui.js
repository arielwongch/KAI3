const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
class Element {
    constructor(tag) { this.tag=tag;this.children=[];this.attrs={};this.style={};this.value='';this.textContent=''; }
    append(...items) { this.children.push(...items); }
    replaceChildren(...items) { this.children=items; }
    setAttribute(k,v) { this.attrs[k]=v; }
    getAttribute(k) { return this.attrs[k]??null; }
    removeAttribute(k) { delete this.attrs[k]; }
    getBoundingClientRect() { return {left:0,top:40,right:330,bottom:320,width:330,height:280}; }
    contains(target) { return this===target||this.children.some(c=>typeof c!=='string'&&c.contains(target)); }
    querySelectorAll(selector) { return this.children.filter(c=>typeof c!=='string').flatMap(c=>[...(selector.split(',').includes(c.tag)?[c]:[]),...c.querySelectorAll(selector)]); }
    click() { clicks.push(this); }
    focus() { this.focused=true; }
    select() { this.selectedText=true; }
    close() { this.open=false;this.onclose?.(); }
    showModal() { this.open=true; }
    get childElementCount() { return this.children.length; }
}
const elements = {};
const get = id => elements[id] ||= new Element('div');
const clicks=[],requests=[];
const copies=[];let failClipboard=false;
class ClipboardItem {
    constructor(data){this.data=data;this.types=Object.keys(data);}
    async getType(type){return this.data[type];}
}
const documentEvents={},windowEvents={};
get('comparisonEmpty').append(new Element('span'),new Element('h3'),new Element('p'));
get('category').value='overall';get('headroom').value='10';
get('chartX').value='tokens';get('chartY').value='accuracy';get('tableSort').value='name';get('tableOrder').value='asc';
const overall = {accuracy_percent:80,mean_context_tokens:400,total_context_tokens:2000,context_token_count:5,mean_question_tokens:200,total_question_tokens:null,mean_question_seconds:2,total_question_seconds:null,stored_text_bytes:2048,judged_count:4,selected_count:5,token_count:4,runtime_count:3,case_count:5,storage_count:1,memory_count:1,completion_percent:80};
overall.runtime={mean_total_seconds:8,mean_formation_seconds:6,mean_retrieval_seconds:.5,mean_answer_seconds:1.5,total_seconds:null,total_formation_seconds:30,recorded_total_seconds:null,formation_build_count:1,formation_runtime_count:1,unallocated_formation_seconds:0,count:3,record_count:5};
const temporal = {...overall,accuracy_percent:100,mean_question_tokens:100,mean_question_seconds:null,runtime:{...overall.runtime,mean_total_seconds:null,mean_formation_seconds:null,mean_retrieval_seconds:null,mean_answer_seconds:null,count:0},judged_count:1,selected_count:2,completion_percent:50};
const report = {comparison:{rows:[{module:'vector_store',overall,categories:{2:temporal}}]}};
const upload='uploads/0123456789abcdef0123456789abcdef/Trial (vector_k=10) 測試.json';
let library=['run.json',upload],reportOverrides={},failDelete=false,failDownload=false,failLoad=false,failRename=false;
const uploadResponses=[];
class FormData { constructor(){this.data=new Map();}append(key,value){this.data.set(key,value);}get(key){return this.data.get(key);} }
const resizeObservers=[];
class ResizeObserver {constructor(callback){this.callback=callback;resizeObservers.push(this);}observe(element){this.element=element;}}
const context = vm.createContext({ResizeObserver,document:{getElementById:get,createElement:tag=>new Element(tag),createElementNS:(_,tag)=>new Element(tag),createTextNode:text=>text,addEventListener:(name,handler)=>documentEvents[name]=handler},
    Blob,ClipboardItem,navigator:{clipboard:{
        writeText:async text=>{if(failClipboard)throw Object.assign(new Error('Denied'),{name:'NotAllowedError'});copies.push({text});},
        write:async items=>{if(failClipboard)throw Object.assign(new Error('Denied'),{name:'NotAllowedError'});copies.push({items});}
    }},
    window:{innerWidth:1024,innerHeight:768,addEventListener:(name,handler)=>windowEvents[name]=handler},
    URL:{createObjectURL:()=> 'blob:selected',revokeObjectURL:()=>{}},setTimeout:fn=>fn(),FormData,
    fetch:async (url,options={})=>{requests.push({url,...options});if(url==='/api/results/import?compact=1'){const response=uploadResponses.shift();assert(response,'Unexpected upload request');if(response.path&&!library.includes(response.path))library.push(response.path);if(response.path)reportOverrides[response.path]=response.report;return {ok:!response.error,status:response.error?409:response.replaced?200:201,json:async()=>response};}if(url==='/api/results/rename'){if(failRename)return {ok:false,status:409,json:async()=>({error:'Name already exists'})};const payload=JSON.parse(options.body),path=payload.path.slice(0,payload.path.lastIndexOf('/')+1)+payload.name;library=library.map(name=>name===payload.path?path:name);if(reportOverrides[payload.path]){reportOverrides[path]=reportOverrides[payload.path];delete reportOverrides[payload.path];}return {ok:true,json:async()=>({path})};}const failed=(options.method==='DELETE'&&failDelete)||(url.includes('&download=1')&&failDownload)||(url.includes('/comparison?path=')&&failLoad);return {ok:!failed,blob:async()=>({}),json:async()=>failed?{error:'Test failure'}:url==='/api/results/comparison'?{files:library,reports:Object.fromEntries(library.map(name=>[name,reportOverrides[name]||report]))}:{report}};}});
vm.runInContext(fs.readFileSync('src/compare.js','utf8'),context);
const evaluate = code => vm.runInContext(code,context);
(async()=>{
    await new Promise(setImmediate);
    assert.equal(get('library').children.length,2);
    evaluate('ensureRecordedAxisOptions()');
    for(const id of ['chartX','chartY'])assert.equal(get(id).children.filter(option=>option.value==='recordedTokens').length,1,'Cached templates get the missing axis option once');
    assert.equal(get('downloadSelected').disabled,true);
    assert.equal(get('comparisonEmpty').hidden,false);
    assert.equal(get('accuracyCopy').children[0].children[1].disabled,true,'Empty tables cannot be copied');
    assert.equal(get('library').children[0].children[1].children.length,2,'File cards contain only Rename and Delete');
    assert.equal(get('library').querySelectorAll('a').length,0,'Downloads are available only through Download selected');
    assert.equal(evaluate(`displayName(${JSON.stringify(upload)})`),'Trial (vector_k=10) 測試.json');
    assert.equal(evaluate("displayName('uploads/0123456789abcdef0123456789abcdef-old.json')"),'old.json');
    evaluate(`resultIdentities={'run.json':{run_id:'source-first',setup_fingerprint:'same',updated_at:100},[${JSON.stringify(upload)}]:{run_id:'source-second',setup_fingerprint:'same'}};savedSourceRuns=new Set(['source-first']);renderLibrary()`);
    assert.equal(get('sidebarResults').children.length,2);
    const matchDisclosure=get('sidebarResults').querySelectorAll('details').find(item=>item.className==='matching-links');
    matchDisclosure.open=true;matchDisclosure.ontoggle();evaluate('renderLibrary()');
    assert.equal(get('sidebarResults').querySelectorAll('details').find(item=>item.className==='matching-links').open,true,'Matching links stay expanded during metadata refresh');
    const beforeViewing=evaluate('selected.size');
    get('sidebarResults').children[0].children[0].onclick();
    assert.equal(get('resultReportSection').hidden,false);
    assert.match(get('resultReportFrame').src,/result=run.json&embedded=1/);
    assert.match(get('resultReportIdentity').textContent,/source-first/);
    assert.equal(get('sidebarResults').children[0].children[0].getAttribute('aria-current'),'true');
    assert.equal(get('resultReportMatches').children[0].href,'/benchmark?run=source-first');
    assert.equal(evaluate('setupMatches(viewedResult).length'),1);
    assert.equal(evaluate('selected.size'),beforeViewing,'Viewing a report never selects it for comparison');
    evaluate("savedMatchingRuns=[{run_id:'another-run',setup_fingerprint:'same'},{run_id:'different',setup_fingerprint:'other'}];renderLibrary()");
    assert.equal(evaluate("matchingSavedRuns('run.json').length"),2,'Matches include the original source and repeated setups in LOCOMO');
    assert.match(evaluate("resultMatchText('run.json')"),/2 matching LOCOMO runs/);
    assert.match(get('resultReportMatches').children.find(child=>child.tag==='p').textContent,/2 matching LOCOMO runs/);
    assert.match(get('library').children[0].children[0].children[1].children[2].textContent,/2 matching LOCOMO runs/);
    evaluate("resultIdentities['run.json'].setup_fingerprint=null;renderLibrary()");
    assert.equal(evaluate("matchingSavedRuns('run.json')[0].run_id"),'source-first','Legacy exports still link to their original saved run');
    evaluate("resultIdentities['run.json'].setup_fingerprint='same';savedMatchingRuns=[];renderLibrary()");
    get('sidebarResultSearch').value='no-match';get('sidebarResultSearch').oninput();
    assert.equal(get('sidebarResults').children.length,1);
    assert.equal(get('sidebarResults').children[0].textContent,'No matching results.');
    get('sidebarResultSearch').value='';get('sidebarResultSearch').oninput();
    get('closeResultReport').onclick();
    assert.equal(get('resultReportSection').hidden,true);
    assert.equal(get('resultReportFrame').src,'about:blank');
    assert.match(evaluate("identityText({run_id:123,config:{modules:'invalid'}})"),/Run ID unavailable/);
    const checkbox=get('library').children[0].children[0].children[0];
    checkbox.checked=true;const selecting=checkbox.onchange();
    assert.equal(get('status').attrs['data-loading'],'true');
    assert.equal(get('library').children[0].children[0].children[1].attrs['data-loading'],'true');
    await selecting;
    assert.equal(get('status').attrs['data-loading'],undefined);
    assert.equal(get('library').children[0].children[0].children[1].attrs['data-loading'],undefined);
    assert.equal(get('downloadSelected').disabled,false);
    assert.equal(get('comparisonEmpty').hidden,true);
    const accuracyControls=get('accuracyCopy').children[0];
    const copyFormat=accuracyControls.children[0].children[0],copyButton=accuracyControls.children[1],copyFeedback=accuracyControls.children[2];
    const mainRows=JSON.parse(evaluate("JSON.stringify(tableCopyRows(el('types')))"));
    assert.equal(mainRows.length,2);
    assert.equal(mainRows[1][2],'100%');
    assert.equal(JSON.stringify(mainRows).includes('judged /'),false,'Secondary accuracy counts are omitted');
    assert.equal(JSON.stringify(mainRows).includes('Unknown protocol'),false,'Secondary run notes are omitted');
    await copyButton.onclick();
    assert.equal(copies.at(-1).text,mainRows.map(row=>row.join('\t')).join('\r\n'));
    assert.match(copyFeedback.textContent,/Copied spreadsheet/);
    copyFormat.value='markdown';copyFormat.onchange();await copyButton.onclick();
    assert.match(copies.at(-1).text,/^\| Run \| Multi-hop/);
    assert.match(copies.at(-1).text,/\| --- \| ---/);
    assert.match(copyFeedback.textContent,/Copied Markdown/);
    copyFormat.value='html';copyFormat.onchange();await copyButton.onclick();
    const formatted=copies.at(-1).items[0];
    assert.deepEqual(formatted.types,['text/html','text/plain']);
    const html=await (await formatted.getType('text/html')).text();
    assert.match(html,/<thead><tr><th /);
    assert.equal(html.includes('<small>'),false);
    assert.equal(await (await formatted.getType('text/plain')).text(),mainRows.map(row=>row.join('\t')).join('\r\n'));
    assert.match(copyFeedback.textContent,/Copied formatted/);
    context.ClipboardItem=undefined;await copyButton.onclick();
    assert.match(copyFeedback.textContent,/formatted copy is unavailable/);
    context.ClipboardItem=ClipboardItem;
    failClipboard=true;const previousCopies=copies.length;await copyButton.onclick();failClipboard=false;
    assert.equal(copies.length,previousCopies);
    assert.match(copyFeedback.textContent,/Copy blocked by the browser/);
    assert.equal(copyFeedback.attrs['data-tone'],'error');
    assert.equal(copyButton.disabled,false);
    assert.equal(copyButton.attrs['data-loading'],undefined);
    const originalWriteText=context.navigator.clipboard.writeText;
    let releaseCopy,writeCalls=0;
    context.navigator.clipboard.writeText=()=>{writeCalls++;return new Promise(resolve=>releaseCopy=resolve);};
    copyFormat.value='tsv';const copying=copyButton.onclick();
    assert.equal(copyButton.disabled,true);assert.equal(copyFormat.disabled,true);
    assert.equal(copyButton.attrs['data-loading'],'true');
    await copyButton.onclick();assert.equal(writeCalls,1,'Pending copy blocks duplicate writes');
    releaseCopy();await copying;
    assert.equal(copyButton.disabled,false);assert.equal(copyFormat.disabled,false);
    context.navigator.clipboard.writeText=originalWriteText;
    assert.equal(get('runtimeBreakdown').querySelectorAll('button').length,1);
    assert.equal(get('coverage').querySelectorAll('button').length,2);
    for(const button of [...get('runtimeBreakdown').querySelectorAll('button'),...get('coverage').querySelectorAll('button')]){
        assert.equal(button.disabled,false);await button.onclick();assert(copies.at(-1).text.includes('\r\n'));
    }
    context.specialRows=[['Name','Value'],['A\t"B"\nC|<script>&_','0']];
    assert.equal(evaluate('tableAsTSV(specialRows)'), 'Name\tValue\r\n"A\t""B""\nC|<script>&_"\t0');
    assert.equal(evaluate('tableAsMarkdown(specialRows).includes("\\\\|")'),true);
    assert.equal(evaluate('tableAsMarkdown(specialRows).includes("<script>")'),false);
    assert.equal(evaluate('tableAsHTML(specialRows).includes("<script>")'),false);
    assert.equal(evaluate('tableAsHTML(specialRows).includes("&lt;script&gt;&amp;_")'),true);
    await get('downloadSelected').onclick();
    assert.equal(clicks.at(-1).download,'run.json');
    assert(requests.some(r=>r.url.includes('path=run.json&download=1')));
    assert.equal(get('charts').children.length,1);
    const svg=chart=>chart.children.find(c=>c.tag==='svg');
    const point=chart=>svg(chart).children.find(c=>c.tag==='g');
    const textContent=element=>[element.textContent,...element.children.map(c=>typeof c==='string'?c:textContent(c))].join(' ');
    const chooseAxes=(x,y)=>{get('chartX').value=x;get('chartY').value=y;get('chartX').onchange();assert.equal(get('charts').children.length,1);return get('charts').children[0];};
    let current=get('charts').children[0];
    assert(current.children.includes(get('runLegend')),'The run/color legend is inside the chart card');
    assert(current.children.indexOf(get('runLegend'))<current.children.indexOf(svg(current)),'Legend is above the plotting area');
    assert.match(svg(current).attrs['aria-label'],/X: Memory \+ answering tokens\/question, axis from 0 to 250 tokens; Y: Judged accuracy, axis from 0 to 100 %/);
    assert.equal(svg(current).attrs.viewBox,undefined,'Text is not enlarged or shrunk by an SVG viewBox');
    const dots=chart=>svg(chart).querySelectorAll('circle').filter(c=>c.attrs.class==='chart-dot');
    assert.equal(dots(current).length,1);
    point(current).onpointerenter({clientX:1000,clientY:750});
    assert.equal(get('chartTooltip').hidden,false);
    assert.match(textContent(get('chartTooltip')),/Run 1.*run.json.*Vector Store.*X · Memory \+ answering tokens\/question.*200 tokens.*Y · Judged accuracy.*80 %/);
    assert.match(textContent(get('chartTooltip')),/Cases with token usage.*4 \/ 5.*Total memory \+ answering tokens.*Unavailable.*Judged \/ selected.*4 \/ 5/);
    assert(Number.parseFloat(get('chartTooltip').style.left)+330<=1012);
    assert(Number.parseFloat(get('chartTooltip').style.top)+280<=756);
    point(current).onpointerleave();assert.equal(get('chartTooltip').hidden,true);
    context.document.activeElement=point(current);point(current).onfocus();point(current).onpointerleave();
    assert.equal(get('chartTooltip').hidden,false);
    point(current).onblur();assert.equal(get('chartTooltip').hidden,true);
    context.document.activeElement=null;point(current).onfocus();
    documentEvents.keydown({key:'Escape'});assert.equal(get('chartTooltip').hidden,true);
    overall.accuracy_percent=60;current=chooseAxes('tokens','accuracy');
    const originalX=Number(dots(current)[0].attrs.cx),originalY=Number(dots(current)[0].attrs.cy);
    current=chooseAxes('accuracy','tokens');
    assert(Number(dots(current)[0].attrs.cx)<originalX,'Changing X changes the horizontal coordinate');
    assert(Number(dots(current)[0].attrs.cy)<originalY,'Changing Y changes the vertical coordinate');
    overall.accuracy_percent=80;
    for(const x of ['accuracy','context','tokens','storage','runtime'])for(const y of ['accuracy','context','tokens','storage','runtime']){
        current=chooseAxes(x,y);assert.equal(dots(current).length,1);
        point(current).onfocus();assert.equal(get('chartTooltip').hidden,false);
    }
    current=chooseAxes('context','accuracy');point(current).onfocus();
    assert.match(textContent(get('chartTooltip')),/Context tokens\/question.*400 tokens.*Cases with context counts.*5 \/ 5.*Total context tokens.*2,000/);
    assert.match(textContent(get('chartTooltip')),/excludes the question, instructions, generated output/);
    const savedContext=overall.mean_context_tokens;delete overall.mean_context_tokens;
    current=chooseAxes('context','accuracy');assert.equal(dots(current).length,0,'Missing context size cannot use provider token cost');
    overall.mean_context_tokens=savedContext;
    current=chooseAxes('runtime','accuracy');point(current).onfocus();
    assert.match(textContent(get('chartTooltip')),/Runtime per question.*8 s/,'Runtime uses the formation-inclusive value, not legacy mean_question_seconds');
    assert.match(textContent(get('chartTooltip')),/Formation per question.*6 s.*Retrieval per question.*0.5 s.*Answering per question.*1.5 s/);
    assert.match(textContent(get('chartTooltip')),/Total formation \(all types\).*30 s.*Measured formation builds.*1 \/ 1/);
    assert.match(textContent(get('chartTooltip')),/Excludes judging/);
    assert.match(textContent(get('runtimeBreakdown')),/Formation total.*Combined total.*Formation \/ question.*Retrieval \/ question.*Answering \/ question.*Combined \/ question/);
    const savedRuntime=overall.runtime;delete overall.runtime;
    current=chooseAxes('runtime','accuracy');assert.equal(dots(current).length,0,'Legacy question time is never silently used as formation-inclusive runtime');
    overall.runtime=savedRuntime;
    const originalUsage=overall.token_usage,originalMean=overall.mean_question_tokens;
    overall.mean_question_tokens=null;overall.token_usage={known_recorded_tokens:716531,question_count:100,missing_request_count:12,missing_failed_request_count:12,usage_complete:false};
    current=chooseAxes('tokens','accuracy');
    assert.equal(dots(current).length,0,'Missing failed-request usage keeps complete totals unavailable');
    assert.match(textContent(current),/12 requests have no recorded token usage.*12 failed requests/);
    const recordedAction=current.querySelectorAll('button').find(button=>button.className==='plot-recorded-tokens');
    assert(recordedAction,'A recorded lower-bound view is available without changing the original measurement');recordedAction.onclick();
    assert.equal(get('chartX').value,'recordedTokens');current=get('charts').children[0];
    assert.equal(dots(current).length,1);assert.equal(point(current).getAttribute('data-token-coverage'),'lower-bound');
    assert.equal(dots(current)[0].attrs.fill,'none','Incomplete usage is drawn as a hollow point');
    point(current).onfocus();assert(textContent(get('chartTooltip')).includes(String.fromCodePoint(0x2265)+' 7,165.31 tokens'));
    assert.match(textContent(get('chartTooltip')),/Incomplete: recorded lower bound.*Recorded questions.*100/);
    assert.equal(overall.mean_question_tokens,null,'The lower-bound chart never rewrites the unknown complete total');
    get('category').value='2';get('category').onchange();
    assert.equal(evaluate("chartMetrics.recordedTokens.value(rows()[0])"),7165.31,'Run-level recorded usage does not get divided by category question counts');
    assert.match(textContent(get('charts')),/all question types/);
    overall.token_usage={known_recorded_tokens:null,question_count:100};current=chooseAxes('recordedTokens','accuracy');
    assert.equal(dots(current).length,0,'Missing recorded subtotals never become zero');
    overall.token_usage={known_recorded_tokens:1,question_count:0};current=chooseAxes('recordedTokens','accuracy');
    assert.equal(dots(current).length,0,'An empty workload cannot produce an average');
    overall.token_usage=originalUsage;overall.mean_question_tokens=originalMean;get('category').value='overall';
    current=chooseAxes('tokens','accuracy');
    get('headroom').value='30';get('headroom').onchange();
    assert.equal(get('chartTooltip').hidden,true);
    assert.match(svg(get('charts').children[0]).attrs['aria-label'],/axis from 0 to 300 tokens.*axis from 0 to 100 %/);
    resizeObservers[0].callback([{contentRect:{width:500}}]);
    assert.equal(get('charts').children.length,1,'Container resizes redraw the same scatter plot');
    get('category').value='2';get('category').onchange();
    assert.equal(evaluate('rows()[0].metrics.mean_question_tokens'),100);
    assert.equal(evaluate('rows()[0].overall.stored_text_bytes'),2048);
    current=chooseAxes('runtime','accuracy');
    assert.equal(dots(current).length,0,'Either missing axis value omits the dot');
    const missing=current.querySelectorAll('button')[0];assert(missing);
    missing.onfocus();assert.match(textContent(get('chartTooltip')),/Runtime per question.*Unavailable.*Judged accuracy.*100 %/);
    assert.match(textContent(get('chartTooltip')),/Total formation \(all types\).*30 s/,'Category filtering retains run-level formation total');
    assert.match(textContent(get('runtimeBreakdown')),/30.*1 \/ 1 builds measured.*Unavailable/);
    current=chooseAxes('storage','accuracy');point(current).onfocus();
    assert.match(textContent(get('chartTooltip')),/2 KiB.*All question types \(run total\).*Stored text bytes.*2,048.*Measured current snapshots.*1 \/ 1/);
    assert.match(textContent(get('chartTooltip')),/Y · Question type.*Temporal/);
    windowEvents.scroll();assert.equal(get('chartTooltip').hidden,true);
    overall.stored_text_bytes=0;get('category').onchange();
    assert.equal(Number(dots(get('charts').children[0])[0].attrs.cx),60,'Zero is plotted at the horizontal origin');
    overall.stored_text_bytes=2048;
    current=chooseAxes('accuracy','tokens');
    point(current).onclick({clientX:40,clientY:60});assert.equal(get('chartTooltip').hidden,false);
    documentEvents.pointerdown({target:new Element('div')});assert.equal(get('chartTooltip').hidden,true);
    get('category').value='5';get('category').onchange();
    assert.equal(evaluate('rows()[0].metrics.accuracy_percent'),undefined);
    checkbox.checked=false;await checkbox.onchange();
    assert.equal(evaluate('rows().length'),0);
    assert.equal(get('save').disabled,true);
    get('search').value='(vector_k=10)';get('search').oninput();
    assert.equal(get('library').children.length,1);
    await get('selectVisible').onclick();
    assert.equal(evaluate('selected.size'),1,'Select visible respects search');
    get('search').value='';get('search').oninput();
    await get('selectVisible').onclick();
    assert.equal(evaluate('selected.size'),2);
    await get('downloadSelected').onclick();
    assert.deepEqual(clicks.slice(-2).map(link=>link.download).sort(),['Trial (vector_k=10) 測試.json','run.json'].sort());
    assert.equal(requests.some(r=>r.url==='/api/results/download'),false,'No ZIP request is made');
    failDownload=true;await get('downloadSelected').onclick();
    assert.match(get('status').textContent,/Requested 0 separate JSON.*Test failure/);
    assert.equal(get('downloadSelected').disabled,false);
    failDownload=false;
    assert.equal(get('status').attrs['data-loading'],undefined,'Failed downloads clear their indicator');
    assert.equal(get('downloadSelected').attrs['data-loading'],undefined);
    const cardFor=path=>get('library').children.find(c=>c.attrs['data-path']===path);
    const remove=()=>cardFor(upload).children[1].children[1];
    remove().onclick();
    assert.equal(get('deleteDialog').open,true);
    assert.equal(get('cancelDelete').focused,true);
    get('deleteDialog').returnValue='cancel';await get('deleteDialog').onclose();
    assert.equal(evaluate('selected.size'),2,'Cancelling delete keeps selection');
    assert.equal(requests.filter(r=>r.method==='DELETE').length,0);
    evaluate(`openResultReport(${JSON.stringify(upload)})`);
    failDelete=true;remove().onclick();get('deleteDialog').returnValue='delete';await get('deleteDialog').onclose();
    assert.equal(evaluate('selected.size'),2,'Failed deletion keeps selection');
    assert.equal(get('status').attrs['data-tone'],'error');
    assert.equal(get('resultReportSection').hidden,false,'Failed deletion leaves the viewed report open');
    remove().onclick();assert.equal(get('deleteDialog').returnValue,'','Reopening resets prior confirmation so Escape cannot delete');await get('deleteDialog').onclose();
    assert.equal(evaluate('selected.size'),2);
    failDelete=false;remove().onclick();get('deleteDialog').returnValue='delete';await get('deleteDialog').onclose();
    assert.equal(evaluate('selected.size'),1);
    assert.equal(get('library').children.length,1);
    assert.equal(evaluate(`loaded.has(${JSON.stringify(upload)})`),false);
    assert.equal(get('resultReportSection').hidden,true,'Deleting the viewed file closes its report');
    get('clearSelection').onclick();
    assert.equal(get('downloadSelected').disabled,true);
    library=['missing.json'];await get('refresh').onclick();evaluate('comparisonReports={};comparisonErrors={}');failLoad=true;
    await get('selectVisible').onclick();
    assert.equal(evaluate('selected.size'),0);
    assert.equal(get('status').attrs['data-tone'],'error');
    assert.equal(get('selectVisible').disabled,false);
    failLoad=false;library=[upload];
    const conflict={error:'Duplicate filename',conflicts:[upload],duplicate_name:'Trial (vector_k=10) 測試 (1).json'};
    const numbered='uploads/new/Trial (vector_k=10) 測試 (1).json';
    const tick=()=>new Promise(setImmediate);
    const imports=()=>requests.filter(r=>r.url==='/api/results/import?compact=1');
    // Each duplicate in one batch must receive its own prompt; skipping never
    // sends a second write request, and new imports continue after a conflict.
    uploadResponses.push(conflict,conflict,{path:numbered,report},{path:'uploads/new/fresh.json',report});
    get('uploads').files=[{name:'Trial (vector_k=10) 測試.json'},{name:'Trial (vector_k=10) 測試.json'},{name:'fresh.json'}];
    let uploading=get('uploads').onchange();await tick();
    assert.equal(get('duplicateDialog').open,true);
    assert.equal(get('status').attrs['data-loading'],undefined,'Waiting for a duplicate choice is not loading');
    assert.equal(get('duplicateDialog').returnValue,'');
    assert.equal(get('skipDuplicate').focused,true);
    assert.match(get('duplicateProgress').textContent,/UPLOAD 1 OF 3/);
    get('duplicateDialog').returnValue='skip';get('duplicateDialog').onclose();await tick();
    assert.match(get('duplicateProgress').textContent,/UPLOAD 2 OF 3/);
    assert.match(get('duplicateNewName').textContent,/\(1\)\.json/);
    assert.equal(imports().at(-1).body.get('action'),'ask','Second conflict needs an independent choice');
    get('duplicateDialog').returnValue='duplicate';get('duplicateDialog').onclose();await uploading;
    assert.equal(imports().at(-2).body.get('action'),'duplicate');
    assert.equal(imports().at(-1).body.get('action'),'ask','Choice does not carry over to next file');
    assert.equal(evaluate(`selected.has(${JSON.stringify(numbered)})`),true);
    assert.equal(evaluate(`selected.has(${JSON.stringify(upload)})`),false);
    assert.match(get('status').textContent,/2 file\(s\) saved.*1 skipped/);
    assert.equal(get('uploads').disabled,false);
    // Replacement targets are explicit when older files share a basename.
    const other='uploads/another/Trial (vector_k=10) 測試.json';library.push(other);
    const replacement={...report,status:'new replacement'};
    uploadResponses.push({...conflict,conflicts:[upload,other]},{path:other,report:replacement,replaced:true});
    get('uploads').files=[{name:'Trial (vector_k=10) 測試.json'}];
    uploading=get('uploads').onchange();await tick();
    assert.equal(get('replaceTarget').children.length,2);
    get('replaceTarget').value=other;get('duplicateDialog').returnValue='replace';get('duplicateDialog').onclose();await uploading;
    assert.equal(imports().at(-1).body.get('action'),'replace');
    assert.equal(imports().at(-1).body.get('replace_path'),other);
    assert.equal(evaluate(`loaded.get(${JSON.stringify(other)}).status`),'new replacement');
    assert.match(get('status').textContent,/1 replaced/);
    // Escape resets any prior confirmation and means skip for this file only.
    uploadResponses.push(conflict);get('uploads').files=[{name:'Trial (vector_k=10) 測試.json'}];
    uploading=get('uploads').onchange();await tick();
    assert.equal(get('duplicateDialog').returnValue,'');get('duplicateDialog').onclose();await uploading;
    assert.match(get('status').textContent,/1 skipped/);
    assert.equal(uploadResponses.length,0);
    evaluate(`openResultReport(${JSON.stringify(other)})`);
    cardFor(other).children[1].children[0].onclick();
    assert.equal(get('renameDialog').open,true);
    get('renameDialog').onclose();
    assert.equal(evaluate('pendingRename!==null'),true,'A queued close must not clear a reopened rename dialog');
    assert.equal(get('renameName').value,'Trial (vector_k=10) 測試.json');
    get('renameName').value='A renamed (2).json';failRename=true;
    await get('renameForm').onsubmit({preventDefault(){}});
    assert.equal(get('renameError').textContent,'Name already exists');
    assert.equal(get('renameDialog').open,true,'Failed rename keeps the editor open');
    assert.equal(evaluate(`selected.has(${JSON.stringify(other)})`),true);
    failRename=false;await get('renameForm').onsubmit({preventDefault(){}});
    const renamed='uploads/another/A renamed (2).json';
    assert.equal(evaluate(`selected.has(${JSON.stringify(other)})`),false);
    assert.equal(evaluate(`selected.has(${JSON.stringify(renamed)})`),true);
    assert.equal(evaluate(`loaded.get(${JSON.stringify(renamed)}).status`),'new replacement');
    assert.equal(evaluate('viewedResult'),renamed);
    assert.equal(get('resultReportFrame').src,'/benchmark?result='+encodeURIComponent(renamed)+'&embedded=1');
    assert.equal(get('renameDialog').open,false);
    assert.equal(get('library').children[0].children[0].children[1].children[0].textContent,'A renamed (2).json');
    const renameCalls=requests.filter(r=>r.url==='/api/results/rename').length;
    cardFor(renamed).children[1].children[0].onclick();get('renameCancel').onclick();
    assert.equal(requests.filter(r=>r.url==='/api/results/rename').length,renameCalls);
    library=['z.json','uploads/old/b.json','Alpha.json','run10.json','uploads/old/run2.json'];await get('refresh').onclick();
    assert.deepEqual(get('library').children.map(c=>c.children[0].children[1].children[0].textContent),['Alpha.json','b.json','run2.json','run10.json','z.json']);
    context.sortFixtures=[
        ['Zeta.json',{accuracy_percent:90,mean_question_tokens:0,mean_question_seconds:5,stored_text_bytes:1024,completion_percent:100},90,10],
        ['Alpha.json',{accuracy_percent:80,mean_question_tokens:200,mean_question_seconds:2,stored_text_bytes:2048,completion_percent:80},10,90],
        ['Missing.json',{accuracy_percent:null,mean_question_tokens:null,mean_question_seconds:null,stored_text_bytes:null,completion_percent:null},null,null],
        ['Tied.json',{accuracy_percent:90,mean_question_tokens:100,mean_question_seconds:1,stored_text_bytes:1024,completion_percent:90},90,50]
    ];
    evaluate(`selected.clear();loaded.clear();for(const [name,overall,a,b] of sortFixtures){overall.runtime={mean_total_seconds:overall.mean_question_seconds};loaded.set(name,{comparison:{rows:[{module:'vector_store',overall,categories:{1:{...overall,accuracy_percent:a},2:{...overall,accuracy_percent:b}}}]}});selected.add(name);}el('category').value='overall';render();`);
    const chartNames=()=>svg(get('charts').children[0]).children.filter(c=>c.tag==='g').map(c=>c.attrs['data-path']);
    const tableNames=()=>get('types').children[1].children.map(row=>row.children[0].textContent.split(': ')[1].split(' ·')[0]+'.json');
    const identity=name=>svg(get('charts').children[0]).children.find(c=>c.attrs?.['data-path']===name).attrs['aria-label'].split(';')[0];
    const tiedIdentity=identity('Tied.json');
    assert.deepEqual(chartNames(),['Alpha.json','Tied.json','Zeta.json']);
    assert.deepEqual(tableNames(),['Alpha.json','Missing.json','Tied.json','Zeta.json'],'Table keeps missing runs in name order');
    for(const metric of ['accuracy','tokens','runtime','storage']){
        chooseAxes(metric,'accuracy');
        assert.deepEqual(chartNames(),['Alpha.json','Tied.json','Zeta.json']);
        assert.equal(identity('Tied.json'),tiedIdentity,'Run identity stays stable across axes');
    }
    chooseAxes('storage','accuracy');point(get('charts').children[0]).onfocus();
    assert.match(textContent(get('chartTooltip')),/Run 1.*Alpha.json.*2 KiB.*80 %/);
    const points=svg(get('charts').children[0]).children.filter(c=>c.tag==='g');
    points[1].onfocus();assert.match(textContent(get('chartTooltip')),/Also at these coordinates: Run 4: Zeta/);
    assert.equal(dots(get('charts').children[0]).length,3,'Overlapping measured runs each retain a point');
    get('category').value='2';get('category').onchange();
    assert.deepEqual(chartNames(),['Alpha.json','Tied.json','Zeta.json']);
    const chooseTable=field=>{get('tableSort').value=field;get('tableSort').onchange();};
    chooseTable('category:1');assert.deepEqual(tableNames(),['Tied.json','Zeta.json','Alpha.json','Missing.json']);
    chooseTable('category:2');assert.deepEqual(tableNames(),['Alpha.json','Tied.json','Zeta.json','Missing.json'],'Choosing a new metric replaces the previous table sort');
    let headers=get('types').children[0].children[0].children;
    assert.equal(headers.filter(th=>th.attrs['aria-sort']).length,1,'Only one header carries an active sort');
    assert.equal(headers[2].attrs['aria-sort'],'descending');
    get('tableOrder').value='asc';get('tableOrder').onchange();assert.deepEqual(tableNames(),['Zeta.json','Tied.json','Alpha.json','Missing.json']);
    chooseTable('completion');assert.deepEqual(tableNames(),['Zeta.json','Tied.json','Alpha.json','Missing.json']);
    chooseTable('name');assert.equal(get('tableOrder').value,'asc');assert.deepEqual(tableNames(),['Alpha.json','Missing.json','Tied.json','Zeta.json']);
    evaluate("loaded.get('Alpha.json').comparison.warnings=[{message:'Filename window 100 differs from configured window 50'}];loaded.get('Alpha.json').comparison.rows[0].overall.token_usage={known_recorded_tokens:12345,missing_failed_request_count:2};render();");
    assert.match(textContent(get('coverage')),/Known memory \+ answer tokens \(lower bound\)/);
    assert.match(textContent(get('coverage')),/12,345/);
    assert.match(textContent(get('coverage')),/Filename window 100 differs from configured window 50/);
    evaluate("loaded.get('Alpha.json').comparison.rows[0].overall.compaction={requested_retain_percent:35,mean_actual_retain_percent:30,total_seconds:2,attempt_count:3};");
    get('chartX').value='retained';get('chartY').value='actualRetained';get('chartX').onchange();
    assert.equal(dots(get('charts').children[0]).length,1,'Compaction axes keep whole-run measurements under category filtering; legacy runs remain unavailable');
    get('chartX').value='compactionSeconds';get('chartY').value='compactionCalls';get('chartX').onchange();
    assert.equal(dots(get('charts').children[0]).length,1,'Compaction overhead plots include the measured run');
    evaluate("loaded.get('Alpha.json').comparison.rows[0].overall.compaction.analysis={final_one_shot_cohort:{aggregate_compression_factor:4,weighted_retained_percent:25},history:{event_latency:{p95_seconds:2.5}}};");
    get('chartX').value='compressionFactor';get('chartY').value='weightedRetained';get('chartX').onchange();
    assert.equal(dots(get('charts').children[0]).length,1,'Aggregate axes require measured one-shot cohorts');
    get('chartY').value='compactionP95';get('chartY').onchange();
    assert.equal(dots(get('charts').children[0]).length,1,'Measured event latency is available as an axis');
    evaluate("loaded.get('Alpha.json').comparison.rows[0].overall.compaction.analysis.final_one_shot_cohort.aggregate_compression_factor=null;");
    get('chartX').onchange();
    assert.equal(dots(get('charts').children[0]).length,0,'Unavailable or incomplete ratios never become zero');
    // Explicit refresh fetches selected content and drops unselected cache.
    let fresh={comparison:{rows:[{module:'vector_store',overall:{...overall,accuracy_percent:11},categories:{}}]}};
    let refreshFail=false,delayOld=false,finishOld;
    context.fetch=async url=>{
        if(url==='/api/results/comparison')return {ok:true,json:async()=>({files:['refresh.json','unselected.json'],reports:refreshFail?{}:{'refresh.json':fresh,'unselected.json':fresh},errors:refreshFail?{'refresh.json':'locked'}:{}})};
        if(delayOld){delayOld=false;return new Promise(resolve=>finishOld=resolve);}
        return {ok:!refreshFail,status:refreshFail?503:200,json:async()=>refreshFail?{error:'locked'}:{report:fresh}};
    };
    evaluate("selected.clear();loaded.clear();selected.add('refresh.json');loaded.set('refresh.json',{old:true});loaded.set('unselected.json',{old:true})");
    await evaluate('refresh()');
    assert.equal(evaluate("loaded.get('refresh.json').comparison.rows[0].overall.accuracy_percent"),11);
    assert.equal(evaluate("loaded.has('unselected.json')"),false);
    evaluate("loaded.delete('refresh.json');delete comparisonReports['refresh.json']");delayOld=true;
    const old=evaluate("loadRun('refresh.json')");await tick();
    fresh={comparison:{rows:[{module:'vector_store',overall:{...overall,accuracy_percent:22},categories:{}}]}};
    await evaluate('refresh()');
    finishOld({ok:true,json:async()=>({report:{old:true}})});await old;
    assert.equal(evaluate("loaded.get('refresh.json').comparison.rows[0].overall.accuracy_percent"),22,'An old request cannot overwrite refreshed content');
    refreshFail=true;
    await assert.rejects(evaluate('refresh()'),/could not be refreshed/);
    assert.equal(evaluate("selected.has('refresh.json')"),true);
    assert.equal(evaluate("loaded.has('refresh.json')"),false,'Failed reload never displays stale metrics');
    console.log('Comparison UI: charts, tables, library actions, fresh content, failed reloads, and stale-response protection passed.');
})().catch(error=>{console.error(error);process.exitCode=1;});
