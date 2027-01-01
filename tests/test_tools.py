import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.agent import tools


class YouTubeInputTests(unittest.TestCase):
    def test_extracts_supported_youtube_urls_and_ids(self):
        video_id = "abcdefghijk"

        self.assertEqual(tools._extract_youtube_video_id(video_id), video_id)
        self.assertEqual(
            tools._extract_youtube_video_id(f"https://www.youtube.com/watch?v={video_id}"),
            video_id,
        )
        self.assertEqual(
            tools._extract_youtube_video_id(f"https://youtu.be/{video_id}?feature=shared"),
            video_id,
        )

    def test_rejects_non_youtube_urls_and_invalid_video_ids(self):
        for value in (
            "http://127.0.0.1/file",
            "https://example.com/abcdefghijk",
            "not-a-video!",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                tools._extract_youtube_video_id(value)

    def test_transcript_tool_returns_validation_errors_as_json(self):
        result = json.loads(tools.get_youtube_transcript("https://example.com/video"))

        self.assertEqual(result["status"], "error")
        self.assertIn("YouTube", result["message"])

    def test_audio_download_logs_the_requesting_user(self):
        class FakeYoutubeDL:
            def __init__(self, options):
                self.options = options

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def extract_info(self, url, download):
                self.asserted_url = url
                return {"id": "abcdefghijk", "title": "sample", "duration": 12}

            def prepare_filename(self, info):
                output_path = Path(
                    self.options["outtmpl"]
                    .replace("%(title)s", "sample")
                    .replace("%(id)s", "abcdefghijk")
                    .replace("%(ext)s", "webm")
                )
                output_path.write_bytes(b"audio")
                return str(output_path)

        with tempfile.TemporaryDirectory() as temp_dir:
            with (
                patch.object(tools, "DOWNLOADS_DIR", temp_dir),
                patch.object(tools.yt_dlp, "YoutubeDL", FakeYoutubeDL),
                patch.object(tools, "log_media") as log_media,
            ):
                result = json.loads(
                    tools.download_youtube_audio(
                        "https://youtu.be/abcdefghijk",
                        user_id="telegram-user-1",
                    )
                )

        self.assertEqual(result["status"], "success")
        self.assertEqual(log_media.call_args.kwargs["user_id"], "telegram-user-1")


class CalendarInputTests(unittest.TestCase):
    def test_invalid_or_reversed_times_do_not_fall_back_to_now(self):
        with self.assertRaisesRegex(ValueError, "title must not be empty"):
            tools.schedule_calendar_event(" ", "2026-08-25 14:00", "2026-08-25 15:00")

        with self.assertRaisesRegex(ValueError, "Unable to parse date/time"):
            tools.schedule_calendar_event("Review", "not a date", "2026-08-25 15:00")

        with self.assertRaisesRegex(ValueError, "end_time must be later"):
            tools.schedule_calendar_event(
                "Review",
                "2026-08-25 15:00",
                "2026-08-25 14:00",
            )

    def test_missing_oauth_records_a_user_scoped_local_only_event(self):
        with (
            patch("src.agent.tools.os.path.exists", return_value=False),
            patch.object(tools, "log_event") as log_event,
        ):
            result = json.loads(
                tools.schedule_calendar_event(
                    "Review",
                    "2026-08-25 14:00",
                    "2026-08-25 15:00",
                    user_id="telegram-user-1",
                )
            )

        self.assertEqual(result["status"], "local_only")
        log_event.assert_called_once()
        self.assertEqual(log_event.call_args.kwargs["user_id"], "telegram-user-1")


if __name__ == "__main__":
    unittest.main()
