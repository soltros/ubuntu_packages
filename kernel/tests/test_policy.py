import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'kernel'))
import policy
import recover


def entry(version, channel='stable', eol=False):
    source, pgp=policy.urls(version)
    return dict(version=version,moniker=channel,iseol=eol,source=source,pgp=pgp)


def deb(directory, package, version, payload=None, depends=None):
    stage=directory/'stage'
    import shutil
    shutil.rmtree(stage,ignore_errors=True)
    (stage/'DEBIAN').mkdir(parents=True)
    control=f'Package: {package}\nVersion: {version}\nArchitecture: amd64\nMaintainer: Test <test@example.org>\nDescription: test\n'
    if depends:
        control+=f'Depends: {depends}\n'
    (stage/'DEBIAN/control').write_text(control)
    for file in payload or []:
        path=stage/file
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text('fixture')
    dest=directory/f'{package}_{version}_amd64.deb'
    subprocess.run(['dpkg-deb','--root-owner-group','--build',str(stage),str(dest)],check=True,stdout=subprocess.DEVNULL)
    return dest


class KernelPolicyTests(unittest.TestCase):
    def test_only_latest_non_eol_stable(self):
        self.assertEqual(policy.latest_stable({'releases':[
            entry('7.3.9'),entry('7.3.11'),entry('8.0.0','mainline'),
            entry('7.4.0','longterm'),entry('9.0.0',eol=True),
            {'moniker':'mainline','version':'7.5-rc1','iseol':False}
        ]}),'7.3.11')

    def test_bad_feed_rejected(self):
        with self.assertRaises(ValueError):
            policy.latest_stable({'releases':[entry('7.4.0','mainline')]})
        bad=entry('7.3.11');bad['source']='https://example.com/evil.tar.xz'
        with self.assertRaises(ValueError):
            policy.latest_stable({'releases':[bad]})

    def test_all_supported_suites_and_baseline(self):
        self.assertEqual(policy.suites(),{'noble':'24.04','resolute':'26.04','stonking':'26.10'})
        self.assertEqual(policy.recipe()['config_sha256'],'755867e2ad30d128838e58a17a8bb0001a1027321f64962070ec9ec65d5a78a0')
        self.assertIn('CONFIG_DRM_AMDGPU=m',(ROOT/'kernel/elementary-amd64.config').read_text())
        for suite in policy.suites():
            release,version,names=policy.identity(suite)
            self.assertEqual(release, f"{policy.pin()}-soltros-{suite}-r{policy.recipe()['revision']}")
            self.assertTrue(version.endswith('~'+suite))
            self.assertEqual(names,('linux-image-'+release,'linux-headers-'+release,policy.META))

    def test_desktop_profile_fails_when_kconfig_drops_a_setting(self):
        profile=ROOT/'kernel/desktop.config'
        self.assertIn('kernel/desktop.config',policy.INPUTS)
        policy.check_profile(profile)
        with tempfile.TemporaryDirectory() as tmp:
            changed=Path(tmp)/'config'
            for line in ('CONFIG_CIFS=m', 'CONFIG_PREEMPT_LAZY=y', 'CONFIG_DRM_I915=m',
                         'CONFIG_DRM_AMDGPU=m', '# CONFIG_LEGACY_PTYS is not set'):
                with self.subTest(line=line):
                    changed.write_text(profile.read_text().replace(line, ''))
                    with self.assertRaisesRegex(ValueError,'did not retain'):
                        policy.check_profile(changed)

    def test_revision_upgrade_preserves_running_kernel_and_modules(self):
        current=policy.identity('noble')
        original=policy.identity('noble',revision=1)
        self.assertEqual(original[0], policy.pin()+'-soltros-noble')
        self.assertNotEqual(original[0], current[0])
        subprocess.run(['dpkg','--compare-versions',current[1],'gt',original[1]],check=True)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            pairs=[]
            for release,version,names in (original,current):
                pairs.extend(deb(root,name,version) for name in names[:2])
            stale=[deb(root,name,'5.15.1-1soltros1~noble') for name in
                   policy.identity('noble',version='5.15.1',revision=1)[2][:2]]
            recover.retain_two(root,'noble')
            self.assertTrue(all(path.exists() for path in pairs))
            self.assertFalse(any(path.exists() for path in stale))

    def test_complete_matching_index_required(self):
        release,version,names=policy.identity('noble')
        index='\n\n'.join(f'Package: {name}\nVersion: {version}\nArchitecture: amd64'+
                             (f'\nDepends: {policy.expected_dependencies("noble")}' if name==policy.META else '')
                             for name in names)
        self.assertTrue(policy.versions_present(index,'noble'))
        self.assertFalse(policy.versions_present(index,'resolute'))
        self.assertFalse(policy.versions_present(index.replace(names[1],'linux-headers-other'),'noble'))
        self.assertFalse(policy.versions_present(index.replace('Depends: ','Recommends: '),'noble'))

    def test_complete_bundle_and_previous_generation_retention(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            release,version,names=policy.identity('noble')
            img=deb(d,names[0],version,[f'boot/vmlinuz-{release}',f'boot/config-{release}',f'lib/modules/{release}/kernel/fixture.ko'])
            hdr=deb(d,names[1],version,[f'usr/src/linux-headers-{release}/Makefile'])
            meta=deb(d,names[2],version,depends=policy.expected_dependencies('noble'))
            self.assertEqual(set(policy.validate_bundle(d,'noble')),set(names))
            with self.assertRaises(ValueError):
                policy.validate_bundle(d,'stonking')
            extra=deb(d,'linux-libc-dev',version)
            with self.assertRaisesRegex(ValueError,'Unexpected kernel package'):
                policy.validate_bundle(d,'noble')
            extra.unlink()
            self.assertTrue(recover.installed(d,'noble'))
            for old in ('6.1.1','6.1.2'):
                old_release=old+'-soltros-noble'
                for kind in ('image','headers'):
                    deb(d,'linux-'+kind+'-'+old_release,old+'-1soltros1~noble')
            stock=deb(d,'linux-image-6.8.0-1-generic','6.8.0-1')
            recover.retain_two(d,'noble')
            self.assertTrue(stock.exists())
            self.assertFalse(list(d.glob('*6.1.1-soltros-noble*')))
            self.assertEqual(len(list(d.glob('*6.1.2-soltros-noble*'))),2)
            self.assertTrue(img.exists() and hdr.exists() and meta.exists())

    def test_untrusted_or_uncompleted_runs_rejected(self):
        run={'event':'push','head_branch':'main','head_repository':{'full_name':recover.REPO},
             'path':'.github/workflows/kernel-build.yml','conclusion':'success'}
        self.assertTrue(recover.trusted(run))
        for field,bad in [('event','pull_request'),('head_branch','fork'),('head_repository',{'full_name':'other/repo'}),
                          ('path','.github/workflows/other.yml'),('conclusion',None)]:
            self.assertFalse(recover.trusted(dict(run,**{field:bad})))

    def test_refresh_never_downgrades(self):
        self.assertLess(policy.version_key('7.3.9'),policy.version_key('7.3.11'))
        self.assertGreater(policy.version_key('8.0.1'),policy.version_key('7.3.11'))

if __name__=='__main__':
    unittest.main()
