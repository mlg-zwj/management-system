import subprocess
import sys
import textwrap
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


class AiSkillToolModelTestCase(unittest.TestCase):
    def test_import_does_not_emit_schema_shadow_warning_and_keeps_schema_alias(self):
        script = textwrap.dedent(
            f"""
            import sys
            import warnings

            sys.path.insert(0, {str(BACKEND_ROOT)!r})
            warnings.filterwarnings(
                'error',
                message=r'Field name "schema".*shadows an attribute.*',
                category=UserWarning,
            )

            from module_ai.entity.vo.ai_skill_vo import AiSkillToolModel

            payload = AiSkillToolModel(
                skillCode='contract_data',
                toolCode='query_contracts',
                schema={{'type': 'object'}},
            ).model_dump(by_alias=True)

            assert payload['schema'] == {{'type': 'object'}}
            """
        )

        result = subprocess.run([sys.executable, '-c', script], capture_output=True, text=True)

        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
