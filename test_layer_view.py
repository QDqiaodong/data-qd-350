import tarfile
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from demo import write_layer
from layer_view import LayerView, UnsupportedLayer


class LayerTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.base = self.root / 'base.tar'
        self.top = self.root / 'top.tar'

    def test_whiteout_and_opaque_directory_affect_lower_layers_only(self):
        write_layer(self.base, [('etc/removed', b'old'), ('etc/live', b'v1'),
                                ('cache/lower', b'old data'), ('keep', b'base')])
        write_layer(self.top, [('cache/local', b'new data'), ('cache/.wh..wh..opq', b''),
                               ('etc/.wh.removed', b''), ('etc/live', b'v2')])
        view = LayerView([self.base, self.top])
        self.assertEqual(view.files(), ('cache/local', 'etc/live', 'keep'))
        self.assertEqual(view.read('cache/local'), b'new data')
        self.assertEqual(view.read('etc/live'), b'v2')
        for name in ('etc/removed', 'cache/lower'):
            with self.assertRaises(FileNotFoundError):
                view.read(name)
        self.assertEqual(LayerView([self.base]).read('cache/lower'), b'old data')

    def test_path_type_replacement_and_special_entries(self):
        write_layer(self.base, [('a/child', b'base'), ('b', b'base')])
        write_layer(self.top, [('a', b'upper'), ('b/child', b'upper')])
        view = LayerView([self.base, self.top])
        self.assertEqual(view.files(), ('a', 'b/child'))
        self.assertEqual(view.read('a'), b'upper')
        with tarfile.open(self.top, 'w') as archive:
            link = tarfile.TarInfo('link')
            link.type = tarfile.SYMTYPE
            link.linkname = 'a'
            archive.addfile(link)
        with self.assertRaisesRegex(UnsupportedLayer, 'unsupported entry'):
            LayerView([self.base, self.top])
        self.assertEqual(view.read('a'), b'upper')
