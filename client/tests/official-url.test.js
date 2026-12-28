import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {officialUrl} from '../src/officialUrl.js';

test('All published excerpt links retain their official PDF and physical page',()=>{
  const data=JSON.parse(readFileSync(new URL('../../server/ingestion/publications.json',import.meta.url),'utf8'));
  for(const doc of Object.values(data)){
    for(const {page} of doc.excerpts){
      const link=doc.url+'#page='+page;
      assert.equal(officialUrl(link),link);
    }
  }
});

test('Unexpected hosts, credentials, protocols and alternate ports are rejected',()=>{
  for(const value of [null,'http://aphc.gov.in/a','https://other.aphc.gov.in/test','https://aphc.gov.in.evil.example',
    'https://login@aphc.gov.in','https://aphc.gov.in:8081','javascript:alert(1)']){
    assert.equal(officialUrl(value),null);
  }
});
