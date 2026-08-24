from __future__ import annotations

import asyncio
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException
from PIL import Image
from starlette.datastructures import UploadFile

from app import main
from app.processors.adjust import apply_autocontrast
from app.storage import Storage
from app.tools import get_tool


class RegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.previous_storage = main.storage
        main.storage = Storage(Path(self.tempdir.name), ttl_seconds=60, cleanup_interval=60)

    def tearDown(self) -> None:
        main.storage = self.previous_storage
        self.tempdir.cleanup()

    def test_invalid_upload_is_not_saved(self) -> None:
        upload = UploadFile(BytesIO(b"not an image"), filename="broken.png")
        with self.assertRaises(HTTPException) as context:
            asyncio.run(main.api_upload([upload]))
        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(list(main.storage.uploads.iterdir()), [])

    def test_zip_requires_result_files(self) -> None:
        with self.assertRaises(HTTPException) as context:
            main.api_zip(main.ZipRequest(files=["0" * 32 + ".png"]))
        self.assertEqual(context.exception.status_code, 400)

    def test_numeric_parameters_must_be_finite_and_in_range(self) -> None:
        tool = get_tool("resize")
        self.assertIsNotNone(tool)
        for value in ("nan", "inf", "20001"):
            with self.assertRaises(HTTPException) as context:
                main._coerce(tool, {"width": value})  # type: ignore[arg-type]
            self.assertEqual(context.exception.status_code, 422)

    def test_autocontrast_preserves_rgba_alpha(self) -> None:
        image = Image.new("RGBA", (2, 1))
        image.putdata([(5, 10, 15, 0), (240, 245, 250, 173)])
        result = apply_autocontrast(image, {"cutoff": 0})
        self.assertEqual(result.mode, "RGBA")
        self.assertEqual(result.getchannel("A").getpixel((0, 0)), 0)
        self.assertEqual(result.getchannel("A").getpixel((1, 0)), 173)


if __name__ == "__main__":
    unittest.main()
