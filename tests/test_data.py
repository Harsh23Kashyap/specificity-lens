from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.data import SOURCES, load, supported


def write_fixture(root, duplicate=False, poison=False):
    for source in SOURCES:
        annotation_rows, scored_rows = [], []
        for i in range(50):
            prompt = f'Authored {source} question {i}'
            if duplicate and source=='factscore' and i==1:
                prompt = ' AUTHORED  factscore QUESTION 0 '
            label = 'N' if poison else 'Y'
            a = {'prompt':prompt,'claims':[{'subclaim':'An authored fixture claim','annotation':label}]}
            b = deepcopy(a)
            b['claims'][0].update({'frequency+gpt-score':2.5,'frequency+gpt-ranking-score':1,
                                   'noise':.001,'optimal-score':999 if poison else 1})
            annotation_rows.append(a);scored_rows.append(b)
        for category,name,rows in [('data',f'{source}_annotations.jsonl',annotation_rows),('out',f'{source}_subclaims_with_scores.jsonl',scored_rows)]:
            path = root/'data/local/upstream'/category/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps({'data':rows},indent=2))


class SourceBoundaryTests(unittest.TestCase):
    def test_padding_is_literal_in_primary_and_explicit_in_sensitivity(self):
        self.assertFalse(supported('Y   '))
        self.assertTrue(supported('Y   ',True))
        self.assertTrue(supported('S'))
        self.assertFalse(supported('U'))
        self.assertRaises(ValueError,supported,'unknown')

    def test_oracle_columns_and_annotations_cannot_change_prediction_features(self):
        with TemporaryDirectory(prefix='specificity-data-test-') as folder:
            root = Path(folder)
            write_fixture(root)
            before,literal,*_ = load(root)
            write_fixture(root,poison=True)
            after,changed,*_ = load(root)
            self.assertEqual(before,after)
            self.assertNotEqual(literal,changed)

    def test_normalized_duplicate_prompts_are_rejected(self):
        with TemporaryDirectory(prefix='specificity-identity-test-') as folder:
            root = Path(folder)
            write_fixture(root,duplicate=True)
            with self.assertRaisesRegex(ValueError,'Repeated normalized'):
                load(root)


if __name__=='__main__':unittest.main()
