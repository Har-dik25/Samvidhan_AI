const assert = require('node:assert/strict');
const {zipSync, strToU8} = require('../../client/node_modules/fflate');

module.exports = async function checkDocuments(page) {
  const requests=[];
  const record = r => requests.push(r);
  page.on('request',record);
  const reader = page.getByText('Read a private document',{exact:true});
  await reader.click();
  const upload = page.getByLabel('Choose a document');
  async function check(name,buffer,text) {
    await upload.setInputFiles({name,mimeType:'application/octet-stream',buffer});
    await page.locator('blockquote').filter({hasText:text}).first().waitFor({timeout:30000});
    await page.getByRole('button',{name:'Clear document'}).click();
    assert.equal(await page.locator('blockquote').filter({hasText:text}).count(),0);
  }
  await check('sample.txt',Buffer.from('private entry\norange paper'),'orange paper');
  await check('sample.docx',Buffer.from(zipSync({'word/document.xml':strToU8(
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>confidential sample</w:t></w:r></w:p></w:body></w:document>')})),'confidential sample');
  // Generate a fixed document independently of the current screen and print layout.
  const fixture = await page.context().newPage();
  try {
    await fixture.setContent('<main><h1>Document review</h1><p>Private sample with amber paper</p></main>');
    const pdf = await fixture.pdf({format:'A4'});
    await check('sample.pdf',pdf,/private sample with amber paper/i);
  } finally {await fixture.close();}
  const png = await page.evaluate(()=>{
    const c=document.createElement('canvas'); c.width=550;c.height=110;
    const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,550,110);
    ctx.fillStyle='black';ctx.font='48px Arial';ctx.fillText('Document sample',20,70);
    return c.toDataURL().split(',')[1];
  });
  await check('scan.png',Buffer.from(png,'base64'),/sample/i);
  await upload.setInputFiles({name:'bad.exe',mimeType:'application/octet-stream',buffer:Buffer.from('invalid')});
  await page.getByText('Unsupported file format.').waitFor();
  page.off('request',record);
  assert.equal(requests.some(r=>r.method()==='POST' && r.url().includes('/assistant/document')),false);
  await reader.click();
  console.log('Passed private text, DOCX, PDF, scanned image OCR and unsupported file checks.');
};
