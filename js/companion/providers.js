// Interchangeable AI providers. Each takes provider-neutral messages
// ([{role: 'system'|'user'|'assistant', content}]) and returns { text, sources }.
// Creature identity, memories and game data never live here, so switching provider
// can't change who the companion is.
//
//  - claude:   Claude through the Bitlink artifact's built-in access (no key needed).
//  - endpoint: any OpenAI-compatible chat endpoint YOU control — a local model (Ollama,
//              LM Studio, llama.cpp server) or your own small server that holds the
//              OpenAI / Gemini / Anthropic key. API keys must never be put in this page.
//  - offline:  scripted, creature-specific dialogue (always available).

const use = (n) => (window.claude?.use ? window.claude.use(n).catch(() => null) : Promise.resolve(null));

export const PROVIDERS = {
  claude: {
    id: 'claude', name: 'Claude', note: 'Built in when Bitlink is opened from its Claude link.',
    _s: null,
    async ready() { this._s ||= await use('sample'); return !!this._s; },
    async canSearch() { try { return !!(await this._s?.limits?.())?.webSearch; } catch { return false; } },
    async reply({ messages, search, onText, signal }) {
      // fold the system text into the first user turn (this API has no system role)
      const sys = messages.filter((m) => m.role === 'system').map((m) => m.content).join('\n\n');
      const conv = messages.filter((m) => m.role !== 'system');
      while (conv.length && conv[0].role !== 'user') conv.shift();
      conv[0] = { role: 'user', content: `${sys}\n\n---\nTrainer: ${conv[0].content}` };
      const r = await this._s(conv, { cache: false, signal, onText: onText && (({ text }) => onText(text)), ...(search ? { webSearch: true } : {}) });
      return { text: r.text || '', sources: (r.sources || []).filter((x) => /^https?:\/\//.test(x.url)) };
    },
  },
  endpoint: {
    id: 'endpoint', name: 'Custom endpoint', note: 'OpenAI-compatible URL: a local model or your own key-holding server.',
    cfg: null,
    async ready() { return !!this.cfg?.url; },
    async canSearch() { return false; },
    async reply({ messages, signal }) {
      const res = await fetch(this.cfg.url.replace(/\/$/, '') + '/chat/completions', {
        method: 'POST', signal, headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: this.cfg.model || 'default', messages, temperature: 0.8 }),
      });
      if (!res.ok) throw Object.assign(new Error('endpoint ' + res.status), { code: 'endpoint_error' });
      const j = await res.json();
      return { text: j.choices?.[0]?.message?.content || '', sources: [] };
    },
  },
  offline: { id: 'offline', name: 'Offline', note: 'Scripted lines from the creature\'s own dialogue pools.', async ready() { return true; }, async canSearch() { return false; } },
};

// Choose a provider from the player's setting: 'auto' | 'claude' | 'endpoint' | 'offline'.
export async function pickProvider(settings = {}) {
  PROVIDERS.endpoint.cfg = settings.aiEndpoint || null;
  const pref = settings.ai || 'auto';
  if (pref === 'offline') return PROVIDERS.offline;
  if (pref === 'endpoint') return (await PROVIDERS.endpoint.ready()) ? PROVIDERS.endpoint : PROVIDERS.offline;
  if (await PROVIDERS.claude.ready()) return PROVIDERS.claude;
  if (pref === 'auto' && (await PROVIDERS.endpoint.ready())) return PROVIDERS.endpoint;
  return PROVIDERS.offline;
}
