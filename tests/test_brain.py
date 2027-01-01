import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.agent import brain


class ProcessUserIntentTests(unittest.TestCase):
    def test_user_id_is_forwarded_to_user_scoped_tools_and_media_queries(self):
        calls = []

        def fake_tool(**kwargs):
            calls.append(kwargs)
            return json.dumps({"status": "success"})

        tool_call = SimpleNamespace(
            id="call-1",
            function=SimpleNamespace(
                name="download_youtube_audio",
                arguments=json.dumps(
                    {
                        "url": "https://youtu.be/abcdefghijk",
                        "user_id": "untrusted-tool-argument",
                    }
                ),
            ),
        )
        responses = [
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content=None, tool_calls=[tool_call])
                    )
                ]
            ),
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="Done.", tool_calls=None)
                    )
                ]
            ),
        ]

        class FakeOpenAI:
            def __init__(self, api_key):
                self.chat = SimpleNamespace(
                    completions=SimpleNamespace(create=lambda **kwargs: responses.pop(0))
                )

        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=False),
            patch.object(brain, "OpenAI", FakeOpenAI),
            patch.object(
                brain,
                "TOOL_MAPPING",
                {"download_youtube_audio": fake_tool},
            ),
            patch.object(brain, "get_chat_history", return_value=[]),
            patch.object(brain, "get_media_files", return_value=[]) as get_media_files,
        ):
            response = brain.process_user_intent(
                "Download this video",
                user_id="telegram-user-1",
                platform="telegram",
            )

        self.assertEqual(response.text, "Done.")
        self.assertEqual(calls[0]["user_id"], "telegram-user-1")
        self.assertEqual(get_media_files.call_args_list[0].kwargs["user_id"], "telegram-user-1")
        self.assertEqual(get_media_files.call_args_list[1].kwargs["user_id"], "telegram-user-1")


if __name__ == "__main__":
    unittest.main()
