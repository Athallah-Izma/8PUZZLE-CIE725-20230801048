"""Unit tests untuk modul logika inti 8-Puzzle (puzzle.py)."""

import unittest

import puzzle


class TestPuzzleLogic(unittest.TestCase):
    """Menguji validitas state, inversi, solvability, preset, dan pergeseran tile."""

    def test_goal_state_solvable_zero_inversions(self) -> None:
        self.assertTrue(puzzle.is_valid_state(puzzle.GOAL_STATE))
        self.assertTrue(puzzle.is_goal(puzzle.GOAL_STATE))
        self.assertEqual(puzzle.count_inversions(puzzle.GOAL_STATE), 0)
        self.assertTrue(puzzle.is_solvable(puzzle.GOAL_STATE))

    def test_unsolvable_single_swap(self) -> None:
        unsolvable = (1, 2, 3, 4, 5, 6, 8, 7, 0)
        self.assertTrue(puzzle.is_valid_state(unsolvable))
        self.assertEqual(puzzle.count_inversions(unsolvable), 1)
        self.assertFalse(puzzle.is_solvable(unsolvable))

    def test_presets_valid_and_solvable(self) -> None:
        self.assertEqual(set(puzzle.PRESETS.keys()), {"Easy", "Medium", "Hard", "Max (31)"})
        for name, state in puzzle.PRESETS.items():
            with self.subTest(preset=name):
                self.assertTrue(puzzle.is_valid_state(state))
                self.assertTrue(puzzle.is_solvable(state))
                self.assertFalse(puzzle.is_goal(state))

    def test_neighbors_counts(self) -> None:
        # Blank di sudut kiri atas (indeks 0) -> 2 tetangga
        corner = (0, 1, 2, 3, 4, 5, 6, 7, 8)
        self.assertEqual(len(puzzle.get_neighbors(corner)), 2)

        # Blank di tepi atas tengah (indeks 1) -> 3 tetangga
        edge = (1, 0, 2, 3, 4, 5, 6, 7, 8)
        self.assertEqual(len(puzzle.get_neighbors(edge)), 3)

        # Blank di pusat papan (indeks 4) -> 4 tetangga
        center = (1, 2, 3, 4, 0, 5, 6, 7, 8)
        self.assertEqual(len(puzzle.get_neighbors(center)), 4)

    def test_move_tile_and_direction_roundtrip(self) -> None:
        start = (1, 2, 3, 4, 0, 5, 6, 7, 8)
        moved_up = puzzle.move_by_direction(start, "Up")
        self.assertIsNotNone(moved_up)
        assert moved_up is not None
        self.assertEqual(moved_up, (1, 2, 3, 4, 7, 5, 6, 0, 8))

        moved_back = puzzle.move_by_direction(moved_up, "Down")
        self.assertEqual(moved_back, start)

        # Menggeser tile yang tidak bertetangga dengan blank harus mengembalikan None
        self.assertIsNone(puzzle.move_tile(start, 0))
        # Menggeser tile yang bertetangga (indeks 1 -> nilai 2) harus berhasil
        moved_tile = puzzle.move_tile(start, 1)
        self.assertEqual(moved_tile, (1, 0, 3, 4, 2, 5, 6, 7, 8))

    def test_generate_random_solvable_batch(self) -> None:
        for _ in range(100):
            state = puzzle.generate_random_solvable()
            self.assertTrue(puzzle.is_valid_state(state))
            self.assertTrue(puzzle.is_solvable(state))
            self.assertFalse(puzzle.is_goal(state))

    def test_parse_state_string(self) -> None:
        expected = (1, 2, 3, 4, 5, 6, 7, 8, 0)
        self.assertEqual(puzzle.parse_state_string("1 2 3 4 5 6 7 8 0"), expected)
        self.assertEqual(puzzle.parse_state_string("1,2,3,4,5,6,7,8,0"), expected)
        self.assertEqual(puzzle.parse_state_string("123456780"), expected)

        with self.assertRaises(ValueError):
            puzzle.parse_state_string("1 2 3 4 5 6 7 8")
        with self.assertRaises(ValueError):
            puzzle.parse_state_string("1 1 2 3 4 5 6 7 0")


if __name__ == "__main__":
    unittest.main()
