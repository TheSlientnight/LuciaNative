"""Eye binding regressions. Fixtures use synthetic values and no game assets."""
from pathlib import Path
import json
import os
import struct
import tempfile
import unittest

import bridge
import build_offline as b
import compiler
import exporter
import pair_height


def base_asset(drawable=0):
    asset = bytearray(184)
    struct.pack_into('<QQ', asset, 0, 0x44e21c90, drawable)
    for i in (40, 88, 112, 136, 160):
        struct.pack_into('<I', asset, i, 1)
    return bytes(asset)


class EyeBindingTests(unittest.TestCase):
    def setUp(self):
        self.labels = {'2d497cdb': ['f68e1ec3']}
        self.child = (123, struct.pack('<4I', b.EYE_KIND, 0xfcef23e3, 0, 0),
                      base_asset(), self.labels, bytes(24))
        self.tags = {'2a8cdb1d': ['ea24b45e'], **self.labels, '3a57a0fc': ['6d155a1b'],
                     'a9473ab4': ['ea24b45e'], 'e0e2074c': ['d7fa2e74']}
        self.parent = (b.EYE_ROOT, struct.pack('<4I', b.EYE_KIND, 0, 0xffffff, 0),
                       base_asset(123456), self.tags, bytes(24))

    def test_empty_override_inherits_own_parent(self):
        item = b.inherited_eye(self.child, self.parent)
        self.assertEqual(item[0], 123)
        self.assertEqual(struct.unpack('<4I', item[1]), (b.EYE_KIND, 0xfcef23e3, 0xffffff, 0))
        self.assertEqual(item[2], b'')
        self.assertEqual(item[3], {'2d497cdb': ['f68e1ec3'], '3a57a0fc': ['6d155a1b'],
                                   'a9473ab4': ['ea24b45e']})
        self.assertEqual(item[4], self.child[4])
        self.assertEqual(self.parent[2], base_asset(123456))
        self.assertEqual(self.child[2], base_asset())
        self.assertIs(b.inherited_eye(item, self.parent), item)

    def test_preserve_stock_explicit_and_partial_assets(self):
        # Lucia's own eye item has a selector as well as an empty asset.
        stock = (*self.child[:3], {**self.labels, 'a9473ab4': ['ea24b45e']}, self.child[4])
        self.assertIs(b.inherited_eye(stock, self.parent), stock)
        for field in (8, 16, 24, 32):
            asset = bytearray(base_asset())
            struct.pack_into('<Q', asset, field, 123456)
            child = (*self.child[:2], bytes(asset), *self.child[3:])
            with self.subTest(field=field):
                self.assertIs(b.inherited_eye(child, self.parent), child)

    def test_no_inference_from_incomplete_or_other_parent(self):
        for parent in ((0, *self.parent[1:]), (*self.parent[:2], base_asset(), *self.parent[3:]),
                       (*self.parent[:3], self.labels, self.parent[4]),
                       (*self.parent[:3], {**self.tags, '3a57a0fc': ['1c2b2213']}, self.parent[4])):
            with self.subTest(parent=parent):
                self.assertIs(b.inherited_eye(self.child, parent), self.child)


class EyeCardTests(unittest.TestCase):
    def test_original_eye_selection_is_explicit_per_card(self):
        job = dict(info=dict(source='0123456789abcdef', kit=123, variation=456),
                   summary=dict(size=.942, channels={'1d70bfc2': .51}))
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'look.json'
            default = bridge.card(job)
            self.assertNotIn('stock_eyes', default)
            p.write_text(json.dumps(default), encoding='utf8')
            self.assertFalse(bridge.load_profile(p)['stock_eyes'])
            job['summary']['stock_eyes'] = True
            self.assertEqual(bridge.card(job), {**default, 'stock_eyes': True})
            p.write_text(json.dumps(bridge.card(job)), encoding='utf8')
            self.assertTrue(bridge.load_profile(p)['stock_eyes'])
            for extra in ({'stock_eyes': 1}, {'stock_eyes': 'false'}, {'extra': True}):
                p.write_text(json.dumps({**default, **extra}), encoding='utf8')
                with self.subTest(extra=extra), self.assertRaises(ValueError):
                    bridge.load_profile(p)


@unittest.skipUnless(os.environ.get('LUCIA_TEST_GAME'), 'optional read-only game asset regression')
class EyePackageTests(unittest.TestCase):
    """Recreate #3 with a synthetic slot and verify the compressed output."""

    def test_selected_eyes_in_both_tables(self):
        game = Path(os.environ['LUCIA_TEST_GAME'])
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            slot = folder / 'character_d058819f_16.txt'
            slot.write_text('# Modmee profile 2\nlook s_f_y_aa_bartendernine1nine_00\n'
                            'full_look 97e7dfc2839b9c16\nsize 0.0000\n# End Modmee profile 2\n',
                            encoding='utf8')
            job = bridge.inspect(game, slot, 0)
            self.assertTrue(job['summary']['inherit_eyes'])
            self.assertEqual(job['summary']['eyes'], '9489247f')
            original = pair_height.read_stock()
            baseline = b.payload(original['items_PSIN'])
            ot, oi, ov = b.tables(baseline)
            model = b.payload(original['model_PSIN'])
            for stock in (False, True):
                with self.subTest(stock=stock):
                    job['summary']['stock_eyes'] = stock
                    package = folder / str(stock)
                    manifest = bridge.compile_job(job, package, lambda _: None)
                    data = exporter.readback(package, manifest['files'])
                    self.assertEqual(data['jason_PRD0'], original['jason_PRD0'])
                    self.assertEqual(manifest['eye_mode'], 'stock' if stock else 'inherited')
                    self.assertEqual(manifest['head'], 'a392aad2')
                    catalog = b.payload(data['items_PSIN'])
                    for buf in (data['lucia_PRD0'], catalog):
                        t, items, looks = b.tables(buf)
                        child = b.entry(buf, t, items[b.EYES])
                        parent = b.entry(buf, t, items[b.EYE_PARENT])
                        self.assertEqual(child[0], b.EYE_PARENT)
                        self.assertEqual(parent[0], b.EYE_ROOT)
                        if stock:
                            self.assertEqual(child, b.entry(baseline, ot, oi[b.EYES]))
                            self.assertEqual(parent, b.entry(baseline, ot, oi[b.EYE_PARENT]))
                        else:
                            self.assertEqual(child[2], b'')
                            self.assertEqual(child[3]['a9473ab4'], parent[3]['a9473ab4'])
                            self.assertEqual(parent, b.entry(compiler.DONOR, compiler.DS,
                                                             compiler.DI[0x21ac89bf]))
                            self.assertTrue(any(parent[2][8:16]))
                    db = b.tables(catalog)
                    for _, variant, _ in b.modvars(model, pair_height.JASON.model):
                        self.assertEqual(b.flatten(catalog, db, variant),
                                         b.flatten(baseline, (ot, oi, ov), variant))


if __name__ == '__main__':
    unittest.main()
