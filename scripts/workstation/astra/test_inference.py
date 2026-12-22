import unittest
from inference import Reader


class TestSamples(unittest.TestCase):
    def test_task(self):
        r = Reader()
        s = dict(
            is_processing=True,
            id_task=5,
            next_token=[dict(n_decoded=0)],
            n_prompt_tokens=100,
            n_ctx=65536,
            n_prompt_tokens_processed=10,
            n_prompt_tokens_cache=90,
        )
        self.assertEqual(r.sample(s, 1)["reuse"], 90)
        s.update(n_prompt_tokens_processed=50, n_prompt_tokens=140)
        self.assertEqual(r.sample(s, 3)["rates"], [20, None])
        s.update(next_token=[dict(n_decoded=12)], n_prompt_tokens=152)
        d = r.sample(s, 4)
        self.assertEqual(d["used"], 152)
        self.assertEqual(d["rates"], [20, 12])
        s.update(is_processing=False, n_prompt_tokens_cache=0)
        self.assertEqual(r.sample(s, 5)["reuse"], 90)
        s.update(is_processing=True, id_task=6)
        self.assertEqual(r.sample(s, 6)["rates"], [None, None])
