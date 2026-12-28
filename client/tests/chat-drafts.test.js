import test from 'node:test';
import assert from 'node:assert/strict';
import {createChatDrafts} from '../src/features/chatDrafts.js';

test('Drafts are isolated by shell, conversation and scope, and expire',()=>{
  let now=0;
  const a=createChatDrafts(()=>now);
  const chat={id:'one',matter_id:'private'};
  a.save(chat,'unsent');
  assert.equal(a.read(chat),'unsent');
  assert.equal(createChatDrafts().read(chat),'');
  assert.equal(a.read({...chat,id:'two'}),'');
  assert.equal(a.read({...chat,matter_id:null}),'');
  now=900000;
  assert.equal(a.read(chat),'');
});
test('Empty, archived and cleared drafts cannot be restored',()=>{
  const drafts=createChatDrafts();
  const chat={id:'one'};
  for(const action of [()=>drafts.save(chat,' '),()=>drafts.save({...chat,archived:true},'question'),()=>drafts.clear()]){
    drafts.save(chat,'draft');
    action();
    assert.equal(drafts.read(chat),'');
  }
});
