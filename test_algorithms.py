"""Unit tests untuk paket algorithms (heuristics, A*, GBFS, Dijkstra, benchmark)."""

import unittest

import algorithms
from algorithms import heuristics
import puzzle


class TestAlgorithms(unittest.TestCase):
    """Menguji kebenaran heuristik, optimalitas A*/Dijkstra, GBFS, Compare, dan Batch Test."""

    def _assert_valid_solution_path(self, start: tuple[int, ...], path: list[tuple[int, ...]]) -> None:
        self.assertGreaterEqual(len(path), 1)
        self.assertEqual(path[0], start)
        self.assertEqual(path[-1], puzzle.GOAL_STATE)
        for prev_state, next_state in zip(path, path[1:]):
            valid_next = {n for _act, n in puzzle.get_neighbors(prev_state)}
            self.assertIn(next_state, valid_next)

    def test_heuristics_on_goal_and_sample(self) -> None:
        self.assertEqual(heuristics.manhattan_distance(puzzle.GOAL_STATE), 0)
        self.assertEqual(heuristics.misplaced_tiles(puzzle.GOAL_STATE), 0)
        self.assertEqual(heuristics.euclidean_distance(puzzle.GOAL_STATE), 0.0)

        easy = puzzle.PRESETS["Easy"]
        self.assertGreater(heuristics.manhattan_distance(easy), 0)
        self.assertLessEqual(heuristics.manhattan_distance(easy), 5)
        self.assertLessEqual(heuristics.misplaced_tiles(easy), 5)
        self.assertLessEqual(heuristics.euclidean_distance(easy), 5.0)

        hard = puzzle.PRESETS["Hard"]
        self.assertGreater(heuristics.manhattan_distance(hard), 0)
        self.assertLessEqual(heuristics.manhattan_distance(hard), 20)

    def test_astar_optimal_on_presets(self) -> None:
        easy = puzzle.PRESETS["Easy"]
        for h_name in ("Manhattan", "Misplaced", "Euclidean"):
            with self.subTest(heuristic=h_name):
                res = algorithms.solve_astar(easy, h_name)
                self.assertTrue(res.solved)
                self.assertEqual(res.steps, 5)
                self._assert_valid_solution_path(easy, res.path)

        hard = puzzle.PRESETS["Hard"]
        res_hard = algorithms.solve_astar(hard, "Manhattan")
        self.assertTrue(res_hard.solved)
        self.assertEqual(res_hard.steps, 20)
        self._assert_valid_solution_path(hard, res_hard.path)

        max31 = puzzle.PRESETS["Max (31)"]
        res_max = algorithms.solve_astar(max31, "Manhattan")
        self.assertTrue(res_max.solved)
        self.assertEqual(res_max.steps, 31)
        self._assert_valid_solution_path(max31, res_max.path)

    def test_dijkstra_optimal_on_easy_and_medium(self) -> None:
        easy = puzzle.PRESETS["Easy"]
        res_easy = algorithms.solve_dijkstra(easy)
        self.assertTrue(res_easy.solved)
        self.assertEqual(res_easy.steps, 5)
        self._assert_valid_solution_path(easy, res_easy.path)

        medium = puzzle.PRESETS["Medium"]
        res_med_dijk = algorithms.solve_dijkstra(medium)
        res_med_astar = algorithms.solve_astar(medium, "Manhattan")
        self.assertTrue(res_med_dijk.solved)
        self.assertEqual(res_med_dijk.steps, res_med_astar.steps)
        self._assert_valid_solution_path(medium, res_med_dijk.path)

    def test_gbfs_solves_and_valid_path(self) -> None:
        for preset_name in ("Easy", "Medium", "Hard"):
            with self.subTest(preset=preset_name):
                state = puzzle.PRESETS[preset_name]
                res = algorithms.solve_gbfs(state, "Manhattan")
                self.assertTrue(res.solved)
                self._assert_valid_solution_path(state, res.path)

    def test_unsolvable_state_all_algorithms(self) -> None:
        unsolvable = (1, 2, 3, 4, 5, 6, 8, 7, 0)
        for algo in algorithms.ALGORITHMS:
            with self.subTest(algorithm=algo):
                res = algorithms.run_solver(unsolvable, algo, "Manhattan")
                self.assertFalse(res.solved)
                self.assertEqual(res.steps, 0)
                self.assertEqual(res.explored_nodes, 0)

    def test_compare_algorithms_returns_five_results(self) -> None:
        results = algorithms.compare_algorithms(puzzle.PRESETS["Easy"])
        self.assertEqual(len(results), 5)
        self.assertTrue(all(r.solved for r in results))

    def test_batch_test_solves_all_cases(self) -> None:
        summary = algorithms.run_batch_test(num_cases=10, algorithm="A*", heuristic_name="Manhattan")
        self.assertEqual(summary.total_cases, 10)
        self.assertEqual(summary.solved_cases, 10)
        self.assertGreater(summary.avg_steps, 0.0)

    def test_record_tree_astar_gbfs_dijkstra(self) -> None:
        easy = puzzle.PRESETS["Easy"]
        for algo in algorithms.ALGORITHMS:
            with self.subTest(algorithm=algo):
                res = algorithms.run_solver(easy, algo, "Manhattan", record_tree=True)
                self.assertTrue(res.solved)
                self.assertGreaterEqual(len(res.tree_nodes), len(res.path))

                by_id = {n.node_id: n for n in res.tree_nodes}
                self.assertIn(0, by_id)
                self.assertIsNone(by_id[0].parent_id)
                for node in res.tree_nodes:
                    if node.node_id != 0:
                        self.assertIn(node.parent_id, by_id)

                sol_nodes = res.get_solution_nodes()
                self.assertEqual([n.state for n in sol_nodes], res.path)
                self.assertTrue(all(n.on_solution_path for n in sol_nodes))

    def test_record_tree_hard_solution_spine_intact(self) -> None:
        hard = puzzle.PRESETS["Hard"]
        res = algorithms.solve_astar(hard, "Manhattan", record_tree=True)
        self.assertTrue(res.solved)
        self.assertEqual(res.steps, 20)
        sol_nodes = res.get_solution_nodes()
        self.assertEqual(len(sol_nodes), 21)
        self.assertEqual([n.state for n in sol_nodes], res.path)


if __name__ == "__main__":
    unittest.main()
