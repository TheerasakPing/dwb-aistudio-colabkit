"""HTTP route tests for project audio libraries."""
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.request import urlopen

import app


class ProjectAudioRouteTests(unittest.TestCase):
    def test_audio_tracks_route_accepts_valid_project_folder_without_shots_file(self):
        with tempfile.TemporaryDirectory(prefix="dwb-audio-route-") as temp:
            workspace = Path(temp)
            (workspace / "projects" / "empty-project").mkdir(parents=True)
            server = app.create_server(workspace, 0)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/api/boards/projects/empty-project/audio-tracks"
                with patch.object(app.review_cut, "audio_registry", return_value={}) as registry:
                    with urlopen(url, timeout=5) as response:
                        self.assertEqual(response.status, 200)
                        self.assertEqual(json.load(response), [])
                    registry.assert_called_once()
                    self.assertEqual(
                        registry.call_args.args[0].resolve(),
                        (workspace / "projects" / "empty-project").resolve(),
                    )
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
