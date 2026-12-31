import importlib.util
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('suite_publication',ROOT/'scripts/check-publication.py')
publication=importlib.util.module_from_spec(spec);spec.loader.exec_module(publication)
SUITES={'noble':'24.04','resolute':'26.04','stonking':'26.10'}


class SuiteTests(unittest.TestCase):
    def test_matrix_includes_every_recipe_for_all_three_containers(self):
        env=dict(os.environ,EVENT='workflow_dispatch',PENDING_ONLY='false')
        env.pop('GITHUB_OUTPUT',None)
        rows=json.loads(subprocess.check_output(['python3',str(ROOT/'scripts/matrix.py')],env=env,text=True))['include']
        recipes=json.loads((ROOT/'packages.json').read_text())
        self.assertEqual(len(rows),sum(len(p.get('supported_suites',SUITES)) for p in recipes.values()))
        self.assertEqual([r['suite'] for r in rows if r['package']=='plasma-mediacenter'],['stonking'])
        self.assertNotIn(dict(package='quick-settings-tray',suite='noble',ubuntu='24.04'),rows)
        self.assertEqual({r['suite'] for r in rows},set(SUITES))
        for suite,ubuntu in SUITES.items():
            self.assertEqual({r['package'] for r in rows if r['suite']==suite},{name for name,p in recipes.items() if suite in p.get('supported_suites',SUITES)})
            self.assertTrue(all(r['ubuntu']==ubuntu for r in rows if r['suite']==suite))

    def test_new_release_cannot_be_satisfied_by_other_suite_source_debs(self):
        packages={'app':{'kind':'archive','version':'1'}}
        index='Package: app\nVersion: 1-1soltros1~stonking\nArchitecture: amd64\n\n'
        self.assertFalse(publication.missing_versions(packages,index,'stonking'))
        for suite in ('noble','resolute'):
            self.assertEqual(publication.missing_versions(packages,index,suite),[f'app=1-1soltros1~{suite}'])

    def test_noble_missing_index_dispatches_only_noble_packages(self):
        recipes=json.loads((ROOT/'packages.json').read_text())
        def index(url, **kwargs):
            suite=url.split('/apt-')[1].split('/')[0]
            if suite=='noble':
                raise OSError('Not published yet')
            return io.BytesIO(''.join(f'Package: {name}\nVersion: {version}\nArchitecture: amd64\n\n' for name,version in publication.expected(recipes,suite).items()).encode())

        env=dict(os.environ,EVENT='workflow_dispatch',PENDING_ONLY='true')
        env.pop('GITHUB_OUTPUT',None)
        with patch.dict(os.environ,env,clear=True), patch('urllib.request.urlopen',side_effect=index), patch('sys.stdout',new_callable=io.StringIO) as output:
            runpy.run_path(str(ROOT/'scripts/matrix.py'),run_name='__main__')
        self.assertEqual(json.loads(output.getvalue())['include'],[dict(package=name,ubuntu='24.04',suite='noble') for name,p in recipes.items() if 'noble' in p.get('supported_suites',SUITES)])

    def test_unsupported_extension_is_not_required_in_noble(self):
        recipes=json.loads((ROOT/'packages.json').read_text())
        self.assertNotIn('quick-settings-tray',publication.expected(recipes,'noble'))
        for suite in ('resolute','stonking'):
            self.assertIn('quick-settings-tray',publication.expected(recipes,suite))
        with tempfile.TemporaryDirectory() as temp:
            result=subprocess.run(['python3',str(ROOT/'scripts/build.py'),'quick-settings-tray','--suite','noble','--output',temp],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('not supported on Ubuntu noble',result.stderr)

    def test_optimized_publication_requires_matching_suite(self):
        pin={'version':'1-1soltrosperf1~stonking'}
        index='Package: xemu-perf\nVersion: 1-1soltrosperf1~noble\nArchitecture: amd64\n\n'
        self.assertTrue(publication.optimized_present(pin,index,'noble'))
        self.assertFalse(publication.optimized_present(pin,index,'stonking'))
        self.assertFalse(publication.optimized_present(pin,index.replace('amd64','arm64'),'noble'))

    def test_publication_checks_noble_and_optimized_independently(self):
        recipes=json.loads((ROOT/'packages.json').read_text())
        pin=json.loads((ROOT/'experiments/xemu/package.json').read_text())
        queried=[]
        def index(url, **kwargs):
            suite=url.split('/apt-')[1].split('/')[0]
            queried.append(suite)
            entries=publication.expected(recipes,suite)
            if suite!='noble':
                entries['xemu-perf']=publication.optimized_version(pin,suite)
            return io.BytesIO(''.join(f'Package: {name}\nVersion: {version}\nArchitecture: amd64\n\n' for name,version in entries.items()).encode())
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'output'
            with patch.dict(os.environ,{'GITHUB_OUTPUT':str(output)}), patch('urllib.request.urlopen',side_effect=index):
                runpy.run_path(str(ROOT/'scripts/check-publication.py'),run_name='__main__')
            self.assertEqual(set(queried),set(SUITES))
            self.assertEqual(output.read_text(),'ready=true\noptimized_ready=false\n')

    def test_build_cli_creates_noble_deb(self):
        with tempfile.TemporaryDirectory() as temp:
            subprocess.run(['python3',str(ROOT/'scripts/build.py'),'vpn-manager','--suite','noble','--output',temp],check=True)
            deb=next(Path(temp).glob('*.deb'))
            version=subprocess.check_output(['dpkg-deb','-f',str(deb),'Version'],text=True).strip()
            self.assertTrue(version.endswith('~noble'),version)

    def test_packaging_cli_accepts_noble(self):
        for script in ('scripts/build.py','scripts/hellonzb_deb.py','scripts/lichii_deb.py','scripts/prune-release-assets.py','experiments/publishing/reuse_artifacts.py'):
            with self.subTest(script=script):
                help_text=subprocess.check_output(['python3',str(ROOT/script),'--help'],text=True)
                self.assertIn('noble',help_text)
