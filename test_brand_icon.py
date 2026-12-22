"""Confere os formatos de ícone usados pelo cabeçalho e pelo Windows."""
from pathlib import Path
import unittest
from PIL import Image


class BrandIconTests(unittest.TestCase):
    def test_icon_has_all_expected_rgba_sizes(self):
        with Image.open(Path(__file__).parent / "assets" / "docorganizer.ico") as icon:
            sizes = {(n, n) for n in (16, 24, 32, 48, 64, 128, 256)}
            self.assertEqual(icon.ico.sizes(), sizes)
            for size in sizes:
                image = icon.ico.getimage(size)
                self.assertEqual(image.size, size)
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.getpixel((0, 0))[3], 0)


if __name__ == "__main__":
    unittest.main()
