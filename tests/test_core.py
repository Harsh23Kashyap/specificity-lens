from dataclasses import fields
from fractions import Fraction
import itertools
import math
import unittest

from src.core import quantile, nonconformity, mask, encode, decode, fit, apply, outcome
from src.data import Features, number


class BackoffTests(unittest.TestCase):
    def test_order_statistic_uses_exact_rank_and_infinite_fallback(self):
        self.assertEqual(quantile(list(range(15)),20),12)
        self.assertEqual(quantile(list(range(9)),30),6)
        self.assertEqual(quantile(list(range(15)),5),math.inf)
        self.assertEqual(quantile([],20),math.inf)
        self.assertRaises(ValueError,quantile,[float('nan')],20)
        self.assertRaises(ValueError,quantile,[1],12)

    def test_strict_equality_removes_the_boundary_failure(self):
        q = nonconformity((1,2),(False,True))
        self.assertEqual(q,1)
        self.assertEqual(mask((1,2),q),(False,True))
        self.assertEqual(nonconformity((1,2),(True,True)),-math.inf)
        self.assertEqual(mask((1,2),-math.inf),(True,True))
        self.assertEqual(mask((1,2),math.inf),(False,False))

    def test_conformal_rank_bound_on_exhaustive_authored_exchangeable_pools(self):
        for pool in [tuple(range(5)),(0,0,1,1,2),(-math.inf,0,1,2,3)]:
            failures = 0
            for omitted in range(5):
                cal = [value for i,value in enumerate(pool) if i!=omitted]
                failures += pool[omitted] > quantile(cal,20)
            self.assertLessEqual(Fraction(failures,5),Fraction(1,5))

    def test_all_threshold_states_roundtrip_and_bad_state_fails(self):
        for value in (-math.inf,math.inf,0.5):
            self.assertEqual(decode(encode(value)),value)
        self.assertRaises(ValueError,decode,{'mode':'unknown'})
        self.assertRaises(ValueError,decode,{'mode':'finite','value':float('inf')})

    def test_features_exclude_annotations_and_oracles(self):
        names = {field.name for field in fields(Features)}
        self.assertEqual(names,{'case','source','raw','rank'})
        e = Features('A','fixture',(1,2),(.5,1))
        self.assertRaises(ValueError,e.scores,'optimal')
        self.assertRaises(ValueError,number,True)
        self.assertRaises(ValueError,number,float('nan'))

    def test_empty_retained_output_is_not_given_useful_coverage(self):
        e = Features('A','fixture',(1,2),(.5,1))
        row = outcome(e,(False,True),(False,False))
        self.assertFalse(row['failed'])
        self.assertTrue(row['empty'])
        self.assertEqual(row['retained_fraction'],0)

    def test_selector_ties_choose_raw_and_unknown_source_abstains(self):
        examples = [Features(str(i),'fixture',(float(i),),(float(i),)) for i in range(10)]
        labels = {e.case:(i%2==0,) for i,e in enumerate(examples)}
        dev,cal = {str(i) for i in range(5)},{str(i) for i in range(5,10)}
        models,decision = fit(examples,labels,dev,cal,20)
        self.assertEqual(decision['fixture']['selected'],'raw')
        unknown = Features('new','unknown',(99,),(.9,))
        self.assertEqual(apply(models['selector'],unknown),(False,))
        self.assertEqual(models['source_raw']['settings']['fixture']['calibration_examples'],10)
        self.assertEqual(models['selector']['settings']['fixture']['calibration_examples'],5)
        self.assertRaises(ValueError,fit,examples,{**labels,'heldout':(False,)},dev,cal,20)
        self.assertRaises(ValueError,fit,examples,labels,dev|cal,cal,20)


if __name__=='__main__':unittest.main()
