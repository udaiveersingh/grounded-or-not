import unittest

from grounded_or_not import check_answer
from grounded_or_not.checker import _exact_key


class CheckerTests(unittest.TestCase):
    def test_direct_support_and_paraphrase(self):
        result = check_answer("Passengers may change a standard ticket once before departure.", "A standard ticket can be changed once before departure.")
        self.assertEqual([item.verdict for item in result.claims], ["supported"])
        self.assertEqual(result.claims[0].evidence_kind, "supporting")

    def test_unsupported_additional_information(self):
        result = check_answer("Library books are loaned for 21 days.", "Library books are loaned for 21 days and are automatically renewed.")
        self.assertEqual([item.verdict for item in result.claims], ["supported", "unsupported"])

    def test_mixed_claim_with_supported_and_unsupported_results(self):
        result = check_answer("A license is refundable within 14 days if the software has not been activated.", "A license is refundable within 14 days if it has not been activated, and activated software is refundable.")
        # The conditional reference does not prove that activated software is not refundable;
        # the second clause is therefore unsupported rather than contradicted.
        self.assertEqual([item.verdict for item in result.claims], ["supported", "unsupported"])

    def test_numerical_mismatch(self):
        result = check_answer("Refunds are available within 30 days.", "Refunds are available within 60 days.")
        self.assertEqual(result.claims[0].verdict, "contradicted")

    def test_different_time_facts_are_not_conflated(self):
        result = check_answer("Refund eligibility lasts 30 days.", "Refunds are processed within 30 days.")
        self.assertEqual(result.claims[0].verdict, "unsupported")

    def test_omitted_condition_is_not_supported(self):
        result = check_answer("Returns are accepted within 30 days only for unopened items.", "Returns are accepted within 30 days.")
        self.assertEqual(result.claims[0].verdict, "unsupported")

    def test_identical_unrecognised_verb_uses_exact_match(self):
        result = check_answer("Customers may return shirts and trousers.", "Customers may return shirts and trousers.")
        self.assertEqual(result.claims[0].verdict, "supported")

    def test_identical_copular_statement_uses_exact_match(self):
        result = check_answer("Standard delivery is free.", "Standard delivery is free.")
        self.assertEqual(result.claims[0].verdict, "supported")

    def test_exact_match_preserves_currency_and_percentage_symbols(self):
        self.assertNotEqual(_exact_key("The fee is $5."), _exact_key("The fee is 5."))
        self.assertNotEqual(_exact_key("The rate is 10%."), _exact_key("The rate is 10."))

    def test_mixed_supported_statement_and_unsupported_addition(self):
        result = check_answer("Standard delivery is free.", "Standard delivery is free, and orders arrive within 24 hours.")
        self.assertEqual([item.verdict for item in result.claims], ["supported", "unsupported"])

    def test_unsupported_modifier_is_not_hidden_by_high_overlap(self):
        result = check_answer("Customers may cancel subscriptions online.", "Customers may cancel subscriptions online instantly.")
        self.assertEqual(result.claims[0].verdict, "unsupported")

    def test_reversed_temporal_relationship_is_contradicted(self):
        result = check_answer("Returns must be requested before shipment.", "Returns must be requested after shipment.")
        self.assertEqual(result.claims[0].verdict, "contradicted")

    def test_permission_and_obligation_are_not_equivalent(self):
        result = check_answer("Customers may cancel subscriptions online.", "Customers must cancel subscriptions online.")
        self.assertEqual(result.claims[0].verdict, "contradicted")

    def test_conjunction_connecting_objects_is_not_split(self):
        result = check_answer("The policy covers refunds and exchanges.", "The policy covers refunds and exchanges.")
        self.assertEqual(len(result.claims), 1)
        self.assertEqual(result.claims[0].verdict, "supported")

    def test_empty_inputs(self):
        with self.assertRaises(ValueError):
            check_answer("", "Some answer")
        with self.assertRaises(ValueError):
            check_answer("Some reference", "")


if __name__ == "__main__":
    unittest.main()
