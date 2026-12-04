import struct

from django.contrib.gis.db.backends.postgis.pgraster import from_pgraster
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase


class PostGISRasterTests(SimpleTestCase):
    def test_out_of_db_band(self):
        header = struct.pack("<BHHddddddiHH", 1, 0, 1, 1, 1, 0, 0, 0, 0, 4326, 1, 1)
        raster = (header + b"\x84\x00\x01raster.tif\x00").hex()
        with self.assertRaisesMessage(
            ValidationError, "Out-of-database raster bands are not supported."
        ):
            from_pgraster(raster)

    def test_unsupported_pixel_type(self):
        header = struct.pack("<BHHddddddiHH", 1, 0, 1, 1, 1, 0, 0, 0, 0, 4326, 1, 1)
        with self.assertRaisesMessage(
            ValidationError, "Unsupported PostGIS raster pixel type: 9."
        ):
            from_pgraster((header + b"\x09\x00\x00").hex())
