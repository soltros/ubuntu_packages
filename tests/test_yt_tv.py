import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TVTests(unittest.TestCase):
    def test_browser_flags_and_profile(self):
        with tempfile.TemporaryDirectory(prefix='tv test ') as tmp:
            folder = Path(tmp)
            app = folder/'yt-tv'
            subprocess.run(['cc', '-Wall', '-Werror', ROOT/'sources/yt-tv/yt-tv.c', '-o',app],check=True)
            env = dict(os.environ, HOME=tmp, PATH=tmp, DISPLAY=":99999")
            for name in ['google-chrome-stable','brave-browser']:
                browser = folder/name
                browser.write_text('#!/bin/sh\nprintf "%s\\n" "$0" "$@"\n')
                browser.chmod(0o755)
            for args in [[],['--windowed']]:
                rows=subprocess.check_output([app,*args],env=env,text=True).splitlines()
                self.assertEqual(rows[0],str(folder/'brave-browser'))
                self.assertIn('--ozone-platform=x11',rows)
                self.assertIn('--class=yt-tv',rows)
                self.assertIn('--app=https://www.youtube.com/tv',rows)
                self.assertIn('--user-data-dir='+tmp+'/.config/soltros-yt-tv/brave',rows)
                self.assertTrue(any(a.startswith('--user-agent=') and 'SMART-TV' in a for a in rows))
                self.assertEqual('--start-fullscreen' in rows,not args)
                self.assertNotIn('--no-sandbox',rows)
                self.assertIn('--remote-debugging-pipe',rows)
                self.assertFalse(any('--remote-debugging-port' in a for a in rows))
            (folder/'brave-browser').unlink()
            self.assertIn('google-chrome-stable',subprocess.check_output([app],env=env,text=True))
            self.assertEqual(subprocess.run([app,'--no-sandbox'],env=env,capture_output=True).returncode,2)

    def test_player(self):
        subprocess.run(['node', ROOT/'tests/yt_tv_player.js'], check=True)

    def test_prefix_and_failure(self):
        import hashlib
        import importlib.util
        import io
        import json
        from unittest.mock import patch
        spec=importlib.util.spec_from_file_location('sponsor',ROOT/'sources/yt-tv/sponsor.py')
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        video='abcdefghijk'
        rows=[dict(videoID='wrong',segments=[dict(segment=[1,4],category='intro')]),
              dict(videoID=video,segments=[dict(segment=[5,10],category='sponsor'),
                  dict(segment=[8,9],category='selfpromo',actionType='mute')])]
        with patch.object(mod.urllib.request,'urlopen',return_value=io.BytesIO(json.dumps(rows).encode())) as get:
            self.assertEqual(mod.lookup(video),[[5,10,'sponsor']])
            url=get.call_args.args[0].full_url
            self.assertNotIn(video,url)
            self.assertIn('/'+hashlib.sha256(video.encode()).hexdigest()[:4]+'?',url)
        with patch.object(mod.urllib.request,'urlopen',side_effect=TimeoutError):
            self.assertIsNone(mod.lookup(video))

    def test_private_browser_pipe(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            for name in ['sponsor.py','sponsor.js']:
                shutil.copy(ROOT/'sources/yt-tv'/name,base/name)
            subprocess.run(['cc',ROOT/'sources/yt-tv/yt-tv.c','-o',base/'launch'],check=True)
            fake=base/'brave-browser'
            fake.write_text(r'''#!/usr/bin/python3
import os,json
for i in range(3):
    line=b''
    while not line.endswith(b'\0'):
        chunk=os.read(3,65536)
        assert chunk
        line+=chunk
    cmd=json.loads(line[:-1])
    assert cmd['method']==['Target.getTargets','Target.attachToTarget','Runtime.evaluate'][i]
    result=[{'targetInfos':[{'type':'page','url':'https://www.youtube.com/tv','targetId':'yt'}]},
            {'sessionId':'tv'},{}][i]
    if i==2:
        assert cmd['sessionId']=='tv' and '__soltrosTV' in cmd['params']['expression']
    os.write(4,json.dumps(dict(id=cmd['id'],result=result)).encode()+b'\0')
''')
            fake.chmod(0o755)
            subprocess.run(['/usr/bin/python3','-I',base/'sponsor.py'],check=True,timeout=10,
                           env=dict(HOME=tmp,PATH=tmp))

            fake.write_text('#!/bin/sh\nexit 0\n')
            for args in [[], ['--help']]:
                result=subprocess.run(['/usr/bin/python3','-I',base/'sponsor.py',*args],
                                      env=dict(HOME=tmp,PATH=tmp),capture_output=True,timeout=5)
                self.assertEqual(result.returncode,0)
                self.assertEqual(result.stderr,b'')
