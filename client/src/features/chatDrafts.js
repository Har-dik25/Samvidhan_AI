// One instance per signed-in shell. Never persist questions to browser storage.
export function createChatDrafts(now = Date.now) {
  const entries = new Map();
  const key = (chat) => JSON.stringify([chat.matter_id || null, chat.id]);
  function prune() {
    const time = now();
    for (const [id, entry] of entries) {
      if (entry.expires <= time) entries.delete(id);
    }
  }
  return {
    read(chat) {
      prune();
      if (!chat?.id || chat.archived) return '';
      return entries.get(key(chat))?.text || '';
    },
    save(chat, text) {
      if (!chat?.id) return;
      prune();
      const id = key(chat);
      entries.delete(id);
      if (!chat.archived && text.trim()) {
        entries.set(id, {text, expires: now() + 15 * 60 * 1000});
        if (entries.size > 12) entries.delete(entries.keys().next().value);
      }
    },
    clear() { entries.clear(); },
    prune
  };
}
