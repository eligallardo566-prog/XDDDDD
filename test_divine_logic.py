import ast
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "divine_system.py"
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))

def load_function(name):
    node = next(n for n in TREE.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)
    module = ast.Module(body=[node], type_ignores=[])
    namespace = {}
    exec(compile(module, str(SOURCE), "exec"), namespace)
    return namespace[name]

class DivineProgressionTests(unittest.TestCase):
    def test_level_thresholds(self):
        level_for_xp = load_function("level_for_xp")
        self.assertEqual(level_for_xp(0), 1)
        self.assertEqual(level_for_xp(99), 1)
        self.assertEqual(level_for_xp(100), 2)
        self.assertEqual(level_for_xp(299), 2)
        self.assertEqual(level_for_xp(300), 3)
        self.assertEqual(level_for_xp(1000), 5)

    def test_next_level_threshold(self):
        xp_for_next_level = load_function("xp_for_next_level")
        self.assertEqual(xp_for_next_level(1), 100)
        self.assertEqual(xp_for_next_level(2), 300)
        self.assertEqual(xp_for_next_level(3), 600)

if __name__ == "__main__":
    unittest.main()

class DivineSchemaTests(unittest.TestCase):
    def test_additive_schema_is_valid_and_idempotent(self):
        import sqlite3
        init_node = next(n for n in TREE.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "init_divine_db")
        assignment = next(n for n in init_node.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "statements" for t in n.targets))
        statements = ast.literal_eval(assignment.value)
        connection = sqlite3.connect(":memory:")
        for statement in statements:
            connection.execute(statement)
        for statement in statements:
            connection.execute(statement)
        names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        expected = {
            "divine_profiles", "divine_daily_progress", "divine_mission_claims",
            "divine_user_badges", "divine_competitive_awards", "divine_recruitment_requests",
            "divine_member_contributions",
        }
        self.assertTrue(expected.issubset(names))
        connection.execute(
            "INSERT INTO divine_member_contributions(guild_id,user_id,recorded_by,title,description,created_at) VALUES(1,2,3,'Prueba','Aporte registrado','now')"
        )
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM divine_member_contributions WHERE guild_id=1 AND user_id=2").fetchone()[0], 1)
        connection.execute("INSERT INTO divine_competitive_awards(match_id,guild_id,winner_id,loser_id,awarded_at) VALUES(1,2,3,4,'now')")
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO divine_competitive_awards(match_id,guild_id,winner_id,loser_id,awarded_at) VALUES(1,2,3,4,'later')")
        connection.close()

    def test_divine_module_does_not_drop_existing_data(self):
        source = SOURCE.read_text(encoding="utf-8").upper()
        self.assertNotIn("DROP TABLE", source)
        self.assertNotIn("DELETE FROM", source)

if __name__ == "__main__":
    unittest.main()
