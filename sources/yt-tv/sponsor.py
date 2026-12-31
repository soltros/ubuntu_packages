#!/usr/bin/python3 -I
# SPDX-License-Identifier: MIT
"""YT TV browser companion. The browser pipe is local to this launch."""
import concurrent.futures
import hashlib
import json
import math
import os
from pathlib import Path
import re
import selectors
import subprocess
import sys
import time
import urllib.error
import urllib.request
import urllib.parse

HERE = Path(__file__).resolve().parent
CATEGORIES = ('sponsor', 'selfpromo', 'interaction', 'intro', 'outro', 'music_offtopic')
TV = re.compile(r'https://www\.youtube\.com/tv(?:[/?#]|$)')


def lookup(video):
    prefix = hashlib.sha256(video.encode()).hexdigest()[:4]
    query = urllib.parse.urlencode({'categories': json.dumps(CATEGORIES), 'actionType': 'skip'})
    url = 'https://sponsor.ajay.app/api/skipSegments/' + prefix + '?' + query
    try:
        with urllib.request.urlopen(urllib.request.Request(
                url, headers={'User-Agent': 'Soltros-YT-TV/1.2.0'}), timeout=6) as response:
            rows = json.loads(response.read(2**20))
        result = []
        for row in rows:
            if row['videoID'] != video:
                continue
            for item in row['segments']:
                start, end = item['segment']
                if (item.get('actionType', 'skip') == 'skip' and item['category'] in CATEGORIES
                        and 0 <= start < end and math.isfinite(end)):
                    result.append([start, end, item['category']])
        return sorted(result)
    except urllib.error.HTTPError as exc:
        return [] if exc.code == 404 else None
    except (OSError, ValueError, TypeError, KeyError, OverflowError, AttributeError):
        return None


def start(args):
    # Chrome reads descriptor 3 and writes descriptor 4. Keep its sandbox enabled.
    incoming, send = os.pipe()
    receive, outgoing = os.pipe()
    pid = os.fork()
    if not pid:
        try:
            os.dup2(incoming, 3, inheritable=True)
            os.set_inheritable(3, True)
            os.dup2(outgoing, 4, inheritable=True)
            os.execv(args[0], args)
        except OSError as exc:
            print(exc, file=sys.stderr)
            os._exit(127)
    os.close(incoming)
    os.close(outgoing)
    return pid, receive, send


def serve(receive, pipe, overlay):
    script = (HERE / 'sponsor.js').read_text()
    selector = selectors.DefaultSelector()
    selector.register(receive, selectors.EVENT_READ)
    if overlay:
        selector.register(overlay.stdout, selectors.EVENT_READ)
    guard = "location.origin==='https://www.youtube.com' && (location.pathname==='/tv' || location.pathname.startsWith('/tv/'))"
    seq = 0
    pending = {}

    def call(method, params, session=None):
        nonlocal seq
        seq += 1
        cmd = dict(id=seq, method=method, params=params)
        if session:
            cmd['sessionId'] = session
        frame = memoryview(json.dumps(cmd).encode() + b'\0')
        while frame:
            frame = frame[os.write(pipe, frame):]
        pending[seq] = (method, session)

    buf = bytearray()
    session = target = video = future = None
    tick = retry = 0
    settings = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        while True:
            now = time.monotonic()
            if now >= tick:
                tick = now + 1
                if not session and not pending:
                    call('Target.getTargets', {})
                elif session and not pending:
                    action = 'true' if settings else 'false'
                    settings = False
                    call('Runtime.evaluate', dict(expression=(
                        guard + " && (globalThis.__soltrosTV ? globalThis.__soltrosTV.poll(" + action +
                        ") : (" + script + ")(" + action + "))"), returnByValue=True), session)
            if future and future.done():
                data = future.result()
                future = None
                if data is None:
                    retry = now + 60
                elif session and video:
                    payload = json.dumps([video, data], allow_nan=False)
                    call('Runtime.evaluate', dict(expression=(
                        guard + ' && void globalThis.__soltrosTV?.load(...' + payload + ')')), session)
            for key, _ in selector.select(max(0, tick-time.monotonic())):
                chunk = os.read(key.fd, 65536)
                if key.fd != receive:
                    if not chunk:
                        selector.unregister(key.fd)
                    else:
                        settings = True
                        tick = 0
                    continue
                if not chunk:
                    return
                buf.extend(chunk)
                while b'\0' in buf:
                    line, _, buf = buf.partition(b'\0')
                    msg = json.loads(line)
                    if msg.get('method') == 'Target.detachedFromTarget' and (
                            msg['params']['sessionId'] == session):
                        session = target = video = future = None
                        pending.clear()
                    method, sid = pending.pop(msg.get('id'), (None, None))
                    result = msg.get('result', {})
                    if method == 'Target.getTargets':
                        for info in result.get('targetInfos', []):
                            if info['type'] == 'page' and TV.match(info['url']):
                                target = info['targetId']
                                call('Target.attachToTarget', dict(targetId=target, flatten=True))
                                break
                    elif method == 'Target.attachToTarget':
                        session = result.get('sessionId')
                        tick = 0
                    elif method == 'Runtime.evaluate' and sid == session:
                        value = result.get('result', {}).get('value')
                        if not isinstance(value, dict) or 'video' not in value:
                            continue
                        current = value['video']
                        if not isinstance(current, str) or not re.fullmatch(r'[\w-]{11}', current, re.ASCII):
                            current = None
                        if current != video:
                            video, future, retry = current, None, 0
                        if video and value.get('need') and not future and time.monotonic() >= retry:
                            future = pool.submit(lookup, video)


def main():
    args = [str(HERE/'launch'), *sys.argv[1:]]
    if sys.argv[1:] not in ([], ['--windowed']):
        os.execv(args[0], args)
    pid, receive, pipe = start(args)
    overlay = None
    if os.environ.get('DISPLAY') and (HERE / 'overlay').exists():
        overlay = subprocess.Popen([HERE / 'overlay'], stdout=subprocess.PIPE)
    try:
        serve(receive, pipe, overlay)
    except (BrokenPipeError, ConnectionResetError):
        pass
    finally:
        os.close(receive)
        os.close(pipe)
        if overlay and overlay.poll() is None:
            overlay.terminate()
            overlay.wait()
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])


if __name__ == '__main__':
    sys.exit(main())
