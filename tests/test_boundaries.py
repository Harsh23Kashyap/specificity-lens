from copy import deepcopy
import unittest

from src.data import Features, SOURCES
from src.study import evaluate
from src.validate_results import bootstrap


def authored_cohort():
    features,labels,phases = [],{},{}
    for source in SOURCES:
        for i in range(50):
            key = f'{source}-{i:02}'
            count = 2+i%3
            raw = tuple((i%7)+j*.02 for j in range(count))
            rank = tuple((j+1)/count for j in range(count))
            features.append(Features(key,source,raw,rank))
            labels[key] = tuple((i+j)%4!=0 for j in range(count))
            phases[key] = 'development' if i<10 else 'calibration' if i<25 else 'test'
    return features,labels,phases


class BoundaryTests(unittest.TestCase):
    def test_heldout_labels_cannot_change_fitted_rules_or_development_choices(self):
        features,labels,phases = authored_cohort()
        original,rows = evaluate(features,labels,phases,20)
        poisoned = {key:tuple(not v for v in y) if phases[key]=='test' else y for key,y in labels.items()}
        changed,other = evaluate(features,poisoned,phases,20)
        self.assertEqual(original['models'],changed['models'])
        self.assertEqual(original['development_decisions'],changed['development_decisions'])
        self.assertNotEqual(rows['all'],other['all'])
        for source in SOURCES:
            self.assertEqual(original['models']['source_raw']['settings'][source]['calibration_examples'],25)
            self.assertEqual(original['models']['selector']['settings'][source]['calibration_examples'],15)

    def test_truncated_bootstrap_is_rejected_before_claiming_1000_checks(self):
        with self.assertRaises(AssertionError):
            bootstrap({}, {'seed':4631,'draws':1000,'differences':[0]*999})

    def test_development_and_calibration_do_not_overlap(self):
        _,_,phases = authored_cohort()
        sets = [{k for k,v in phases.items() if v==phase} for phase in ['development','calibration','test']]
        self.assertEqual([len(s) for s in sets],[30,45,75])
        self.assertTrue(all(not a&b for i,a in enumerate(sets) for b in sets[i+1:]))


if __name__=='__main__':unittest.main()
