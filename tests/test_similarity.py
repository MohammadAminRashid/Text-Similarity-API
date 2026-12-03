import unittest

from app.services.similarity import jaccard, text_units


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