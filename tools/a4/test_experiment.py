import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('experiment',Path(__file__).with_name('experiment.py'))
experiment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(experiment)


class ScenarioTests(unittest.TestCase):
    def test_cross_ring_uses_two_far_partners_by_default(self):
        text,_ = experiment.make_world('full','microwave',0,1)
        self.assertEqual(len(experiment.tables(text,'a4.agreement')),5) # 3 sector + 2 far
        text,_ = experiment.make_world('full','microwave',0,1,far_peers=8)
        self.assertEqual(len(experiment.tables(text,'a4.agreement')),11)

    def test_hardware_capacity_literals_remain_integers(self):
        for world in ['practice','full']:
            for scenario in ['microwave','ordinary','second-cable','private']:
                text,_ = experiment.make_world(world,scenario,0,1)
                for link in experiment.tables(text,'link'):
                    self.assertGreater(experiment.scalar(link,'capacity_mbps'),0)

    def test_transit_has_no_conflicting_peer_for_same_pair(self):
        text,_ = experiment.make_world('full','transit',0,1)
        agreements = experiment.tables(text,'a4.agreement')
        pairs = [(experiment.scalar(t,'a'),experiment.scalar(t,'b')) for t in agreements
                 if experiment.scalar(t,'kind',str)=='transit']
        self.assertEqual(len(pairs),1)
        for t in agreements:
            if experiment.scalar(t,'kind',str)=='peer':
                self.assertNotEqual({experiment.scalar(t,'a'),experiment.scalar(t,'b')},set(pairs[0]))

    def test_backup_uses_opposite_pass_for_multiple_seats(self):
        for seat in [1,2,3,4,7,16]:
            text,fail = experiment.make_world('full','backup',7,seat)
            seats = {experiment.scalar(t,'id'):t for t in experiment.tables(text,'a4.as')}
            backup = next(t for t in experiment.tables(text,'a4.agreement') if experiment.scalar(t,'kind',str)=='backup')
            other = experiment.scalar(backup,'b')
            self.assertEqual(experiment.scalar(seats[seat],'sector'),experiment.scalar(seats[other],'sector'))
            self.assertNotEqual(experiment.scalar(seats[seat],'slot')//2,experiment.scalar(seats[other],'slot')//2)
            self.assertIn('down_ms = 3000',fail)

    def test_summary_excludes_invalid_and_pairs_identical_seeds(self):
        rows = [dict(world='practice',scenario='sector',load=1,seed=s,variant=v,
                     valid=valid,statement={'utility':u})
                for s,v,valid,u in [(0,'starter',True,10),(0,'reliable',True,20),
                                    (1,'starter',False,1000),(1,'reliable',True,30)]]
        with tempfile.TemporaryDirectory() as tmp:
            experiment.summarize(rows,Path(tmp))
            import json
            result = json.loads((Path(tmp)/'summary.json').read_text())
        candidate = next(r for r in result if r['variant']=='reliable')
        self.assertEqual(candidate['mean_delta'],10)
        self.assertEqual(candidate['mean_utility'],25)


if __name__ == '__main__':
    unittest.main()
