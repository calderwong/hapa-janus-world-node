const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createJanusSession } = require('../web/janus-session.js');

const start = '/ui/session';
const write = '/ui/world/commands';
const read = '/ui/world/events';
const draft = { type: 'test.command' };
const expired = () => Response.json({
    detail: { code: 'janus_session_required', phase: 'pre_dispatch' }
}, { status: 401 });

function simulate(...outcomes) {
    const calls = [];
    const request = createJanusSession(async (path, options) => {
        calls.push({ path, options });
        const result = outcomes.shift();
        if (result instanceof Error) throw result;
        if (typeof result === 'number') return new Response(null, { status: result });
        assert.ok(result, 'unexpected extra request');
        return result;
    });
    return { calls, request };
}

test('starts once, coalesces simultaneous expiry and retries each rejected request once', async () => {
    const { calls, request } = simulate(204, expired(), expired(), 204, 200, 200);
    const responses = await Promise.all([request(write, draft), request(read)]);
    assert.deepEqual(responses.map(r => r.status), [200, 200]);
    assert.equal(calls[0].path, start);
    for (const path of [start, read, write]) {
        assert.equal(calls.filter(c => c.path === path).length, 2);
    }
    for (const { path, options } of calls) {
        assert.equal(options.mode, 'same-origin');
        assert.equal(options.credentials, 'same-origin');
        assert.equal(options.redirect, 'error');
        assert.equal(options.headers['X-Hapa-UI-Intent'], 'janus-bridge');
        assert.equal(options.headers.Authorization, undefined);
        assert.equal(options.method, path === read ? 'GET' : 'POST');
        assert.equal(options.body, path === write ? JSON.stringify(draft) : undefined);
    }
});

test('no replay after untyped 401, wrong phase, policy rejection, server or transport failure', async () => {
    for (const failure of [401, 403, 500, 503, Response.json({
        detail: { code: 'janus_session_required', phase: 'unknown' }
    }, { status: 401 }), new Error('timeout')]) {
        const { calls, request } = simulate(204, failure);
        if (failure instanceof Error) await assert.rejects(request(write, draft), /timeout/);
        else assert.equal((await request(write, draft)).ok, false);
        assert.deepEqual(calls.map(c => c.path), [start, write]);
    }
});

test('stop after a second rejection or failed session establishment', async () => {
    const twice = simulate(204, expired(), 204, expired());
    assert.equal((await twice.request(write, draft)).status, 401);
    assert.deepEqual(twice.calls.map(c => c.path), [start, write, start, write]);
    const denied = simulate(403);
    await assert.rejects(denied.request(write, draft), /session unavailable/);
    assert.deepEqual(denied.calls.map(c => c.path), [start]);
});

test('the bridge connects read-only, stops its timers and never repeats an uncertain snapshot', async () => {
    const fs = require('node:fs');
    const vm = require('node:vm');
    const timers = new Set();
    const paths = [];
    const element = () => ({ value: '', style: {}, replaceChildren() {}, appendChild() {} });
    const html = fs.readFileSync('web/index.html', 'utf8');
    const nodes = Object.fromEntries([...html.matchAll(/ id="([^"]+)"/g)].map(m => [m[1], element()]));
    const context = vm.createContext({
        window: { location: { origin: 'http://127.0.0.1:8741' } },
        localStorage: { removeItem(key) { assert.equal(key, 'hapa_janus_world_dev_token_v1'); } },
        document: { getElementById: id => nodes[id], createElement: element },
        setTimeout(fn) { timers.add(fn); return fn; },
        clearTimeout(fn) { timers.delete(fn); },
        AbortController,
        fetch: async path => {
            paths.push(path);
            if (path === '/ui/session') return new Response(null, { status: 204 });
            if (path === '/ui/world/node-snapshots') throw new Error('timeout');
            return Response.json({ service: 'hapa-janus-world-node', ok: true, events: [] });
        },
    });
    for (const file of ['web/janus-session.js', 'web/bridge.js']) {
        vm.runInContext(fs.readFileSync(file, 'utf8'), context);
    }
    await new Promise(resolve => setImmediate(resolve));
    assert.deepEqual(paths, [
        '/ui/session', '/ui/capabilities', '/health', '/ui/world/state', '/ui/world/events?since=0&limit=200'
    ]);
    assert.equal(timers.size, 3);
    nodes.snapNodeId.value = 'fixture';
    await Promise.all([nodes.btnSendSnap.onclick(), nodes.btnSendSnap.onclick()]);
    assert.equal(paths.filter(p => p === '/ui/world/node-snapshots').length, 1);
    assert.match(nodes.snapRes.textContent, /unconfirmed/);
    assert.equal(timers.size, 0);
    await nodes.btnConnect.onclick();
    assert.equal(timers.size, 3);
    nodes.btnDisconnect.onclick();
    assert.equal(timers.size, 0);
    assert.equal(nodes.btnSendCmd.disabled, true);
});
