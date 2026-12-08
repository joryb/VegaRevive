"""Bounded local tar fixtures; no container, library or image code is executed."""
from contextlib import ExitStack
from hashlib import sha256
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from rocm import community_runtime as runtime
from rocm.lab import LabError


REG=tarfile.REGTYPE
SYM=tarfile.SYMTYPE
HARD=tarfile.LNKTYPE


class RuntimeLayers(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.cache=self.root/'cache';self.cache.mkdir()

    def image(self,layers):
        descriptors=[]
        for index,members in enumerate(layers):
            blob=self.root/('layer'+str(index))
            with tarfile.open(blob,'w:gz') as archive:
                for name,value,kind in members:
                    info=tarfile.TarInfo(name);info.type=kind
                    if kind==REG:info.size=len(value)
                    else:info.linkname=value
                    archive.addfile(info,io.BytesIO(value) if kind==REG else None)
            raw=blob.read_bytes();digest=sha256(raw).hexdigest()
            (self.cache/(digest+'.tar.gz')).write_bytes(raw)
            descriptors.append({'digest':'sha256:'+digest,'size':len(raw)})
        return {'immutable_image':'docker.io/kyuz0/research@sha256:'+'1'*64,
                'repository':'docker.io/kyuz0/research','layers':descriptors}

    def stage(self,image,*,budget=4096):
        with patch.object(runtime,'record',return_value=image),patch.object(runtime.shutil,'disk_usage',return_value=SimpleNamespace(free=100*runtime.GIB)):
            return runtime.stage('fixture',self.cache,self.root/'out',budget)

    def failure(self,image,pattern,*,budget=4096):
        with self.assertRaisesRegex((LabError,ValueError),pattern):self.stage(image,budget=budget)
        result=json.loads((self.root/'out/FAILED.json').read_text())
        self.assertEqual(result['status'],'FAIL');self.assertTrue(result['partial_output'])
        self.assertFalse((self.root/'out/RUNTIME.json').exists())

    def test_ordered_overlay_hardlink_snapshot_and_symbolic_final_resolution(self):
        p='opt/rocm-7.2.1/lib/'
        image=self.image([[(p+'libx.so.1',b'first',REG),(p+'libcopy.so',p+'libx.so.1',HARD),
                           (p+'libx.so','libx.so.1',SYM)],[(p+'libx.so.1',b'new',REG)]])
        result=self.stage(image);out=self.root/'out'
        self.assertEqual((out/(p+'libcopy.so')).read_bytes(),b'first')
        self.assertEqual((out/(p+'libx.so')).read_bytes(),b'new')
        self.assertEqual(result['selected_bytes'],8)
        self.assertEqual(result['ordered_layers'],image['layers'])
        self.assertEqual(len(result['overlay_history']),1)
        self.assertEqual(result['links'][0]['layer_index'],0)
        self.assertEqual(result['image_completeness'],'PARTIAL_IMAGE')
        self.assertFalse(result['full_image_materialized']);self.assertEqual(result['gpu_execution'],'NOT_RUN')
        self.assertEqual((out/(p+'libx.so.1')).stat().st_mode&0o777,0o400)
        self.assertEqual((out/'RUNTIME.json').stat().st_mode&0o777,0o400)

    def test_source_directory_symlink_is_skipped_without_alias_traversal(self):
        image=self.image([[('opt/rocm','/opt/rocm-7.2.1',SYM),('opt/rocm-7.2.1/lib/libx.so',b'x',REG),
                           ('entrypoint.sh',b'exit 99',REG)]])
        result=self.stage(image)
        self.assertFalse((self.root/'out/opt/rocm').exists())
        self.assertFalse((self.root/'out/entrypoint.sh').exists())
        self.assertEqual(result['ignored_directory_links'][0]['followed'],False)

    def test_selected_descendant_of_source_directory_link_fails(self):
        image=self.image([[('opt/rocm','/outside',SYM),('opt/rocm/lib/libx.so',b'x',REG)]])
        self.failure(image,'traverses a source link')

    def test_directory_symlink_replacement_cannot_leave_stale_library(self):
        image=self.image([[('opt/rocm/lib/libx.so',b'x',REG)],[('opt/rocm/lib','/outside',SYM)]])
        self.failure(image,'invalidate selected descendants')

    def test_parent_and_opaque_whiteouts_delete_only_generated_lower_files(self):
        names=['.wh.opt','.wh..wh..opq','opt/.wh.rocm-7.2.1','opt/.wh..wh..opq',
               'opt/rocm-7.2.1/.wh.lib','opt/rocm-7.2.1/lib/.wh..wh..opq',
               'opt/rocm-7.2.1/lib/.wh.libx.so']
        for index,name in enumerate(names):
            with self.subTest(name=name):
                image=self.image([[('opt/rocm-7.2.1/lib/libx.so',b'x',REG)],[(name,b'',REG)]])
                before={p.name:sha256(p.read_bytes()).hexdigest() for p in self.cache.iterdir()}
                result=self.stage(image)
                self.assertEqual(result['selected_bytes'],0)
                self.assertFalse((self.root/'out/opt/rocm-7.2.1/lib/libx.so').exists())
                deleted=result['whiteout_history'][0]['deleted_files'][0]
                self.assertEqual((deleted['sha256'],deleted['layer_index']),(sha256(b'x').hexdigest(),0))
                self.assertEqual(before,{p.name:sha256(p.read_bytes()).hexdigest() for p in self.cache.iterdir()})
                (self.root/'out').rename(self.root/('result'+str(index)))

    def test_base_opaque_whiteouts_without_relevant_lower_objects_are_recorded_noops(self):
        image=self.image([[('.wh..wh..opq',b'',REG),('opt/.wh..wh..opq',b'',REG),
                           ('opt/rocm/lib/.wh.deleted.so',b'',REG)],
                          [('opt/rocm/lib/libx.so',b'x',REG)]])
        result=self.stage(image)
        self.assertEqual(result['status'],'PASS')
        self.assertEqual(len(result['noop_whiteouts']),3)
        self.assertTrue(all(row['disposition']=='NO_RELEVANT_LOWER_OBJECTS' and
                            not row['selected_state_changed'] for row in result['noop_whiteouts']))
        self.assertEqual((self.root/'out/opt/rocm/lib/libx.so').read_bytes(),b'x')

    def test_whiteout_of_unrelated_missing_runtime_path_does_not_delete_existing_library(self):
        image=self.image([[('opt/rocm/lib/libx.so',b'x',REG)],
                          [('opt/rocm/lib/.wh.absent.so',b'',REG)]])
        result=self.stage(image)
        self.assertEqual(len(result['noop_whiteouts']),1)
        self.assertEqual((self.root/'out/opt/rocm/lib/libx.so').read_bytes(),b'x')

    def test_whiteout_removes_lower_source_directory_link_without_following_it(self):
        image=self.image([[('opt/rocm','/opt/rocm-7.2.1',SYM)],
                          [('opt/.wh.rocm',b'',REG),('opt/rocm/lib/libx.so',b'x',REG)]])
        result=self.stage(image)
        self.assertEqual(result['whiteout_history'][0]['deleted_directory_links'],[{'path':'opt/rocm','layer_index':0}])
        self.assertEqual((self.root/'out/opt/rocm/lib/libx.so').read_bytes(),b'x')

    def test_opaque_preserves_current_layer_files_and_links_in_either_tar_order(self):
        prefix='opt/rocm/lib/'
        for index,marker_first in enumerate((True,False)):
            with self.subTest(marker_first=marker_first):
                current=[(prefix+'libx.so.1',b'new',REG),(prefix+'libx.so','libx.so.1',SYM)]
                marker=(prefix+'.wh..wh..opq',b'',REG)
                current=([marker]+current) if marker_first else (current+[marker])
                image=self.image([[(prefix+'old.so',b'old',REG),(prefix+'libx.so.1',b'oldversion',REG)],current])
                result=self.stage(image)
                self.assertEqual((self.root/'out'/(prefix+'libx.so')).read_bytes(),b'new')
                self.assertFalse((self.root/'out'/(prefix+'old.so')).exists())
                self.assertEqual(result['selected_bytes'],3)
                if not marker_first:self.assertIn(prefix+'libx.so.1',result['whiteout_history'][0]['current_layer_preserved'])
                (self.root/'out').rename(self.root/('result'+str(index)))

    def test_individual_whiteout_preserves_current_layer_replacement_and_clears_virtual_lower_links(self):
        prefix='opt/rocm/lib/'
        image=self.image([[(prefix+'libx.so',b'old',REG),(prefix+'alias.so','libx.so',SYM),
                           (prefix+'system.so','/usr/lib/system.so',SYM)],
                          [(prefix+'libx.so',b'new',REG),(prefix+'.wh.libx.so',b'',REG),
                           (prefix+'.wh.alias.so',b'',REG),(prefix+'.wh.system.so',b'',REG)]])
        result=self.stage(image)
        self.assertEqual((self.root/'out'/(prefix+'libx.so')).read_bytes(),b'new')
        self.assertEqual(result['unresolved_links'],[]);self.assertEqual(result['links'],[])
        self.assertEqual(sum(len(r['deleted_links']) for r in result['whiteout_history']),2)

    def test_external_system_dependency_is_reported_without_materializing_or_following(self):
        image=self.image([[('opt/rocm/lib/system.so','/usr/lib/system.so',SYM)]])
        result=self.stage(image)
        self.assertEqual(result['status'],'PARTIAL')
        self.assertEqual(result['unresolved_links'][0]['target'],'usr/lib/system.so')
        self.assertEqual(result['unresolved_links'][0]['reason'],'EXTERNAL_IMAGE_DEPENDENCY_NOT_MATERIALIZED')
        self.assertFalse((self.root/'out/opt/rocm/lib/system.so').is_symlink())

    def test_malformed_whiteout_marker_cannot_delete_generated_files(self):
        image=self.image([[('opt/rocm/lib/libx.so',b'x',REG)],
                          [('opt/rocm/lib/.wh.libx.so',b'not-empty',REG)]])
        self.failure(image,'empty regular OCI whiteout')
        failure=json.loads((self.root/'out/FAILED.json').read_text())
        self.assertEqual(failure['failure_context']['layer_index'],1)
        self.assertEqual(failure['failure_context']['member'],'opt/rocm/lib/.wh.libx.so')
        self.assertEqual((self.root/'out/opt/rocm/lib/libx.so').read_bytes(),b'x')

    def test_unrelated_whiteouts_and_legitimate_wh_substring_do_not_block(self):
        image=self.image([[('usr/.wh.other',b'',REG),('opt/rocm/lib/lib.wh.so',b'x',REG)]])
        self.assertEqual(self.stage(image)['status'],'PASS')

    def test_unresolved_symlink_is_explicitly_partial(self):
        image=self.image([[('opt/rocm/lib/libx.so','libx.so.1',SYM)]])
        result=self.stage(image);self.assertEqual(result['status'],'PARTIAL')
        self.assertEqual(len(result['unresolved_links']),1)
        self.assertFalse((self.root/'out/opt/rocm/lib/libx.so').is_symlink())

    def test_empty_selection_cannot_claim_a_complete_runtime(self):
        image=self.image([[('opt/rocm/include/header.h',b'header',REG)]])
        result=self.stage(image)
        self.assertEqual(result['status'],'PARTIAL');self.assertEqual(result['regular_files'],[])
        self.assertEqual(result['image_completeness'],'PARTIAL_IMAGE')

    def test_cyclic_links_and_forward_hardlinks_fail(self):
        for index,members in enumerate([
            [('opt/rocm/lib/a.so','b.so',SYM),('opt/rocm/lib/b.so','a.so',SYM)],
            [('opt/rocm/lib/a.so','opt/rocm/lib/b.so',HARD)]
        ]):
            with self.subTest(index=index):
                self.failure(self.image([members]),'cyclic|already selected')
                (self.root/'out').rename(self.root/('failed'+str(index)))

    def test_link_escape_and_archive_traversal_fail(self):
        for index,members in enumerate([
            [('opt/rocm/lib/a.so','../../../../outside.so',SYM)],
            [('../outside',b'x',REG)],
            [('opt/rocm/lib/a.so','\\unsafe',SYM)]
        ]):
            with self.subTest(index=index):
                self.failure(self.image([members]),'escapes|unsafe|invalid')
                (self.root/'out').rename(self.root/('failed'+str(index)))

    def test_budget_and_exact_cache_identity_fail_without_success_receipt(self):
        image=self.image([[('opt/rocm/lib/libx.so',b'12345',REG)]])
        self.failure(image,'extraction budget',budget=4)
        (self.root/'out').rename(self.root/'failed')
        blob=self.cache/(image['layers'][0]['digest'].split(':')[1]+'.tar.gz')
        blob.write_bytes(b'wrong')
        with self.assertRaisesRegex(LabError,'acquired and verified'):self.stage(image)
        self.assertFalse((self.root/'out').exists())

    def test_reserve_blocks_before_staging_and_during_extraction(self):
        image=self.image([[('opt/rocm/lib/libx.so',b'x',REG)]])
        with patch.object(runtime,'record',return_value=image),patch.object(runtime.shutil,'disk_usage',return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(LabError,'reserve unavailable'):runtime.stage('fixture',self.cache,self.root/'out',10)
        self.assertFalse((self.root/'out').exists())
        with patch.object(runtime,'record',return_value=image),patch.object(runtime.shutil,'disk_usage',side_effect=[SimpleNamespace(free=100*runtime.GIB),SimpleNamespace(free=0)]):
            with self.assertRaisesRegex(LabError,'reserve bound'):runtime.stage('fixture',self.cache,self.root/'out',10)
        self.assertTrue((self.root/'out/FAILED.json').is_file())
        self.assertFalse(any((self.root/'out').rglob('tmp*')))

    def test_selected_domain_and_bounded_tar_are_reused(self):
        for name in ('usr/lib/libx.so','opt/rocm-other/lib/libx.so','opt/rocm/bin/init.sh'):
            self.assertFalse(runtime.selected(name))
        image=self.image([[('opt/rocm/lib/libx.so',b'x',REG)]])
        original=runtime.safe_members
        with patch.object(runtime,'safe_members',wraps=original) as bounded:self.stage(image)
        self.assertEqual(bounded.call_args.kwargs,{'max_expanded':64*runtime.GIB,'max_member':16*runtime.GIB})

    def test_layer_mutation_during_staging_fails_the_bound_receipt(self):
        image=self.image([[('opt/rocm/lib/libx.so',b'x',REG)]])
        original=runtime.safe_members
        from contextlib import contextmanager
        @contextmanager
        def mutating(blob,**kwargs):
            with original(blob,**kwargs) as members:yield members
            blob.write_bytes(b'changed-after-consumption')
        with patch.object(runtime,'safe_members',side_effect=mutating):
            self.failure(image,'changed during staging')


class RuntimeLayerCache(unittest.TestCase):
    def test_fetch_digest_bound_readonly_cache_and_failed_digest_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);raw=b'compressed-fixture';digest=sha256(raw).hexdigest()
            image={'repository':'docker.io/kyuz0/research','layers':[{'digest':'sha256:'+digest,'size':len(raw)}]}
            opener=SimpleNamespace(open=lambda *args,**kwargs:io.BytesIO(raw))
            with ExitStack() as stack:
                stack.enter_context(patch.object(runtime,'record',return_value=image))
                stack.enter_context(patch.object(runtime,'request',return_value=(b'{"token":"ephemeral"}',{})))
                stack.enter_context(patch.object(runtime,'build_opener',return_value=opener))
                stack.enter_context(patch.object(runtime.shutil,'disk_usage',return_value=SimpleNamespace(free=100*runtime.GIB)))
                result=runtime.cache_layer('fixture',0,root/'cache')
                self.assertFalse(result['cache_hit']);self.assertNotIn('ephemeral',json.dumps(result))
                self.assertEqual(Path(result['path']).stat().st_mode&0o777,0o400)
                self.assertTrue(runtime.cache_layer('fixture',0,root/'cache')['cache_hit'])
                opener.open=lambda *args,**kwargs:io.BytesIO(b'X'*len(raw))
                with self.assertRaisesRegex(LabError,'digest/size differs'):runtime.cache_layer('fixture',0,root/'bad')
                self.assertEqual(list((root/'bad').iterdir()),[])


if __name__=='__main__':unittest.main()
