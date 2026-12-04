"""Synthetic sysfs/device fixtures. No physical node is opened or fabricated."""
from copy import deepcopy
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from control.access import inspect_device,inspect_kfd,accessible
from compute.runtime import matrix,select
from control.schedule import assign

class DeviceTree:
    def __init__(self,root,count):
        self.root=root;self.pci=root/'pci';self.drm=root/'drm';self.dev=root/'dev';self.char=root/'char'
        for p in (self.pci,self.drm,self.dev,self.char):p.mkdir()
        self.nodes={};self.allowed=set();self.gpus=[]
        self.kfd=root/'kfd';self.kfd.write_text('synthetic');self.kfd_sys=root/'kfd-dev';self.kfd_sys.write_text('236:0')
        self.nodes[self.kfd]=(236,0);self.allowed.add(self.kfd)
        for i in range(count):
            bdf=f'0000:{i+1:02x}:00.0';p=self.pci/bdf;p.mkdir()
            ident={'bdf':bdf,'vendor':'0x1002','device':'0x6860','unique_id':f'{i+1:016x}','revision':'0x00','vbios_version':'fixture','driver':'amdgpu'}
            for k,v in ident.items():
                if k not in ('bdf','driver'):(p/k).write_text(v)
            render=p/'drm'/f'renderD{128+i}';render.mkdir(parents=True)
            (render/'device').symlink_to(p,target_is_directory=True);(render/'dev').write_text(f'226:{128+i}')
            (self.drm/render.name).symlink_to(render,target_is_directory=True)
            (self.char/f'226:{128+i}').symlink_to(render,target_is_directory=True)
            node=self.dev/render.name;node.write_text('synthetic');self.nodes[node]=(226,128+i);self.allowed.add(node)
            self.gpus.append({'identity':ident,'fingerprint':str(i+1)*64,'telemetry':{'mem_info_vram_total':str(16*1024**3),'mem_info_vram_used':'0'}})
    def stat(self,path):
        path=Path(path)
        if not path.exists():raise FileNotFoundError(str(path))
        major,minor=self.nodes[path]
        return SimpleNamespace(st_mode=stat.S_IFCHR|0o660,st_rdev=os.makedev(major,minor),st_dev=1,st_ino=minor+1000)
    def access(self,path):return Path(path) in self.allowed
    def scan(self):
        kfd=inspect_kfd(self.kfd,self.kfd_sys,stat_fn=self.stat,access_fn=self.access)
        result=[]
        for gpu in self.gpus:
            row=deepcopy(gpu);row['access']=inspect_device(gpu['identity']['bdf'],pci_root=self.pci,drm_root=self.drm,dev_root=self.dev,char_root=self.char,kfd=kfd,stat_fn=self.stat,access_fn=self.access);result.append(row)
        return result

@unittest.skipUnless(os.name=='posix','Linux sysfs character-device fixture; Windows uses DXGI LUID collectors')
class PerDeviceAccess(unittest.TestCase):
    def fixture(self,count):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);return DeviceTree(Path(temp.name),count)
    def test_two_gpus_one_accessible_never_share_access(self):
        f=self.fixture(2);f.allowed.remove(f.dev/'renderD129');cards=f.scan()
        report=matrix({'devices':cards},{'hip':'found','vulkan':'found'},system='Linux',kfd=True,render=True)
        self.assertEqual([r['device_state'] for r in report['devices']],['ACCESSIBLE','BLOCKED'])
        self.assertEqual(select(report,'hip',bdf=cards[1]['identity']['bdf'],experimental=True)['status'],'BLOCKED')
        self.assertEqual(assign(cards,[{'job':'one','bytes':1024}])[0]['bdf'],cards[0]['identity']['bdf'])
    def test_one_through_four_and_three_mixed_permissions(self):
        for count in range(1,5):
            f=self.fixture(count)
            self.assertTrue(all(accessible(g,hip=True) for g in f.scan()))
        f=self.fixture(3);f.allowed.remove(f.dev/'renderD129')
        cards=f.scan();self.assertEqual([accessible(g) for g in cards],[True,False,True])
        results=assign(cards,[{'job':str(i),'bytes':1024} for i in range(3)])
        self.assertEqual(sum(r['status']=='PLANNED' for r in results),2)
    def test_missing_kfd_blocks_only_hip_not_valid_render_runtime(self):
        f=self.fixture(1);f.kfd.unlink();cards=f.scan()
        self.assertTrue(accessible(cards[0]));self.assertFalse(accessible(cards[0],hip=True))
        report=matrix({'devices':cards},{'hip':'yes','vulkan':'yes'},system='Linux')
        self.assertEqual(select(report,'hip',experimental=True)['status'],'BLOCKED')
        self.assertEqual(select(report,'vulkan',experimental=True)['runtime'],'vulkan')
    def test_missing_mismatched_and_stale_nodes_are_blocked(self):
        f=self.fixture(2);(f.dev/'renderD128').unlink();self.assertFalse(accessible(f.scan()[0]))
        f=self.fixture(2);f.nodes[f.dev/'renderD128']=(226,129);self.assertFalse(accessible(f.scan()[0]))
        f=self.fixture(2);p=f.drm/'renderD128'/'device';p.unlink();p.symlink_to(f.pci/f.gpus[1]['identity']['bdf'],target_is_directory=True)
        self.assertFalse(accessible(f.scan()[0]))
    def test_reordered_enumeration_and_changed_identity_do_not_reuse_observations(self):
        f=self.fixture(3);cards=f.scan();f.gpus.reverse()
        self.assertEqual({g['identity']['bdf']:g['access']['render']['path'] for g in cards},{g['identity']['bdf']:g['access']['render']['path'] for g in f.scan()})
        stale=deepcopy(cards[0]);stale['identity']['unique_id']='different';self.assertFalse(accessible(stale))
        stale['fingerprint']=cards[1]['fingerprint']
        report=matrix({'devices':[stale,cards[1]]},{'hip':'yes'},system='Linux')
        self.assertTrue(all(r['device_state']=='FAILED' for r in report['devices']))
    def test_non_amd_and_global_boolean_cannot_admit_devices(self):
        f=self.fixture(1);(f.pci/f.gpus[0]['identity']['bdf']/'vendor').write_text('0x10de')
        self.assertEqual(f.scan()[0]['access']['status'],'UNSUPPORTED')
        original=self.fixture(1).gpus
        report=matrix({'devices':original},{'hip':'yes'},system='Linux',kfd=True,render=True)
        self.assertEqual(select(report,'hip',experimental=True)['status'],'BLOCKED')
        self.assertEqual(assign(original,[{'job':'j','bytes':1}])[0]['status'],'BLOCKED')
    def test_node_and_permissions_changed_during_observation_are_rejected(self):
        from control.access import character
        f=self.fixture(1);node=f.dev/'renderD128';calls=[]
        def unstable(path):
            value=f.stat(path);calls.append(1)
            if len(calls)>1:value.st_ino+=1
            return value
        self.assertEqual(character(node,'226:128',stat_fn=unstable,access_fn=f.access)['status'],'BLOCKED')
        permissions=iter((True,False))
        self.assertEqual(character(node,'226:128',stat_fn=f.stat,access_fn=lambda _:next(permissions))['status'],'BLOCKED')
