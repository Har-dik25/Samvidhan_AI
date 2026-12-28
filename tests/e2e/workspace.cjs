// Run from the project root with the API dependencies, client packages and Playwright installed.
const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

async function waitFor(url, child) {
  for (let attempt = 0; attempt < 80; attempt++) {
    if (child.exitCode !== null) throw new Error('Service exited before startup');
    try { if ((await fetch(url)).ok) return; } catch { /* service still starting */ }
    await new Promise(resolve => setTimeout(resolve, 250));
  }
  throw new Error('Service startup timed out');
}

async function main() {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), 'samvidhan-browser-'));
  const apiUrl = 'http://127.0.0.1:18171';
  const uiUrl = 'http://127.0.0.1:18172';
  const processes = [];
  let browser;
  try {
    const register = path.join(dir, 'register.json');
    const fixture = 'The fixture register contains amber entries.';
    await fs.writeFile(path.join(dir, 'fixture.txt'), fixture);
    await fs.writeFile(register, JSON.stringify({schema_version:1,documents:[{
      path:'fixture.txt',act_id:'fixture',title:'Fixture Register',document_type:'statute',jurisdiction:'India',
      category:'fixture',review_status:'approved',reviewer_id:'test',reviewed_at:'2000-01-01',
      publisher:'Test publisher',access_terms:'Synthetic fixture',retrieved_at:'2000-01-01',
      effective_from:'2000-01-01',source_url:'https://www.indiacode.nic.in/test-fixture',
      sha256:require('node:crypto').createHash('sha256').update(fixture).digest('hex'),
      spans:[{section:'Section 1',locator:'Fixture page 1',start:0,end:fixture.length}]
    }]}));
    const backend = spawn(process.env.TEST_PYTHON || 'python', [
      '-m', 'uvicorn', 'api:app', '--app-dir', 'server', '--host', '127.0.0.1',
      '--port', '18171', '--no-access-log'
    ], {windowsHide: true, stdio:'inherit', env: {...process.env, INDEX_PATH: dir, LOG_PATH: dir,
      DATASET_PATH: dir, AUTH_DB_PATH: path.join(dir,'users.db'), SOURCE_REGISTER_PATH: register, SESSION_COOKIE_SECURE:'false',
      CORS_ORIGINS: uiUrl}});
    processes.push(backend);
    await waitFor(apiUrl + '/health/live', backend);
    const ui = spawn(process.execPath, ['node_modules/vite/bin/vite.js', '--host','127.0.0.1',
      '--port','18172','--strictPort'], {cwd:'client', windowsHide:true, stdio:'inherit',
      env:{...process.env, API_PROXY_TARGET:apiUrl}});
    processes.push(ui);
    await waitFor(uiUrl, ui);
    browser = await chromium.launch({executablePath:process.env.CHROME_PATH, headless:true});
    const context = await browser.newContext();
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    await page.goto(uiUrl);
    await page.getByRole('heading',{name:'Sign in'}).waitFor();
    await checkAccessibility('Sign in');
    await page.setViewportSize({width:360,height:800});
    await page.goto(uiUrl);
    const overflow=await page.evaluate(()=>[...document.querySelectorAll('main *,header *,footer *')].filter(el=>el.getBoundingClientRect().right>innerWidth+1).map(el=>el.tagName+'.'+el.className));
    assert.deepEqual(overflow,[]);
    await page.getByRole('link',{name:'Create an account'}).click();
    await page.getByLabel('Username').fill('browser-fixture');
    await page.getByLabel('Password').fill('fixture-password');
    await page.getByRole('button',{name:'Register',exact:true}).click();
    await page.getByRole('heading',{name:'What can I help you with?'}).waitFor();
    async function checkAccessibility(screen) {
      await page.addScriptTag({path:path.resolve('client/node_modules/axe-core/axe.min.js')});
      const findings=await page.evaluate(async()=> (await window.axe.run(document,{
        runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}
      })).violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)})));
      assert.deepEqual(findings,[],screen+' accessibility findings: '+JSON.stringify(findings));
    }
    await page.getByLabel('Research question').waitFor();
    await page.getByRole('button',{name:'Keyboard shortcuts'}).click();
    await page.getByText('Focus composer').waitFor();
    await page.keyboard.press('Escape');
    await page.getByRole('button',{name:/Answer method ·/}).click();
    await page.getByRole('dialog').getByText('Source notes only').waitFor();
    await page.keyboard.press('Escape');
    await page.getByLabel('Research question').fill('/sea');
    await page.getByLabel('Research question').press('Enter');
    await page.getByRole('dialog').getByLabel('Search chats').waitFor();
    await page.keyboard.press('Escape');
    assert.equal(await page.getByLabel('Research question').inputValue(),'');
    await page.getByRole('button',{name:'More ideas'}).click();
    await page.getByRole('button',{name:'Consumer complaint deadline'}).waitFor();
    await page.getByRole('button',{name:'More ideas'}).click();
    await page.getByRole('button',{name:'Compare TPA 122 and 123'}).waitFor();
    await page.getByRole('button',{name:'More ideas'}).click();
    await page.getByRole('button',{name:'Explain Article 21'}).click();
    assert.equal(await page.getByLabel('Research question').inputValue(),'Explain Article 21');
    await page.getByRole('button',{name:'Tools',exact:true}).click();
    await page.getByLabel('Answer style').selectOption('student');
    await page.getByRole('button',{name:'Tools',exact:true}).click();
    await page.getByRole('button',{name:'Chat history'}).click();
    await page.getByRole('dialog').getByLabel('Search chats').fill('fixture');
    await page.getByRole('dialog').getByLabel('Search chats').fill('');
    await page.keyboard.press('Escape');
    await page.getByLabel('Research question').fill('');
    for(const width of [360,768,1024,1440]){
      await page.setViewportSize({width,height:900});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth),'chat overflow '+width);
      if(process.env.CHAT_PREVIEW && [360,1440].includes(width)) await page.screenshot({path:'logs/chat-'+width+'.png'});
    }
    await page.getByRole('dialog').waitFor({state:'hidden'});
    await page.getByRole('heading',{name:'What can I help you with?'}).click();
    await checkAccessibility('Assistant');
    await page.getByRole('button',{name:'Use dark mode'}).click();
    await checkAccessibility('Dark chat');
    await page.getByRole('button',{name:'Use light mode'}).click();
    await page.getByRole('button',{name:'Chat commands',exact:true}).click();
    await page.getByRole('group',{name:'Chat commands'}).waitFor();
    await page.getByLabel('Research question').press('Escape');
    await page.getByRole('button',{name:'Open private document reader'}).click();
    await page.getByLabel('Choose a document').waitFor();
    await page.getByText('Read a private document',{exact:true}).click();
    await page.getByRole('button',{name:'Temporary chat'}).click();
    await page.getByLabel('Research question').fill('Show section 1 of Fixture Register');
    await page.getByRole('button',{name:'Send question'}).click();
    await page.getByRole('button',{name:'Read citation 1'}).waitFor();
    assert.equal(await page.evaluate(async()=> (await (await fetch('/api/chats')).json()).chats.length),0);
    await page.reload();
    await page.getByRole('heading',{name:'What can I help you with?'}).waitFor();
    assert.equal(await page.getByRole('button',{name:'Read citation 1'}).count(),0);
    await page.keyboard.press('Control+k');
    await page.getByRole('dialog').getByLabel('Search chats').waitFor();
    await page.keyboard.press('Escape');
    for(const path of ['planner','matters','research','library','saved','welcome']){
      await page.goto(uiUrl+'/app/'+path);
      await page.waitForURL('**/app/assistant');
      await page.getByLabel('Research question').waitFor();
    }
    await require('./documents.cjs')(page);
    let release;
    const hold = new Promise(resolve => {release=resolve;});
    const delayed = async route => {await hold; await route.abort().catch(()=>{});};
    await page.route('**/api/stream',delayed);
    const generatedRequests=[];
    page.on('request',r=>{if(r.url().endsWith('/api/stream'))generatedRequests.push(r.method());});
    const started = page.waitForRequest(r=>r.url().endsWith('/api/stream'));
    await page.getByLabel('Research question').fill('Discard this pending test question');
    await page.getByRole('button',{name:'Send question',exact:true}).click();
    await started;
    await page.locator('.live-progress [role=status]').waitFor();
    await page.emulateMedia({reducedMotion:'reduce'});
    assert.equal(await page.locator('.pulse-dots i').first().evaluate(n=>getComputedStyle(n).animationName),'none');
    await page.emulateMedia({reducedMotion:'no-preference'});

    await page.getByRole('button',{name:'Stop generating'}).click();
    release();
    await page.unroute('**/api/stream',delayed);
    await page.getByRole('button',{name:'Send question'}).waitFor();
    await page.getByText('Research stopped. Your question is ready to retry.').waitFor();
    assert.deepEqual(generatedRequests,['POST']);
    assert.equal(await page.getByLabel('Research question').inputValue(),'Discard this pending test question');
    assert.equal(await page.evaluate(async()=> (await (await fetch('/api/chats')).json()).chats.length),0);
    // A new, unsaved conversation reuses the URL. Wait for React Router to
    // replace the old composer before checking the next draft.
    const previousComposer=await page.getByLabel('Research question').elementHandle();
    await page.getByRole('link',{name:'New chat',exact:true}).click();
    await previousComposer.waitForElementState('hidden',{timeout:10000});
    assert.equal(await page.getByLabel('Research question').inputValue(),'');
    await page.getByLabel('Research question').fill('Show section 1 of Fixture Register');
    await page.getByRole('button',{name:'Send question',exact:true}).click();
    await page.waitForURL('**/app/assistant/*');
    await page.getByRole('button',{name:'Read citation 1',exact:true}).click();
    await page.getByRole('complementary').filter({has:page.getByRole('heading',{name:'Evidence dossier'})}).getByText(fixture,{exact:true}).waitFor();
    await page.reload();
    await page.getByRole('button',{name:'Read citation 1',exact:true}).waitFor();
    await page.getByText('Chat actions',{exact:true}).click();
    await page.getByRole('button',{name:'Pin chat',exact:true}).click();
    await page.getByRole('button',{name:'Unpin chat',exact:true}).waitFor();
    await page.getByRole('button',{name:'Chat history'}).click();
    await page.getByRole('dialog').getByLabel('Search chats').fill('amber');
    await page.getByRole('dialog').getByRole('button',{name:/^(Pinned )?Show section 1/}).waitFor();
    await page.getByRole('dialog').getByLabel('Search chats').fill('');
    await page.keyboard.press('Escape');
    await page.locator('#rail-history').getByRole('button',{name:/Options for Show section 1/}).click();
    await page.getByRole('dialog').getByRole('button',{name:'Rename'}).click();
    await page.getByLabel('New chat title').fill('Show section 1 revised');
    await page.getByRole('button',{name:'Save name'}).click();
    await page.getByRole('heading',{name:'Show section 1 revised',exact:true}).waitFor();
    await page.getByRole('button',{name:'Helpful',exact:true}).click();
    await page.getByRole('button',{name:'Helpful',exact:true,pressed:true}).waitFor();
    await page.getByRole('button',{name:'Find in chat',exact:true}).click();
    await page.getByLabel('Find message').fill('amber');
    await page.locator('article[data-match=true]').getByText(/amber/).first().waitFor();
    await page.getByRole('button',{name:'Close search'}).click();
    await page.getByRole('button',{name:'Bookmark answer'}).click();
    await page.getByRole('button',{name:'Bookmarked answers'}).click();
    await page.getByRole('dialog').getByRole('button',{name:/^(Pinned )?Show section 1/}).click();
    await page.getByRole('button',{name:'Remove bookmark'}).waitFor();
    const originalChat=page.url();
    await page.getByLabel('Research question').fill('Unsent private draft');
    await page.getByRole('link',{name:'New chat',exact:true}).click();
    await page.getByRole('heading',{name:'What can I help you with?'}).waitFor();
    assert.equal(await page.getByLabel('Research question').inputValue(),'');
    await page.locator('#rail-history').getByRole('button',{name:/^(Pinned )?Show section 1/}).click();
    await page.getByText('Unsent draft restored from this tab.').waitFor();
    assert.equal(await page.getByLabel('Research question').inputValue(),'Unsent private draft');
    await page.getByLabel('Research question').fill('');
    await page.getByRole('button',{name:'Branch from here'}).click();
    await page.waitForURL(url=>url.href!==originalChat);
    await page.getByRole('heading',{name:/Branch ·/}).waitFor();
    await page.getByRole('button',{name:'Read citation 1',exact:true}).waitFor();
    await page.getByRole('button',{name:'Ask again'}).click();
    await page.getByRole('button',{name:'Compare versions'}).waitFor();
    for(const width of [320,360,768,1440]){
      await page.setViewportSize({width,height:820});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Conversation overflow at '+width);
      if(process.env.CHAT_PREVIEW&&[360,1440].includes(width))await page.screenshot({path:'logs/turns-'+width+'.png'});
    }
    await checkAccessibility('Conversation');
    await page.getByRole('button',{name:'Compare versions'}).click();
    await page.getByRole('heading',{name:'Earlier answer'}).waitFor();
    await page.getByRole('button',{name:'Go to later answer'}).click();
    await page.getByRole('button',{name:'Jump to question'}).click();
    await page.getByRole('dialog').getByRole('button',{name:/^(Pinned )?Show section 1/}).first().click();
    await page.getByRole('dialog').waitFor({state:'hidden'});
    await page.goto(originalChat);
    await page.getByRole('button',{name:'Remove bookmark'}).waitFor();
    assert.equal(await page.getByRole('button',{name:'Compare versions'}).count(),0);
    await page.getByRole('button',{name:'Helpful',exact:true,pressed:true}).waitFor();
    await page.getByText('Chat actions',{exact:true}).click();
    await page.getByRole('button',{name:'Unpin chat',exact:true}).click();
    await page.getByRole('button',{name:'Pin chat',exact:true}).waitFor();
    await page.getByRole('button',{name:'Print or save a PDF'}).click();
    await page.getByLabel('Include',{exact:true}).selectOption('saved');
    await page.emulateMedia({media:'print'});
    assert.equal(await page.locator('.print-memo').isVisible(),true);
    assert.equal(await page.locator('.rail').isVisible(),false);
    assert.match(await page.locator('.print-memo').textContent(),/Fixture Register/);
    assert.ok((await page.pdf({format:'A4'})).length>1000);
    await page.emulateMedia({media:'screen'});
    await page.getByRole('button',{name:'Close dialog'}).click();
    const download = page.waitForEvent('download');
    await page.getByRole('button',{name:'Download chat'}).click();
    const memo = await download;
    assert.match(await fs.readFile(await memo.path(), 'utf8'), /Fixture Register/);
    await page.goto(uiUrl+'/app/settings/preferences');
    await page.getByLabel('Theme',{exact:true}).selectOption('dark');
    assert.equal(await page.locator('.shell').getAttribute('data-theme'),'dark');
    await checkAccessibility('Dark settings');
    await page.setViewportSize({width:360,height:800});
    await page.getByRole('button',{name:'Open navigation'}).click();
    await page.keyboard.press('Escape');
    assert.equal(await page.getByRole('button',{name:'Open navigation'}).evaluate(el=>document.activeElement===el),true);
    await page.goto(uiUrl+'/app/settings/sessions');
    await page.getByText('This session',{exact:true}).waitFor();
    const secondTab=await page.context().newPage();
    await secondTab.goto(uiUrl+'/app');
    await secondTab.getByRole('heading',{name:'What can I help you with?'}).waitFor();
    await page.getByRole('button',{name:'Sign out'}).click();
    await secondTab.getByRole('heading',{name:'Sign in'}).waitFor();
    await page.getByRole('heading',{name:'Sign in'}).waitFor();
    assert.equal(await page.evaluate(async () => (await fetch('/api/auth/me')).status), 401);
    assert.deepEqual(await page.evaluate(()=>Object.keys(localStorage)), ['samvidhan.theme']);
    console.log('Passed browser registration, chat-only navigation, research, reload, export and logout.');
  } finally {
    await browser?.close();
    for (const child of processes.reverse()) {
      if (child.exitCode === null && child.pid) {
        const closed = once(child,'exit');
        child.kill();
        await closed;
      }
    }
  }
}
main().catch(err => {console.error(err); process.exitCode = 1;});
