import unittest
from control.profiles import runtime_preview

class ProfileDrafts(unittest.TestCase):
    def test_targets_reported_bounds_and_original_values_never_authorize_writes(self):
        gpu={'hwmon':{'a':{'power1_cap':'200000000','power1_cap_min':'100000000','power1_cap_max':'300000000'}}}
        for power in (150,175,200,250,300):
            result=runtime_preview(gpu,'Custom',power)
            self.assertFalse(result['hardware_write_authority']);self.assertEqual(result['status'],'BLOCKED')
            if power<=200:self.assertEqual(result['settings']['original_power_cap_uW'],200000000)
            else:self.assertFalse(result['settings'])
        self.assertEqual(runtime_preview(gpu)['settings'],{})
        with self.assertRaises(ValueError):runtime_preview(gpu,'Performance',999)
        self.assertFalse(runtime_preview({},'Efficiency',150)['settings'])
