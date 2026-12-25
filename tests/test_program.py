import subprocess
import sys
import tempfile
import tkinter
import unittest
from pathlib import Path

from hunt.search import find_comparison_routes
from hunt.text_output import format_number
from hunt.viewer import SEARCH_VIEW, RouteViewer
from hunt.world import DEFAULT_MAP_PATH, load_world

MAIN_PATH = Path(__file__).resolve().parents[1] / "main.py"
TIME_LIMIT_SECONDS = 60


def run_program(*arguments, encoding="cp1252"):
    """Run main.py from another folder, as a grader might, with a limited character set."""
    with tempfile.TemporaryDirectory() as folder:
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8=0", str(MAIN_PATH), "--no-window", *arguments],
            capture_output=True, cwd=folder, encoding=encoding, timeout=TIME_LIMIT_SECONDS,
        )


class ProgramTests(unittest.TestCase):
    def test_solution_is_printed_without_errors(self):
        completed = run_program()
        self.assertEqual((completed.returncode, completed.stderr), (0, ""))
        self.assertRegex(completed.stdout, r"Total energy\s+6\n")
        self.assertRegex(completed.stdout, r"Independent check\s+passed")
        self.assertTrue(completed.stdout.isascii())

    def test_unsolvable_map_finishes_with_a_message(self):
        codes = DEFAULT_MAP_PATH.read_text(encoding="utf-8").splitlines()
        for index in (1, 6, 7):
            codes[index] = "OB"
        with tempfile.TemporaryDirectory() as folder:
            map_path = Path(folder) / "blocked_map.txt"
            map_path.write_text("\n".join(codes), encoding="utf-8")
            completed = run_program("--map", str(map_path))
        self.assertEqual((completed.returncode, completed.stderr), (0, ""))
        self.assertIn("No route collects every treasure", completed.stdout)

    def test_missing_map_gives_a_message_instead_of_a_crash(self):
        completed = run_program("--map", "missing_map.txt")
        self.assertEqual(completed.returncode, 2)
        self.assertIn("Map error", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)


class ViewerTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tkinter.Tk()
        except tkinter.TclError as error:
            self.skipTest(f"No display is available: {error}")
        self.root.withdraw()
        self.errors = []
        # Tkinter normally prints callback errors and carries on, which hides bugs.
        self.root.report_callback_exception = lambda *details: self.errors.append(details)
        world = load_world()
        self.routes = find_comparison_routes(world)
        self.viewer = RouteViewer(self.root, world, self.routes)

    def tearDown(self):
        self.viewer.close()
        self.assertEqual(self.errors, [])

    def test_final_panel_matches_each_route(self):
        for name, result in self.routes.items():
            with self.subTest(route=name):
                self.viewer.route_name.set(name)
                self.viewer.restart()
                for _ in result.moves:
                    self.viewer.step(1)
                values = self.viewer.panel_values
                self.assertEqual(values["Total energy"].get(), format_number(result.total_energy))
                self.assertEqual(values["Treasures"].get(), "4 of 4")

    def test_steps_stop_at_both_ends(self):
        self.viewer.step(-1)
        self.assertEqual(self.viewer.position, 0)
        self.viewer.show_all()
        self.viewer.step(1)
        self.assertEqual(self.viewer.position, self.viewer.last_position)

    def test_both_views_play_to_the_end(self):
        self.viewer.speed.set(1000)
        for view in ("Route", SEARCH_VIEW):
            with self.subTest(view=view):
                self.viewer.view_name.set(view)
                self.viewer.restart()
                self.viewer.play()
                while self.viewer.is_playing:
                    self.root.update()
                self.assertEqual(self.viewer.position, self.viewer.last_position)


if __name__ == "__main__":
    unittest.main()
