/* Real Chromium: saved-report navigation, matching setups, and repeat choice. */
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const python=process.env.PYTHON||(process.platform==='win32'?path.join(root,'venv/Scripts/python.exe'):'python3');
const chromeBin=process.env.CHROME_BIN||(process.platform==='win32'?'C:/Program Files/Google/Chrome/Application/chrome.exe':'google-chrome');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'kai3-run-identity-'));
const artifacts=process.env.BROWSER_ARTIFACT_DIR;
if(artifacts)fs.mkdirSync(artifacts,{recursive:true});
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let server,chrome,ws,serial=0;
const pending=new Map(),errors=[];
function endpoint(child,pattern){return new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(new Error('Startup timed out')),30000);
    child.once('error',reject);child.once('exit',code=>reject(new Error('Exited: '+code)));
    for(const stream of [child.stdout,child.stderr])stream.on('data',data=>{const match=data.toString().match(pattern);if(match){clearTimeout(timer);resolve(match[1]);}});
});}
function call(method,params={},sessionId){return new Promise((resolve,reject)=>{
    const id=++serial,timer=setTimeout(()=>{pending.delete(id);reject(new Error('CDP timed out: '+method));},10000);
    pending.set(id,{resolve:value=>{clearTimeout(timer);resolve(value);},reject});
    ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));
});}
(async()=>{
    server=spawn(python,['tests/fixtures/run_identity_browser.py'],{cwd:root,windowsHide:true,stdio:['ignore','pipe','pipe']});
    const port=await endpoint(server,/PREVIEW_PORT=(\d+)/);
    chrome=spawn(chromeBin,['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile],{windowsHide:true,stdio:['ignore','pipe','pipe']});
    const address=await endpoint(chrome,/DevTools listening on (ws:\/\/[^\s]+)/);
    ws=new WebSocket(address);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
    ws.onmessage=event=>{const data=JSON.parse(event.data);if(data.method==='Runtime.exceptionThrown')errors.push(data.params.exceptionDetails.text);if(data.id&&pending.has(data.id)){const request=pending.get(data.id);pending.delete(data.id);data.error?request.reject(new Error(data.error.message)):request.resolve(data.result);}};
    const {targetId}=await call('Target.createTarget',{url:'about:blank'});
    const {sessionId}=await call('Target.attachToTarget',{targetId,flatten:true});
    await call('Runtime.enable',{},sessionId);await call('Page.enable',{},sessionId);
    const evaluate=async expression=>{const result=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},sessionId);assert(!result.exceptionDetails,JSON.stringify(result.exceptionDetails));return result.result.value;};
    const until=async expression=>{for(let i=0;i<150;i++){if(await evaluate(expression))return;await delay(50);}console.error(await evaluate(`({url:location.href,frame:document.querySelector('iframe')?.contentDocument?.body.innerText,status:document.querySelector('#benchmarkStatus')?.textContent})`),errors);throw new Error('Not ready: '+expression);};
    const navigate=async route=>{await call('Page.navigate',{url:`http://127.0.0.1:${port}${route}`},sessionId);await until("document.readyState==='complete'");};
    for(const [width,height]of [[1440,950],[390,844]]){
        await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false},sessionId);
        const inspectPage=async name=>{
            assert.equal(await evaluate('document.scrollingElement.scrollWidth<=innerWidth'),true,name+': no page overflow');
            if(name!=='home')assert.deepEqual(await evaluate("[...document.querySelectorAll('.workspace-nav-item')].map(link=>link.querySelector('span:not([aria-hidden])').textContent.trim())"),['Chat','LOCOMO','LongMemEval','Compare Runs']);
            if(artifacts){await delay(600);const shot=await call('Page.captureScreenshot',{format:'png'},sessionId);fs.writeFileSync(path.join(artifacts,`site-${name}-${width}.png`),Buffer.from(shot.data,'base64'));}
        };
        await navigate('/');
        assert.deepEqual(await evaluate("[...document.querySelectorAll('.workspace-card')].map(link=>link.getAttribute('href'))"),['/chat','/benchmark','/longmemeval','/compare']);
        await inspectPage('home');
        await navigate('/chat');await until("document.querySelectorAll('#memoryChoices button').length===15");
        assert.equal(await evaluate("document.querySelectorAll('#memoryChoices .architecture-family').length"),4);
        await inspectPage('chat');
        await evaluate("document.querySelector('#memoryChoices [data-module=beta]').click()");
        assert.equal(await evaluate("document.getElementById('userInput').disabled"),false);
        assert.equal(await evaluate("document.getElementById('chatWindowSize').value"),'10');
        if(width>720){
            await evaluate("document.getElementById('collapseSidebar').click()");
            assert.equal(await evaluate("getComputedStyle(document.querySelector('.workspace-nav-item > span[aria-hidden]')).display==='none'"),false,'Collapsed links keep their icons');
            await evaluate("document.getElementById('collapseSidebar').click()");
        }
        await navigate('/longmemeval');await until("document.getElementById('dataset').value==='s_cleaned'&&!document.getElementById('start').disabled");
        await inspectPage('longmemeval');
        assert.equal(await evaluate("document.getElementById('scope').value"),'baseline50');
        await evaluate("document.querySelector('[name=longmemModule][value=full_context]').click()");
        assert.equal(await evaluate("document.getElementById('memorySettings').hidden"),true);
        await evaluate("document.getElementById('toggleAdvanced').click()");
        assert.equal(await evaluate("document.getElementById('advancedSettings').hidden"),false);
        await navigate('/benchmark');await until('previewDataset?.length===1');
        assert.equal(await evaluate("document.querySelectorAll('[name=benchmarkModule]:checked').length"),1);
        assert.equal(await evaluate("document.querySelector('[name=benchmarkModule]:checked').value"),'sliding_window');
        await inspectPage('locomo');
        assert.equal(await evaluate("document.querySelector('.result-tools').open"),false);
        await evaluate("document.querySelector('.result-tools summary').click()");
        assert.equal(await evaluate("document.querySelector('.result-tools').open"),true);
        assert.equal(await evaluate("document.getElementById('resultsFile').type"),'file');
        await navigate('/compare');await until("document.querySelectorAll('#sidebarResults button').length===2&&Object.keys(resultIdentities).length===2&&!busy");
        await evaluate("document.getElementById('selectVisible').click()");
        await until('selected.size===2&&!busy');
        assert.equal(await evaluate("[...loaded.values()].every(report=>!('cases' in report)&&!('recording' in report)&&!('memories' in report))"),true,'Charts keep only compact summaries');
        assert.equal(await evaluate("performance.getEntriesByType('resource').some(item=>item.name.includes('/api/results/file')||item.name.includes('/benchmark?result='))"),false,'No full report requests before opening the sidebar report');
        await evaluate("(()=>{const row=loaded.get(filenames[0]).comparison.rows[0];row.overall.mean_question_tokens=null;row.overall.token_usage={known_recorded_tokens:716531,question_count:100,missing_request_count:12,missing_failed_request_count:12};document.getElementById('chartX').value='tokens';document.getElementById('chartY').value='accuracy';render();})()");
        assert.match(await evaluate("document.querySelector('.chart-unavailable').textContent"),/12 requests have no recorded token usage/);
        await evaluate("document.getElementById('plotRecordedTokens').click()");
        assert.equal(await evaluate("document.getElementById('chartX').value"),'recordedTokens');
        assert.equal(await evaluate("document.querySelectorAll('.chart-point[data-token-coverage=lower-bound]').length"),1);
        assert.equal(await evaluate("document.querySelectorAll('.chart .chart-dot').length"),2,'Both complete and partial runs can be plotted');
        await evaluate("document.querySelector('.chart-point[data-token-coverage=lower-bound]').focus()");
        assert.match(await evaluate("document.getElementById('chartTooltip').textContent"),/Incomplete: recorded lower bound/);
        assert.equal(await evaluate('document.scrollingElement.scrollWidth<=innerWidth'),true,'Recorded token axis has no horizontal overflow');
        await evaluate("refresh().then(()=>{document.getElementById('chartX').value='tokens';render();})");
        await evaluate("document.getElementById('clearSelection').click()");
        assert.equal(await evaluate("matchingSavedRuns(filenames[0]).length>=1"),true,'Compare results match saved LOCOMO runs');
        assert.equal(await evaluate("document.querySelectorAll('#sidebarResults .saved-run-matches a').length>=2"),true,'Cross-workspace links appear in the sidebar');
        await inspectPage('compare');
        await evaluate("localStorage.setItem('kai3-benchmark-run','preserve-me')");
        if(width<720)await evaluate("document.getElementById('openSidebarCompare').click()");
        await evaluate("document.querySelector('#sidebarResults button').click()");
        await until("document.getElementById('resultReportFrame').contentDocument?.getElementById('benchmarkReport')?.hidden===false");
        assert.equal(await evaluate("localStorage.getItem('kai3-benchmark-run')"),'preserve-me');
        assert.equal(await evaluate('selected.size'),0);
        assert.equal(await evaluate("document.querySelector('main').inert"),false,'Mobile drawer leaves content interactive');
        assert.match(await evaluate("document.getElementById('resultReportIdentity').textContent"),/fixture-run-1/);
        assert.match(await evaluate("document.getElementById('resultReportMatches').textContent"),/Same setup/);
        assert.equal(await evaluate("getComputedStyle(document.getElementById('resultReportFrame').contentDocument.querySelector('.sidebar')).display"),'none');
        assert.equal(await evaluate("document.getElementById('resultReportFrame').contentDocument.querySelectorAll('.question-item').length"),1);
        assert.equal(await evaluate("document.scrollingElement.scrollWidth<=innerWidth"),true,'No page overflow');
        if(artifacts){const shot=await call('Page.captureScreenshot',{format:'png'},sessionId);fs.writeFileSync(path.join(artifacts,`compare-report-${width}.png`),Buffer.from(shot.data,'base64'));}
        await evaluate("document.querySelector('#resultReportMatches button').click()");
        await until("document.getElementById('resultReportFrame').contentDocument?.getElementById('reportSubtitle')?.textContent.includes('fixture-run-2')");
        // Return to setup without restoring the deliberately absent saved job.
        await evaluate("document.getElementById('closeResultReport').click();localStorage.removeItem('kai3-benchmark-run')");
        const linkedFile=await evaluate('filenames[0]');
        await navigate('/compare?result='+encodeURIComponent(linkedFile));
        await until("!document.getElementById('resultReportSection').hidden&&document.getElementById('resultReportFrame').contentDocument?.getElementById('benchmarkReport')?.hidden===false&&!busy");
        await navigate('/benchmark');await until("previewDataset?.length===1&&document.querySelectorAll('#savedRuns .saved-run').length>=2");
        await until("document.querySelectorAll('#savedRuns .saved-run-matches a').length>=2");
        assert.match(await evaluate("document.getElementById('savedRuns').textContent"),/matching result/);
        assert.match(await evaluate("document.querySelector('#savedRuns .saved-run-matches a').getAttribute('href')"),/^\/compare\?result=/);
        await evaluate("document.querySelector('[name=benchmarkModule][value=full_context]').click();document.getElementById('benchmarkForm').requestSubmit()");
        await until("document.getElementById('sameSetupDialog').open");
        assert.equal(await evaluate("(async()=>(await (await fetch('/fixture-state')).json()).starts.length)()"),width===1440?0:1);
        if(artifacts){const shot=await call('Page.captureScreenshot',{format:'png'},sessionId);fs.writeFileSync(path.join(artifacts,`same-setup-${width}.png`),Buffer.from(shot.data,'base64'));}
        await evaluate("document.querySelector('#sameSetupDialog button[value=cancel]').click()");
        await until('benchmarkSubmitBusy===false');
        assert.equal(await evaluate("document.getElementById('benchmarkSetup').hidden"),false);
        await evaluate("document.getElementById('benchmarkForm').requestSubmit()");
        await until("document.getElementById('sameSetupDialog').open");
        await evaluate("document.querySelector('#sameSetupDialog button[value=repeat]').click()");
        await until(`(async()=>!benchmarkSubmitBusy&&(await (await fetch('/fixture-state')).json()).starts.length===${width===1440?1:2})()`);
    }
    assert.deepEqual(errors,[]);
    console.log('Desktop/mobile report viewer, source identities, setup warnings, cancel/repeat, and preserved storage passed.');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(async()=>{try{if(ws)await call('Browser.close');}catch{}ws?.close();chrome?.kill();server?.kill();});
