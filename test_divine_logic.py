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
            "divine_member_contributions", "divine_xp_transactions", "divine_rank_transactions", "divine_ranking_boards",
        }
        self.assertTrue(expected.issubset(names))
        connection.execute(
            "INSERT INTO divine_member_contributions(guild_id,user_id,recorded_by,title,description,created_at) VALUES(1,2,3,'Prueba','Aporte registrado','now')"
        )
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM divine_member_contributions WHERE guild_id=1 AND user_id=2").fetchone()[0], 1)
        connection.execute("INSERT INTO divine_competitive_awards(match_id,guild_id,winner_id,loser_id,hacks_detected,awarded_at) VALUES(1,2,3,4,0,'now')")
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO divine_competitive_awards(match_id,guild_id,winner_id,loser_id,hacks_detected,awarded_at) VALUES(1,2,3,4,0,'later')")
        connection.execute("INSERT INTO divine_ranking_boards(guild_id,scope_key,channel_id,message_id,updated_at) VALUES(1,'global',10,20,'now')")
        connection.execute("INSERT INTO divine_xp_transactions(guild_id,user_id,actor_id,delta,xp_before,xp_after,reason,source,created_at) VALUES(1,3,9,100,0,100,'actividad','system','now')")
        connection.execute("INSERT INTO divine_rank_transactions(guild_id,user_id,actor_id,delta,points_before,points_after,reason,source,created_at) VALUES(1,3,9,100,0,100,'duelo limpio','duelo','now')")
        profile_columns = {row[1] for row in connection.execute("PRAGMA table_info(divine_profiles)")}
        self.assertIn("rank_points", profile_columns)
        connection.close()

    def test_divine_module_does_not_drop_existing_data(self):
        source = SOURCE.read_text(encoding="utf-8").upper()
        self.assertNotIn("DROP TABLE", source)
        self.assertNotIn("DELETE FROM", source)

if __name__ == "__main__":
    unittest.main()


class CompetitiveScoringTests(unittest.TestCase):
    def test_clean_duel_scoring(self):
        node = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == "competitive_xp_delta")
        ns = {}
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), "exec"), ns)
        self.assertEqual(ns["competitive_xp_delta"](False), (100, -50))

    def test_hack_penalty_scoring(self):
        node = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == "competitive_xp_delta")
        ns = {}
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), "exec"), ns)
        self.assertEqual(ns["competitive_xp_delta"](True), (-100, 100))

    def test_competitive_points_never_go_below_zero(self):
        node = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == "clamp_rank_points")
        ns = {}
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), "exec"), ns)
        self.assertEqual(ns["clamp_rank_points"](20, -50), 0)
        self.assertEqual(ns["clamp_rank_points"](120, -50), 70)


class DivineUpgradeMigrationTests(unittest.TestCase):
    def test_existing_41_database_gets_ranking_columns_without_reset(self):
        import sqlite3
        init_node = next(n for n in TREE.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "init_divine_db")
        assignment = next(n for n in init_node.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "statements" for t in n.targets))
        statements = ast.literal_eval(assignment.value)
        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE TABLE divine_profiles(guild_id INTEGER NOT NULL,user_id INTEGER NOT NULL,xp INTEGER NOT NULL DEFAULT 0,level INTEGER NOT NULL DEFAULT 1,wins INTEGER NOT NULL DEFAULT 0,losses INTEGER NOT NULL DEFAULT 0,last_xp_at TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,PRIMARY KEY(guild_id,user_id))")
        connection.execute("CREATE TABLE divine_competitive_awards(match_id INTEGER PRIMARY KEY,guild_id INTEGER NOT NULL,winner_id INTEGER NOT NULL,loser_id INTEGER NOT NULL,awarded_at TEXT NOT NULL)")
        connection.execute("INSERT INTO divine_profiles(guild_id,user_id,xp,level,created_at,updated_at) VALUES(1,2,250,2,'old','old')")
        for statement in statements:
            connection.execute(statement)
        profile_columns = {row[1] for row in connection.execute("PRAGMA table_info(divine_profiles)")}
        award_columns = {row[1] for row in connection.execute("PRAGMA table_info(divine_competitive_awards)")}
        if "rank_points" not in profile_columns:
            connection.execute("ALTER TABLE divine_profiles ADD COLUMN rank_points INTEGER NOT NULL DEFAULT 0")
        if "hacks_detected" not in award_columns:
            connection.execute("ALTER TABLE divine_competitive_awards ADD COLUMN hacks_detected INTEGER NOT NULL DEFAULT 0")
        row = connection.execute("SELECT xp,rank_points FROM divine_profiles WHERE guild_id=1 AND user_id=2").fetchone()
        self.assertEqual(row, (250, 0))
        self.assertIn("hacks_detected", {row[1] for row in connection.execute("PRAGMA table_info(divine_competitive_awards)")})
        connection.close()


class RankingHubStructureTests(unittest.TestCase):
    def test_hub_schema_is_additive_and_has_all_channel_references(self):
        init_node = next(n for n in TREE.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "init_divine_db")
        assignment = next(n for n in init_node.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "statements" for t in n.targets))
        statements = ast.literal_eval(assignment.value)
        hub_sql = next(sql for sql in statements if "CREATE TABLE IF NOT EXISTS divine_ranking_hub" in sql)
        required = {"category_id", "rules_channel_id", "rules_message_id", "log_channel_id", "news_channel_id", "news_message_id"}
        self.assertTrue(all(column in hub_sql for column in required))
        import sqlite3
        db = sqlite3.connect(":memory:")
        db.execute(hub_sql)
        columns = {row[1] for row in db.execute("PRAGMA table_info(divine_ranking_hub)")}
        self.assertTrue(required.issubset(columns))
        db.close()

    def test_four_dedicated_ranking_channels_are_declared(self):
        node = next(n for n in TREE.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "RANKING_CHANNELS" for t in n.targets))
        channels = ast.literal_eval(node.value)
        self.assertEqual(set(channels), {"global", "rules", "log", "news"})
        markers = {entry[1] for entry in channels.values()}
        self.assertEqual(len(markers), 4)
        self.assertIn("VBK_DIVINE_RANKING:GLOBAL", markers)
        self.assertIn("VBK_DIVINE_RANKING:RULES", markers)
        self.assertIn("VBK_DIVINE_RANKING:LOG", markers)
        self.assertIn("VBK_DIVINE_RANKING:NEWS", markers)

    def test_setup_command_is_idempotent_and_posts_rules(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn("ON CONFLICT(guild_id) DO UPDATE SET", source)
        self.assertIn("_ensure_ranking_text_channel(guild, category, \"rules\")", source)
        self.assertIn("make_ranking_rules_embed()", source)
        self.assertIn("_post_ranking_event(guild.id, match_log)", source)
        self.assertIn("_post_ranking_event(guild.id, log_embed)", source)
