import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTIONS_SOURCE = ROOT / "ai_actions.py"
TREE = ast.parse(ACTIONS_SOURCE.read_text(encoding="utf-8"))


def load_role_intent_detector():
    nodes = []
    for node in TREE.body:
        if isinstance(node, ast.Assign):
            names = [target.id for target in node.targets if isinstance(target, ast.Name)]
            if any(name in {"_ROLE_DELETE_INTENT", "_ROLE_DELETE_NEGATION"} for name in names):
                nodes.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name == "is_role_deletion_intent":
            nodes.append(node)
    namespace = {"re": re}
    module = ast.Module(body=nodes, type_ignores=[])
    exec(compile(module, str(ACTIONS_SOURCE), "exec"), namespace)
    return namespace["is_role_deletion_intent"]


class RoleMentionIntentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.detect = staticmethod(load_role_intent_detector())

    def test_spanish_delete_commands(self):
        self.assertTrue(self.detect("Eliminá el rol <@&123456789012345678>"))
        self.assertTrue(self.detect("Podés borrar el rol <@&123456789012345678>?"))
        self.assertTrue(self.detect("Quitá este rol <@&123456789012345678>"))

    def test_non_destructive_or_negated_text(self):
        self.assertFalse(self.detect("¿Qué permisos tiene <@&123456789012345678>?"))
        self.assertFalse(self.detect("No elimines el rol <@&123456789012345678>"))
        self.assertFalse(self.detect("Nunca borres ese rol"))
        self.assertFalse(self.detect("No quiero eliminar el rol <@&123456789012345678>"))
        self.assertFalse(self.detect("¿Qué pasa si elimino el rol <@&123456789012345678>?"))

    def test_member_context_requires_explicit_discord_mention(self):
        source = (ROOT / "ai_member_context.py").read_text(encoding="utf-8")
        self.assertIn("_MEMBER_MENTION_RE", source)
        self.assertIn(r"\d{15,22}", source)
        self.assertIn("guild.fetch_member(user_id)", source)
        self.assertIn("No hay contribuciones", source)

    def test_public_member_context_includes_safe_diOS_actions(self):
        source = (ROOT / "ai_member_context.py").read_text(encoding="utf-8")
        self.assertIn("admin_actions = await fetchall(", source)
        self.assertIn("'ai:create_text_channel'", source)
        self.assertIn("'ai:post_embed'", source)
        self.assertIn("Acción administrativa registrada", source)
        self.assertNotIn("if staff_view:\n            admin_actions = await fetchall", source)

    def test_role_deletion_requires_confirmation_and_server_permissions(self):
        source = ACTIONS_SOURCE.read_text(encoding="utf-8")
        self.assertIn("class RoleDeletionConfirmationView", source)
        self.assertIn('_require_actor_permission(actor, guild, "manage_roles")', source)
        self.assertIn("await role.delete(reason=", source)
        self.assertIn("Confirmar eliminación", source)
        self.assertIn("role.managed", source)

    def test_private_memory_and_staff_notes_are_not_loaded_for_other_members(self):
        source = (ROOT / "ai_member_context.py").read_text(encoding="utf-8")
        self.assertNotIn("ai_memory", source)
        self.assertNotIn("SELECT * FROM sanctions", source)
        self.assertNotIn("SELECT * FROM evaluations", source)


if __name__ == "__main__":
    unittest.main()

class GroqRateLimitRetryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ROOT / "ai_core.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        function = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "_groq_retry_delay"
        )
        namespace = {"re": re, "Any": object}
        module = ast.Module(body=[function], type_ignores=[])
        exec(compile(module, str(source), "exec"), namespace)
        cls.retry_delay = staticmethod(namespace["_groq_retry_delay"])

    def test_reads_groq_body_retry_seconds(self):
        delay = self.retry_delay({}, '{"message":"Please try again in 14.2875s"}', 0)
        self.assertAlmostEqual(delay, 14.2875)

    def test_reads_retry_after_header(self):
        self.assertEqual(self.retry_delay({"Retry-After": "8"}, "", 0), 8.0)

    def test_caps_extreme_retry_time(self):
        self.assertEqual(self.retry_delay({}, "try again in 999s", 0), 35.0)

    def test_uses_backoff_when_provider_omits_retry_time(self):
        self.assertEqual(self.retry_delay({}, "rate limited", 1), 6.0)

    def test_request_is_serialized_and_retried(self):
        source = (ROOT / "ai_core.py").read_text(encoding="utf-8")
        self.assertIn("async with _GROQ_REQUEST_LOCK", source)
        self.assertIn("if response.status == 429", source)
        self.assertIn("GROQ_RATE_LIMIT", source)
        self.assertIn('MAX_COMPLETION_TOKENS = _bounded_env_int("DIOS_AI_MAX_COMPLETION_TOKENS", 650, 300, 900)', source)

