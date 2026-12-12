// The browser carries the HttpOnly cookie. No response body carries a credential.
function createJanusSession(request = fetch, signal) {
    let pending;
    let generation = 0;

    function send(path, payload) {
        const options = {
            signal,
            mode: 'same-origin',
            credentials: 'same-origin',
            cache: 'no-store',
            redirect: 'error',
            method: path === '/ui/session' || payload !== undefined ? 'POST' : 'GET',
            headers: { 'X-Hapa-UI-Intent': 'janus-bridge' },
        };
        if (payload !== undefined) {
            options.headers['Content-Type'] = 'application/json';
            options.body = payload;
        }
        return request(path, options);
    }

    function establish() {
        if (!pending) {
            pending = send('/ui/session').then(response => {
                if (response.status !== 204) throw new Error('Local session unavailable');
                generation++;
            }).finally(() => { pending = undefined; });
        }
        return pending;
    }

    return async function janusRequest(path, data) {
        if (!generation || pending) await establish();
        const started = generation;
        const payload = data === undefined ? undefined : JSON.stringify(data);
        const response = await send(path, payload);
        if (response.status !== 401) return response;
        const problem = await response.clone().json().catch(() => null);
        if (problem?.detail?.code !== 'janus_session_required' ||
            problem.detail.phase !== 'pre_dispatch') return response;
        // One replay only. Another request may have finished renewal in the meantime.
        if (started === generation) await establish();
        return send(path, payload);
    };
}

if (typeof module !== 'undefined') module.exports = { createJanusSession };
