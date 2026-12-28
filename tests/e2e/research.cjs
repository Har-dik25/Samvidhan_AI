// Exercises the routed React screens while authenticated. All statute text is synthetic.
const assert = require('node:assert/strict');

async function checkResearch(page, uiUrl) {
  const text='The fixture register contains amber entries.';
  const source={source_url:'https://www.indiacode.nic.in/test-fixture'};
    await page.goto(uiUrl + '/app/library');
    await page.getByRole('link', { name: 'Fixture Register', exact: true }).click();
    await page.getByLabel('Find a section or phrase').fill('nonmatching');
    await page.getByText('No provisions match these filters.').waitFor();
    await page.getByLabel('Find a section or phrase').fill('amber');
    await page.getByRole('link', { name: 'Fixture Register · Section 1' }).click();
    await page.getByLabel('Find in passage').fill('amber');
    assert.equal(await page.locator('blockquote mark').textContent(), 'amber');
    assert.equal(await page.getByRole('link', {name:'Open official source'}).getAttribute('href'), source.source_url);
    await page.getByRole('button', { name: 'Save citation', exact: true }).click();
    await page.getByText('Citation saved.').waitFor();
    await page.getByText('Report a source issue', { exact: true }).click();
    await page.getByLabel('Issue type').selectOption('outdated');
    await page.getByRole('button', { name: 'Submit report' }).click();
    await page.getByText('Your correction report was submitted.').waitFor();
    const corrections=await page.evaluate(async()=> (await (await fetch('/api/corrections')).json()).corrections);
    assert.equal(corrections.length,1);
    assert.equal(corrections[0].category, 'outdated');
    await page.goto(uiUrl + '/app/saved');
    await page.getByRole('button', {name:'Remove saved citation Section 1'}).click();
    await page.getByText('Save a passage from the', {exact:false}).waitFor();
    await page.goto(uiUrl + '/app/research');
    await page.getByLabel('Search terms', {exact:true}).fill('amber');
    await page.getByLabel('Act', {exact:true}).selectOption('fixture');
    await page.getByLabel('Applicable date').fill('2001-06-15');
    await page.getByRole('button', {name:'Search',exact:true}).click();
    await page.getByRole('link', {name:'Fixture Register · Section 1'}).waitFor();
    assert.equal(new URL(page.url()).search, '');
    console.log('Passed library, deep-linked passage, bookmark, correction and private filtered search.');

}

module.exports = { checkResearch };
