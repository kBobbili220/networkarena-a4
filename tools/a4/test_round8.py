"""Acceptance gates must reject attractive results with incomplete evidence."""
import unittest
import hashlib
import json
from pathlib import Path
import tempfile

import round8


CHECKS = {k: True for k in round8.REQUIRED_CHECKS}


def statement(utility=100, tier1=100, calls=.98, zoom=.98):
    return {'utility':utility, 'tier1_mb':tier1, 'offered_mb':{'Calls':10},
        'on_time_mb':{'Calls':calls*10}, 'q':{'Zoom':zoom}}


def complete_rows():
    cases = [(w,s,'observed') for w in range(1,5) for s in round8.SEEDS]
    cases += [(w,100,mode) for w in range(1,5) for mode in ['crossing','ixp']]
    cases += [(2,100,'dump'),(4,100,'throttle')]
    return [dict(world=w,seed=s,scenario=mode,variant=v,valid=True,conditions_sha256='same-frozen-conditions',
        statement=statement(104 if v=='candidate' else 100))
        for w,s,mode in cases for v in ['baseline','candidate']]


class PromotionTests(unittest.TestCase):
    def test_complete_robust_gain_passes(self):
        result = round8.promotion(complete_rows(), {'passed':True}, CHECKS)
        self.assertTrue(result['promote'])
        self.assertEqual(list(result['aggregate_deltas'].values()), [16,16,16])

    def test_uncalibrated_models_cannot_promote(self):
        result = round8.promotion(complete_rows(), {'passed':False}, CHECKS)
        self.assertFalse(result['promote'])
        self.assertIn('calibration', result['reasons'][0])

    def test_missing_seed_cannot_be_replaced_by_other_seed(self):
        rows = complete_rows()
        rows = [r for r in rows if not (r['world']==4 and r['seed']==102 and r['variant']=='baseline')]
        self.assertFalse(round8.promotion(rows, {'passed':True}, CHECKS)['promote'])

    def test_different_opponent_models_cannot_be_paired(self):
        rows = complete_rows()
        rows[1]['conditions_sha256'] = 'different-opponents-or-hardware'
        self.assertFalse(round8.promotion(rows, {'passed':True}, CHECKS)['promote'])

    def test_saved_conditions_reject_modified_world(self):
        with tempfile.TemporaryDirectory() as tmp:
            world = Path(tmp)/'world.toml'
            world.write_text('original topology')
            row = dict(command=['sim','run-a4',str(world)],dependencies={},program_sha256='program',
                simulator_sha256='simulator',auditor_sha256='auditor',path=tmp)
            row['signature'] = hashlib.sha256(('original topology'+'program'+'simulator'+
                json.dumps({},sort_keys=True)+'auditor').encode()).hexdigest()
            self.assertTrue(round8.conditions_digest(row))
            world.write_text('different topology')
            with self.assertRaises(ValueError):
                round8.conditions_digest(row)

    def test_stress_calls_regression_blocks_profitable_candidate(self):
        rows = complete_rows()
        r = next(r for r in rows if r['world']==4 and r['scenario']=='ixp' and r['variant']=='candidate')
        r['statement'] = statement(200, calls=.96)
        self.assertFalse(round8.promotion(rows, {'passed':True}, CHECKS)['promote'])

    def test_negative_seed_blocks_high_median(self):
        rows = complete_rows()
        for r in rows:
            if r['seed']==102 and r['variant']=='candidate':
                r['statement']['utility'] = 99
        self.assertFalse(round8.promotion(rows, {'passed':True}, CHECKS)['promote'])

    def test_no_gain_or_missing_checks_cannot_promote(self):
        rows = complete_rows()
        for r in rows:
            r['statement']['utility'] = 100
        self.assertFalse(round8.promotion(rows, {'passed':True}, CHECKS)['promote'])
        self.assertFalse(round8.promotion(complete_rows(), {'passed':True}, {})['promote'])

    def test_one_failed_world_blocks_calibration(self):
        state = {'statements':[dict(round=7,world=w,statement=statement()) for w in range(1,5)]}
        rows = [dict(world=w,seed=100,scenario='observed',variant='baseline',valid=True,
            statement=statement()) for w in range(1,5)]
        self.assertTrue(round8.calibration(rows,state)['passed'])
        rows[3]['statement']['tier1_mb'] = 111
        self.assertFalse(round8.calibration(rows,state)['passed'])
        rows[3]['statement'] = statement(calls=.94)
        self.assertFalse(round8.calibration(rows,state)['passed'])
        rows[3]['statement'] = statement(zoom=.94)
        self.assertFalse(round8.calibration(rows,state)['passed'])

    def test_missing_calls_measurement_does_not_pass_as_zero_loss(self):
        state = {'statements':[dict(round=7,world=w,statement=statement()) for w in range(1,5)]}
        rows = [dict(world=w,seed=100,scenario='observed',variant='baseline',valid=True,
            statement=statement()) for w in range(1,5)]
        del rows[0]['statement']['offered_mb']
        self.assertFalse(round8.calibration(rows,state)['passed'])


if __name__ == '__main__':
    unittest.main()
