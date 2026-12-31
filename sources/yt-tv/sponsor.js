// SPDX-License-Identifier: MIT
function install(openSettings) {
    if (location.origin !== 'https://www.youtube.com' || !/^\/tv(?:\/|$)/.test(location.pathname)
        || !document.body) return;
    const names = {sponsor:'Sponsor', selfpromo:'Self-promotion', interaction:'Subscribe reminders',
        intro:'Intro', outro:'Outro', music_offtopic:'Non-music sections'};
    const key = 'soltros.sponsorblock.v1';
    const prefs = {enabled:true, sponsor:true, selfpromo:true, interaction:true,
        intro:false, outro:false, music_offtopic:false};
    try {
        const saved = JSON.parse(localStorage.getItem(key));
        for (const k of Object.keys(prefs)) if (typeof saved?.[k] === 'boolean') prefs[k] = saved[k];
    } catch {}
    const host = document.createElement('div');
    host.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647';
    document.body.append(host);
    const root = host.attachShadow({mode:'closed'});
    function el(tag, parent, label, css='') {
        const node = document.createElement(tag);
        node.textContent = label;
        node.style.cssText = css;
        parent.append(node);
        return node;
    }
    const card = 'background:#191724;color:white;font:600 19px/1.5 sans-serif;border:1px solid #ff5867;'+
        'border-radius:16px;padding:20px 26px;pointer-events:auto;box-shadow:0 8px 35px #0009;cursor:auto';
    const panel = el('dialog', root, '', card+';width:min(390px,75vw)');
    el('div', panel, 'SponsorBlock', 'font-size:26px;margin-bottom:10px');
    const controls = [];
    for (const [k, label] of Object.entries({enabled:'Skip automatically', ...names})) {
        const row = el('label', panel, '', 'display:flex;align-items:center;gap:14px;padding:6px;cursor:pointer');
        const input = el('input', row, '', 'width:22px;height:22px;accent-color:#ff5867');
        input.type = 'checkbox';
        input.checked = prefs[k];
        input.onchange = () => {
            prefs[k] = input.checked;
            try { localStorage.setItem(key, JSON.stringify(prefs)); } catch {}
            if (!prefs.enabled) clear();
        };
        el('span', row, label);
        controls.push(input);
    }
    const button = 'background:#ff5867;color:#161420;font:700 18px sans-serif;border:0;border-radius:9px;padding:9px 18px;cursor:pointer';
    const done = el('button', panel, 'Done', button+';margin-top:14px;width:100%');
    done.onclick = () => panel.close();
    controls.push(done);
    const toast = el('div', root, '', card+';position:absolute;bottom:10%;right:5%;display:none');
    const message = el('span', toast, '', 'margin-right:18px');
    const undoButton = el('button', toast, 'Undo (U)', button);
    let id, segments, undo, timer;
    const ignored = new Set();
    function dismiss() {
        clearTimeout(timer);
        toast.style.display = 'none';
        undo = null;
    }
    function clear() {
        ignored.clear();
        segments = null;
        dismiss();
    }
    function identify() {
        if (!/^\/tv(?:\/|$)/.test(location.pathname)) return null;
        const route = new URL(location.hash.slice(1) || location.href, location.href);
        const v = route.searchParams.get('v');
        return /^[A-Za-z0-9_-]{11}$/.test(v || '') ? v : null;
    }
    function sync() {
        const next = identify();
        if (next !== id) { clear(); id = next; }
    }
    function toggle() {
        if (panel.open) panel.close();
        else { panel.showModal(); controls[0].focus(); }
    }
    undoButton.onclick = () => { sync(); if (undo) undo(); };
    window.addEventListener('keydown', event => {
        if (event.ctrlKey || event.metaKey || event.altKey || event.target?.isContentEditable ||
            /^(INPUT|TEXTAREA)$/.test(event.target?.tagName)) return;
        const k = event.key;
        if (panel.open) {
            const i = controls.indexOf(root.activeElement);
            if (k === 'Escape' || k === 'Backspace') panel.close();
            else if (k === 'ArrowDown' || k === 'ArrowUp')
                controls[(i + (k === 'ArrowDown' ? 1 : -1) + controls.length) % controls.length].focus();
            else if (k === 'Enter') controls[i]?.click();
            else { event.stopImmediatePropagation(); return; }
        } else if (k === 's' || k === 'S') toggle();
        else if ((k === 'u' || k === 'U') && undo) undoButton.click();
        else return;
        event.stopImmediatePropagation();
        event.preventDefault();
    }, true);
    function check() {
        sync();
        if (!id || !segments?.length || !prefs.enabled || document.querySelector('.ad-showing,.ad-interrupting')) return;
        const video = Array.from(document.querySelectorAll('video')).find(v =>
            !v.paused && !v.seeking && v.readyState >= 2 && Number.isFinite(v.duration) && v.clientWidth);
        if (!video) return;
        const at = video.currentTime;
        const part = segments.find(([a,b,k]) => prefs[k] && a <= at && at < b &&
            b <= video.duration + 1 && !ignored.has(a));
        if (!part) return;
        const [start,end,category] = part;
        ignored.add(start);
        video.currentTime = Math.min(end, video.duration);
        dismiss();
        message.textContent = names[category] + ' skipped';
        toast.style.display = 'block';
        undo = () => { if (video.isConnected) video.currentTime = at; dismiss(); };
        timer = setTimeout(dismiss, 6500);
    }
    globalThis.__soltrosTV = {
        poll(open) {
            sync();
            if (open) toggle();
            return {video:prefs.enabled ? id : null, need:segments == null};
        },
        load(video, data) { sync(); if (id === video && prefs.enabled) segments = data; }
    };
    setInterval(check, 250);
    return globalThis.__soltrosTV.poll(openSettings);
}
