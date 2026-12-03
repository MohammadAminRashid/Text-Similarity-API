import unittest

from app.services.similarity import jaccard, text_units, find_groups


class SimilarityTests(unittest.TestCase):
    def test_persian_letters_case_and_spaces(self):
        left = text_units("    كتاب جديد A ")
        right = text_units("کتاب   جدید a     ")

        self.assertEqual(left, right)
        
        

    def test_short_text_is_one_unit(self):
        
        expected={"ab"}
        self.assertEqual(text_units("AB"),expected )

    def test_known_score(self):
        left = text_units("abcd")
        right = text_units("bcde")
        
        expected=1/3

        self.assertAlmostEqual(jaccard(left, right), expected)
        
        
        
    def test_chain_forms_one_group(self):
        
        texts = [(7, "bcde"), (5, "abcd"), (3, "abcde"), (2, "wxyz")]

        self.assertEqual(find_groups(texts, 0.6), [[3, 5, 7]])
        self.assertEqual(find_groups(texts, 0.7), [])

    def test_score_equal_to_threshold_is_included(self):
        
        texts = [(1, "abc"), (2, "abcd")]

        self.assertEqual(find_groups(texts, 0.5), [[1, 2]])

    def test_empty_input_has_no_groups(self):
        
        self.assertEqual(find_groups([], 0.6), [])        