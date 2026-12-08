"""Explicit llama scope cannot be confused with a complete ROCm image."""
import unittest
from rocm.community_runtime import included
from rocm.lab import LabError


class RuntimeSelection(unittest.TestCase):
    def test_actual_required_providers_are_selected_without_unrelated_miopen(self):
        for name in ('libamdhip64.so.7.2.70201','libhsa-runtime64.so.1','libhipblas.so.3',
                     'librocblas.so.5','libhipblaslt.so.1','librocsolver.so.0','librocroller.so.1','libamd_comgr.so.3',
                     'librocprofiler-register.so.0'):
            self.assertTrue(included('opt/rocm-7.2.1/lib/'+name,'llama'),name)
        for name in ('libMIOpen.so.1','librocfft.so.0','libamdocl64.so','librccl.so.1'):
            self.assertFalse(included('opt/rocm-7.2.1/lib/'+name,'llama'),name)
            self.assertTrue(included('opt/rocm-7.2.1/lib/'+name,'all'),name)

    def test_gfx900_and_generic_blas_indexes_stay_distinct_from_other_kernels(self):
        prefix='opt/rocm-6.4.4/lib/rocblas/library/'
        for name in ('TensileLibrary_lazy_gfx900.dat','Kernels_gfx900.hsaco','TensileLibrary.dat'):
            self.assertTrue(included(prefix+name,'llama'))
        for name in ('Kernels_gfx942.co','TensileLibrary_lazy_gfx1100.dat'):
            self.assertFalse(included(prefix+name,'llama'))
            self.assertTrue(included(prefix+name,'all'))

    def test_unknown_policy_and_outside_runtime_paths_are_not_admitted(self):
        with self.assertRaises(LabError):included('opt/rocm/lib/libamdhip64.so','unknown')
        self.assertFalse(included('usr/lib/libamdhip64.so','llama'))
        self.assertFalse(included('opt/rocm/lib/fetch.py','llama'))


if __name__=='__main__':unittest.main()
