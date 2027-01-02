"""Run with python -B -m unittest test_creator_profile from this directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
import struct
import unittest
import zlib
from zipfile import ZipFile, ZIP_DEFLATED

from creator_profile import load_profile, MAX_TEXT
from creator_index import _read_kit, KitError
from creator_preset import _value


MODEL = "97e7dfc2839b9c16"
LOOK = "s_f_y_aa_bartendernine1nine_00"
INI = f"picked=1\nsource_model={MODEL}\nsource_kit=BF7DBCEA\n"
CACHE = f"{MODEL} 0.942000\n3cd8ba84 44e21c90\n0729c39e 44e21c90\n"


def profile(lines):
    return f"# Modmee profile 2\n{lines}\n# End Modmee profile 2\n"


class CreatorProfileTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def write(self, name, data):
        p = self.folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data, encoding="utf-8-sig")
        return p

    def archive(self, files):
        p = self.folder / "example.zip"
        with ZipFile(p, "w", compression=ZIP_DEFLATED) as z:
            for name, contents in files.items():
                z.writestr(name, contents)
        return p

    def test_active_and_source_are_distinct(self):
        path = self.write("modmee_character.txt", profile(
            "size 0.992\nc 1D70BFC2 0.5100\nface head_w -0.06000\n"
            "wear 36 d86bd72a:44e21c90\nwearoff 36 1c755e0f:44e21c90\n"
            "wearbase 36 0729c39e:44e21c90\nwearwas 36 1c755e0f:44e21c90\n"
            "skin -29\nwarmth 16\nhaircol 0 1 210 4 72 0 45 70 85 0"))
        self.write("modmee.ini", INI)
        self.write(f"modmee_src_look_{MODEL}.txt", CACHE)
        self.write("modmee_world_d058819f.txt", "not a source")
        self.write("unrelated.txt", "x" * (MAX_TEXT + 1))
        p = load_profile(self.folder)
        self.assertEqual(p, load_profile(path))
        self.assertEqual((p["source"], p["kit"], p["variation"]), (MODEL, 0xBF7DBCEA, None))
        self.assertEqual(p["size"], .992)
        self.assertEqual(p["body"], {"1d70bfc2": .51})
        self.assertEqual(p["face"], {"head_w": -.06})
        self.assertEqual(p["wear"], {"36": [0xD86BD72A]})
        self.assertEqual(p["items"], [0x3CD8BA84, 0x0729C39E])
        for field in ("发色", "肤色", "妆容", "wearoff"):
            self.assertIn(field, " ".join(p["unmapped"]))

    def test_saved_does_not_guess_variation_from_name_or_active(self):
        self.write("modmee.ini", INI)
        saved = self.write("modmee_saved/character_d058819f_10.txt",
                           profile(f"# name 919 10\nlook {LOOK}\nsize 0.0"))
        result = load_profile(self.folder)
        self.assertEqual(result, load_profile(saved))
        self.assertEqual(result["name"], "919 10")
        self.assertEqual(result["look"], LOOK)
        self.assertEqual(result["source"], "")
        for key in ("kit", "variation", "size"):
            self.assertIsNone(result[key])
        self.write("modmee_saved/character_d058819f_11.txt", profile("size 0.9"))
        with self.assertRaisesRegex(ValueError, "多个角色"):
            load_profile(self.folder)

    def test_f5_name_before_profile_is_metadata(self):
        saved = "modmee_saved/character_d058819f_15.txt"
        payload = profile(f"look {LOOK}\nsize 0.9420\nwear 32 e763a3a8:44e21c90")
        plain = load_profile(self.write("plain.txt", payload))
        for prefix in ("# name Demo #10\n", "\n# NAME\tDemo #10\r\n",
                       "# Modmee character: imported test\n# name Demo #10\n"):
            with self.subTest(prefix=prefix):
                data = prefix + payload
                expected = dict(plain, name="Demo #10")
                self.assertEqual(load_profile(self.write(saved, data)), expected)
                self.assertEqual(load_profile(self.archive({saved: data})), expected)
        self.assertIsNone(plain["variation"])

    def test_slot_label_does_not_bypass_profile_checks(self):
        for bad in ("# name Example", "# name Demo\n# Modmee profile 2\nsize 1",
                    "# name Demo\nsize 1\n" + profile("size 1"),
                    "# names Demo\n" + profile("size 1"),
                    "# name Demo\n" + profile("who jason\nsize 1")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                load_profile(self.write("test.txt", bad))

    def test_annotated_export(self):
        p = self.write("standalone.txt", profile(
            f"# Source {MODEL}, kit bf7dbcea (919 10). For use with the same base.\n"
            f"look {LOOK}\nc fbc18785 0.39"))
        result = load_profile(p)
        self.assertEqual(result["kit"], 0xBF7DBCEA)
        self.assertIsNone(result["variation"])
        self.assertEqual(result["source"], MODEL)

    def test_shared_profile(self):
        p = self.write("custom.txt", "modmee character 1\nkind saved\nwho lucia\n"
                       f"sex female\nname 附加模型\nmodel {MODEL}\n---\nlook {LOOK}\n"
                       "variation 0x697a344f\nsize 0.990\nitem 0729c39e 44e21c90\n")
        result = load_profile(p)
        self.assertEqual(result["name"], "附加模型")
        self.assertIsNone(result["kit"])
        self.assertEqual(result["variation"], 0x697A344F)
        self.assertEqual(result["items"], [0x0729C39E])

    def test_zip_scopes_related_files_to_same_folder(self):
        z = self.archive({"pkg/modmee_character.txt": profile("size 1.02"),
                          "pkg/modmee.ini": INI,
                          f"pkg/modmee_people/modmee_person_{MODEL}.txt":
                              f"person {MODEL} 1.351770 0.942000\nitem 3cd8ba84 44e21c90\nsure 1\n",
                          "other/modmee.ini": "source_kit=bad",
                          "pkg/nested.zip": b"ignored"})
        result = load_profile(z)
        self.assertEqual(result["items"], [0x3CD8BA84])
        self.assertEqual(result["size"], 1.02)
        self.assertEqual(list(self.folder.iterdir()), [z])

    def test_confirmed_person_snapshot_reads_only_body_controls(self):
        data = (f"person {MODEL} 1.351770 0.942000\nitem 3cd8ba84 44e21c90\n"
                "dof 2267feeb 0.5\ndof 12345678 0.7\n")
        with self.assertRaisesRegex(ValueError, "未确认"):
            load_profile(self.write("person.txt", data))
        f = self.write(f"modmee_people/modmee_person_{MODEL}.txt", data + "sure 1\n")
        self.assertEqual(load_profile(f)["body"], {"2267feeb": .5})
        self.write("modmee.ini", INI)
        self.write("modmee_character.txt", profile("size 1.02\nc 2267feeb 0.4"))
        self.assertEqual(load_profile(self.folder)["body"], {"2267feeb": .4})

    def test_zip_rejects_unsafe_or_ambiguous_input(self):
        for files in ({"../data.txt": profile("size 1")},
                      {"x.txt": "a" * (MAX_TEXT + 1)},
                      {"a.txt": profile("size 1"), "A.txt": profile("size 2")},
                      {"a/modmee_character.txt": profile("size 1"),
                       "b/modmee_character.txt": profile("size 2")}):
            with self.subTest(names=tuple(files)), self.assertRaises(ValueError):
                load_profile(self.archive(files))

    def test_world_in_active_zip_comes_from_same_folder_only(self):
        snapshot = "# Modmee world 2 3495461279\nsize 0.992\n# End 1\n"
        entries = {"pkg/modmee_character.txt": profile("size 0.992"),
                   "other/modmee_world_d058819f.txt": "unrelated"}
        self.assertNotIn("_world_text", load_profile(self.archive(entries)))
        entries["pkg/modmee_world_d058819f.txt"] = snapshot.encode("utf-8-sig")
        self.assertEqual(load_profile(self.archive(entries))["_world_text"], snapshot)

    def test_reject_jason_data_including_body_only(self):
        for name in ("character_072b3ff4_1.txt", "modmee_character_072b3ff4.txt"):
            data = profile("size 1\nc 2267feeb 0.5")
            with self.assertRaisesRegex(ValueError, "杰森"):
                load_profile(self.write(name, data))
            with self.assertRaisesRegex(ValueError, "杰森"):
                load_profile(self.archive({name: data}))
        with self.assertRaisesRegex(ValueError, "杰森"):
            load_profile(self.write("shared.txt", "modmee character 1\nwho jason\n---\nsize 1"))

    def test_donor_table_in_later_page(self):
        head = bytearray(128)
        head[16:20] = b"0DRP"
        struct.pack_into("<I", head, 0x28, 0x50000060)
        struct.pack_into("<I", head, 0x38, 0x50000060)
        struct.pack_into("<H", head, 0x4c, 1)
        struct.pack_into("<III", head, 96, 0x12345678, 8, 0x50000080)
        payload = b"lastpage"
        for plain in (True, False):
            def page(data):
                if plain:
                    return data
                compressed = zlib.compress(data)
                return compressed + bytes((-len(compressed)) % 16)
            d = _read_kit(BytesIO(page(head) + page(payload)), 0, plain)
            self.assertEqual(d[128:], payload)
        with self.assertRaises(KitError):
            _read_kit(BytesIO(head), 0, True)

    def test_control_range(self):
        for value in (0., -.13, 1.5, 5.):
            self.assertEqual(_value("2267feeb", value), value)
        for value in (True, float("nan"), float("inf"), 1e-80, 12.):
            with self.assertRaises(ValueError):
                _value("2267feeb", value)

    def test_untrusted_fields_are_data(self):
        p = self.write("test.txt", profile("size 1.0\n# run hidden script\n"
                                           "include ../outside.txt\ncommand do_something"))
        result = load_profile(p)
        self.assertEqual(result["size"], 1.0)
        self.assertEqual(result["items"], [])
        self.assertFalse(any("outside" in x or "do_something" in x for x in result["unmapped"]))

    def test_reject_malformed_fields_and_unrelated_files(self):
        for bad in ("size 1e500", "size nan", "c 00000001 inf", "c foo 0.2",
                    "face ../test .2", "source_model ../../cache", "wear 1 123",
                    "kit 01234567\nkit 76543210", "size -1", "size 1\nsize 1.1",
                    "look a\nlook b", "c 00000001 1000", "c 00000001 1\nc 00000001 2",
                    "c 00000001", "wear", "item 00000001"):
            with self.subTest(line=bad), self.assertRaises(ValueError):
                load_profile(self.write("bad.txt", profile(bad)))
        for bad in ("# Modmee profile 2\nsize 1", "modmee outfit\nwear 22 f627ee5c:44e21c90",
                    "# Modmee world 2 3495461279\nsize 0.99\nitem 12345678 44e21c90"):
            with self.assertRaises(ValueError):
                load_profile(self.write("bad.txt", bad))

    def test_conflicting_source_ignored_nowhere(self):
        self.write("modmee_character.txt", profile("size 1.0"))
        self.write("modmee.ini", INI)
        self.write(f"modmee_src_look_{MODEL}.txt", CACHE.replace(MODEL, "0000000000000001"))
        with self.assertRaisesRegex(ValueError, "不一致"):
            load_profile(self.folder)


if __name__ == "__main__":
    unittest.main()
