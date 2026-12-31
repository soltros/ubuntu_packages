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
                self.assertEqual(rows[0],str(folder/'google-chrome-stable'))
                self.assertIn('--ozone-platform=x11',rows)
                self.assertIn('--class=yt-tv',rows)
                self.assertIn('--app=https://www.youtube.com/tv',rows)
                self.assertIn('--user-data-dir='+tmp+'/.config/soltros-yt-tv/chrome',rows)
                self.assertTrue(any(a.startswith('--user-agent=') and 'SMART-TV' in a for a in rows))
                self.assertEqual('--start-fullscreen' in rows,not args)
                self.assertNotIn('--no-sandbox',rows)
            (folder/'google-chrome-stable').unlink()
            self.assertIn('brave-browser',subprocess.check_output([app],env=env,text=True))
            self.assertEqual(subprocess.run([app,'--no-sandbox'],env=env,capture_output=True).returncode,2)
