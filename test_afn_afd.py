"""Testes automatizados para o conversor AFN -> AFD."""

import unittest

from afn_afd import convert_afn_to_afd, simulate_word


class TestAFNToAFD(unittest.TestCase):
    def test_pdf_example(self) -> None:
        result = convert_afn_to_afd(
            states_raw="0, 1, 2, 3",
            initial_raw="0",
            transitions_raw="0a2\n0a3\n2b1\n1b0",
            finals_raw="0, 3",
        )
        afd = result["afd"]
        labels = {s["id"]: s["label"] for s in afd["states"]}
        self.assertEqual(set(labels.values()), {"{0}", "{2, 3}", "{1}"})
        self.assertEqual(afd["alphabet"], ["a", "b"])
        self.assertEqual(labels[afd["initial"]], "{0}")

        final_labels = {labels[fid] for fid in afd["finals"]}
        self.assertEqual(final_labels, {"{0}", "{2, 3}"})

        for word, expected in [
            ("", True),
            ("a", True),
            ("ab", False),
            ("abb", True),
            ("abba", True),
            ("abbabb", True),
            ("b", False),
            ("aa", False),
        ]:
            sim = simulate_word(result, word)
            self.assertEqual(sim["afn"]["accepted"], expected, f"AFN falhou em '{word}'")
            self.assertEqual(sim["afd"]["accepted"], expected, f"AFD falhou em '{word}'")
            self.assertTrue(sim["equivalent"])

    def test_constraints_enforced(self) -> None:
        with self.assertRaisesRegex(ValueError, "máximo 4 estados"):
            convert_afn_to_afd("0,1,2,3,4", "0", "0a1", "1")

        with self.assertRaisesRegex(ValueError, "máximo 8 transições"):
            transitions = "\n".join(["0a0", "0a1", "0b0", "1a0", "1b1", "2a2", "2b2", "3a3", "3b3"])
            convert_afn_to_afd("0,1,2,3", "0", transitions, "3")

        with self.assertRaisesRegex(ValueError, "máximo 3 símbolos"):
            convert_afn_to_afd("0,1", "0", "0a1\n0b1\n0c1\n0d1", "1")

    def test_multichar_states_and_separators(self) -> None:
        result = convert_afn_to_afd(
            states_raw="q0, q1, q2",
            initial_raw="q0",
            transitions_raw="q0 -> a -> q0\nq0, b, q0\nq0 a q1\nq1bq2",
            finals_raw="q2",
        )
        for word, expected in [("ab", True), ("aab", True), ("ba", False), ("abb", False)]:
            sim = simulate_word(result, word)
            self.assertEqual(sim["afd"]["accepted"], expected)
            self.assertTrue(sim["equivalent"])

    def test_epsilon_transitions(self) -> None:
        result = convert_afn_to_afd(
            states_raw="0, 1, 2",
            initial_raw="0",
            transitions_raw="0a0\n0ε1\n1b1\n1λ2\n2c2",
            finals_raw="2",
        )
        self.assertEqual(result["afd"]["alphabet"], ["a", "b", "c"])
        for word, expected in [("", True), ("abc", True), ("aaaccc", True), ("ba", False)]:
            sim = simulate_word(result, word)
            self.assertEqual(sim["afd"]["accepted"], expected)
            self.assertTrue(sim["equivalent"])

    def test_ampersand_epsilon_flag(self) -> None:
        result = convert_afn_to_afd(
            states_raw="0, 1",
            initial_raw="0",
            transitions_raw="0&1\n1a1",
            finals_raw="1",
            ampersand_as_epsilon=True,
        )
        sim = simulate_word(result, "", ampersand_as_epsilon=True)
        self.assertTrue(sim["afd"]["accepted"])

    def test_include_dead_state(self) -> None:
        result = convert_afn_to_afd(
            states_raw="0, 1",
            initial_raw="0",
            transitions_raw="0a1",
            finals_raw="1",
            include_dead_state=True,
        )
        labels = {s["label"] for s in result["afd"]["states"]}
        self.assertIn("∅", labels)


if __name__ == "__main__":
    unittest.main()
