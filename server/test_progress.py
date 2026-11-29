import unittest
from progress import Progress,track_sizes

class ProgressTests(unittest.TestCase):
    def test_two_tracks_keep_combined_progress(self):
        p=Progress('160+140',[{'id':'160','total':80,'estimated':False},{'id':'140','total':20,'estimated':False}])
        first=p.update({'info_dict':{'format_id':'160'},'status':'downloading','downloaded_bytes':40,'total_bytes':80,'speed':10})
        self.assertEqual((first['bytes'],first['totalBytes'],first['progress'],first['remainingBytes'],first['eta']),(40,100,40,60,6))
        p.update({'info_dict':{'format_id':'160'},'status':'finished','downloaded_bytes':80})
        second=p.update({'info_dict':{'format_id':'140'},'status':'downloading','downloaded_bytes':10,'total_bytes':20,'speed':5})
        self.assertEqual((second['bytes'],second['progress'],second['eta']),(90,90,2))
        final=p.update({'info_dict':{'format_id':'140'},'status':'finished','downloaded_bytes':20})
        self.assertEqual((final['progress'],final['remainingBytes'],final['tracksComplete']),(100,0,2))
    def test_unknown_track_does_not_claim_finished(self):
        p=Progress('v+a');state=p.update({'info_dict':{'format_id':'v'},'status':'finished','downloaded_bytes':50})
        self.assertIsNone(state['progress']);self.assertIsNone(state['totalBytes']);self.assertIsNone(state['eta'])
    def test_estimate_is_corrected_and_never_prematurely_complete(self):
        p=Progress('v',[{'id':'v','total':100,'estimated':True}])
        state=p.update({'info_dict':{'format_id':'v'},'downloaded_bytes':110,'status':'downloading','speed':10})
        self.assertLess(state['progress'],100);self.assertTrue(state['totalEstimated'])
        state=p.update({'info_dict':{'format_id':'v'},'status':'finished','downloaded_bytes':120})
        self.assertEqual(state['totalBytes'],120);self.assertFalse(state['totalEstimated'])
    def test_format_id_avoids_double_counting_part_filename_changes_and_retries(self):
        p=Progress('v');p.update({'info_dict':{'format_id':'v'},'filename':'a.part','downloaded_bytes':10})
        state=p.update({'info_dict':{'format_id':'v'},'filename':'a.mp4','downloaded_bytes':5})
        self.assertEqual(state['bytes'],10)
    def test_selected_metadata_only_and_exact_size_preferred(self):
        self.assertEqual(track_sizes([{'format_id':'v','filesize':80,'filesize_approx':90},{'format_id':'a','filesize_approx':20}],'v+a'),[{'id':'v','total':80,'estimated':False},{'id':'a','total':20,'estimated':True}])
if __name__=='__main__':unittest.main()
