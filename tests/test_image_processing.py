"""Functional regression tests for the image pipeline."""
import asyncio
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from fastapi import HTTPException
from PIL import Image, features
from starlette.datastructures import UploadFile

from app import main
from app.storage import Storage
from app.tools import TOOLS, get_tool


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.storage = Storage(Path(tmp), 60, 60)
        self.enterContext(patch.object(main, "storage", self.storage))

    def upload(self, image, fmt="PNG", **opts):
        data = BytesIO()
        image.save(data, fmt, **opts)
        data.seek(0)
        file = UploadFile(data, filename="image." + fmt.lower())
        return asyncio.run(main.api_upload([file]))["files"][0]

    def run_tool(self, tool, *files, **params):
        ids = [f["id"] for f in files]
        return main.api_process(tool, main.ProcessRequest(files=ids, params=params))

    def image(self, tool, *files, **params):
        out = self.run_tool(tool, *files, **params)
        with Image.open(self.storage.resolve(out["id"])) as image:
            self.assertEqual(image.size, (out["width"], out["height"]))
            return image.copy()

    def test_all_default_tools_decode(self):
        for mode in ("RGB", "RGBA", "L", "LA", "P", "1", "I;16", "CMYK"):
            sample = self.upload(Image.new(mode, (64, 48)), "JPEG" if mode == "CMYK" else "PNG")
            for tool in TOOLS:
                with self.subTest(mode=mode, tool=tool.id):
                    if tool.output_type == "info":
                        self.assertTrue(self.run_tool(tool.id, sample)["data"])
                    elif tool.multi_input:
                        self.image(tool.id, sample, sample)
                    else:
                        self.image(tool.id, sample)

    def test_preview_only_downsamples(self):
        with patch.dict(main.config.processing, draft_threshold_pixels=100, preview_max_dimension=40):
            sample = self.upload(Image.new("RGB", (400, 200)), "JPEG")
            self.assertTrue(sample["url"].startswith("/preview/"))
            with Image.open(BytesIO(main.preview_file(sample["id"]).body)) as preview:
                self.assertEqual(preview.size, (40, 20))
            self.assertEqual(self.image("flip", sample).size, (400, 200))
            self.assertEqual(self.image("crop", sample, x=350, width=50).size, (50, 200))
            self.assertEqual(self.run_tool("info", sample)["data"]["宽度"], 400)

    def test_orientation_and_metadata(self):
        exif = Image.Exif()
        exif[274] = 6
        exif[306] = "2024:03:01 12:00:00"
        exif[34665] = {40962: 80, 40963: 40, 36867: "2023:01:01 10:00:00"}
        sample = self.upload(Image.new("RGB", (80, 40)), "JPEG", exif=exif)
        self.assertEqual((sample["width"], sample["height"]), (40, 80))
        out = self.image("convert", sample)
        self.assertEqual(out.size, (40, 80))
        self.assertEqual(out.getexif().get(274, 1), 1)
        fields = self.run_tool("info", sample)["data"]["EXIF"]
        self.assertEqual((fields["像素宽"], fields["像素高"]), ("80", "40"))
        self.assertEqual(fields["修改时间"], exif[306])
        self.assertEqual(fields["拍摄时间"], exif[34665][36867])

    def test_missing_zip_entry_fails_whole_request(self):
        fid = self.storage.save_result(Image.new("RGB", (2, 2)))
        with self.assertRaises(HTTPException) as error:
            main.api_zip(main.ZipRequest(files=[fid, "0"*32 + ".png"]))
        self.assertEqual(error.exception.status_code, 400)
        self.assertFalse(list(self.storage.results.glob("*.zip")))
        with ZipFile(self.storage.resolve(self.storage.make_zip([fid, fid]))) as archive:
            self.assertEqual(archive.namelist(), [fid])

    def test_ico_and_pdf(self):
        small = self.upload(Image.new("RGB", (8, 8)))
        self.assertEqual(self.image("convert", small, format="ICO").size, (8, 8))
        source = self.upload(Image.new("RGB", (600, 300)))
        self.assertEqual(self.image("convert", source, format="ICO").size, (256, 128))
        pdf = self.run_tool("convert", source, format="PDF")
        self.assertIsNone(pdf["preview_url"])
        data = self.storage.resolve(pdf["id"]).read_bytes()
        self.assertTrue(data.startswith(b"%PDF"))
        with self.assertRaises(HTTPException) as error:
            asyncio.run(main.api_upload([UploadFile(BytesIO(data), filename="out.pdf")]))
        self.assertEqual(error.exception.status_code, 415)

    def test_frame_order_and_timing(self):
        sample = self.upload(Image.new("RGB", (32, 32), "red"), "GIF", save_all=True,
                             append_images=[Image.new("RGB", (32, 32), "blue")],
                             duration=[120, 240], loop=3)
        for fmt in ("GIF", "PNG", "WebP", "AVIF", "TIFF"):
            with self.subTest(fmt=fmt):
                out = self.run_tool("convert", sample, format=fmt)
                with Image.open(self.storage.resolve(out["id"])) as im:
                    self.assertEqual(im.n_frames, 2)
                    if fmt in ("GIF", "PNG", "WebP"):
                        self.assertEqual(im.info["loop"], 3)
                    for i in range(2):
                        im.seek(i)
                        im.load()
                        self.assertGreater(im.convert("RGB").getpixel((5, 5))[2*i], 240)
                        if fmt != "TIFF":
                            self.assertEqual(im.info["duration"], [120, 240][i])

    def test_resize_and_gray_rotation(self):
        for mode in ("L", "LA"):
            source = self.upload(Image.new(mode, (80, 40)))
            self.assertEqual(self.image("resize", source, width=0, height=20).size, (40, 20))
            self.assertGreater(self.image("rotate", source, angle=45).height, 40)

    def test_alpha_compositing(self):
        black = self.upload(Image.new("RGBA", (400, 200), "black"))
        red = self.upload(Image.new("RGB", (80, 40), "red"))
        logo = self.image("image_watermark", black, red, opacity=50, position="cc")
        self.assertEqual(logo.getpixel((200, 100)), (127, 0, 0, 255))
        text = self.image("text_watermark", black, text="M", opacity=50, font="default")
        self.assertEqual(text.getextrema()[0][1], 127)
        sample = self.upload(Image.new("RGBA", (40, 40), (5, 30, 90, 64)))
        self.assertEqual(self.image("border", sample, radius=5).getpixel((20, 20))[3], 64)

    def test_color_operations_keep_alpha(self):
        im = Image.new("RGBA", (3, 1))
        im.putdata([(20, 40, 90, a) for a in (0, 64, 255)])
        source = self.upload(im)
        for tool in TOOLS:
            if tool.category == "adjust":
                with self.subTest(tool=tool.id):
                    params = {"gamma": 2} if tool.id == "gamma" else {}
                    result = self.image(tool.id, source, **params)
                    self.assertEqual(result.getchannel("A").tobytes(), bytes([0, 64, 255]))

    def test_transparent_palette_and_color_key(self):
        pal = Image.new("RGB", (16, 16), "red").convert("P", palette=Image.Palette.ADAPTIVE)
        sample = self.upload(pal, transparency=0)
        for ch, value in (("R", 255), ("A", 0)):
            channel = self.image("extract_channel", sample, channel=ch)
            self.assertEqual(channel.getpixel((0, 0)), value)
        for mode, key in (("RGB", (0, 0, 0)), ("L", 0)):
            source = self.upload(Image.new(mode, (16, 16)), transparency=key)
            self.assertEqual(self.image("convert", source, format="JPEG").getpixel((0, 0)), (255,)*3)

    def test_quantize_options(self):
        source = self.upload(Image.linear_gradient("L").convert("RGB"))
        params = {p.key: p.options for p in get_tool("quantize").params}
        self.assertEqual("LIBIMAGEQUANT" in params["method"], features.check_feature("libimagequant"))
        outputs = [self.image("quantize", source, colors=2, dither=d) for d in params["dither"]]
        self.assertEqual(len({out.tobytes() for out in outputs}), 2)
        for out in outputs:
            self.assertEqual(len(out.getcolors()), 2)
