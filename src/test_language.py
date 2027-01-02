"""Offline regression tests. No installed game, real user settings or ModMee required."""
import ast
import json
import os
from pathlib import Path
import re
from string import Formatter
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import bridge
import creator_profile
import i18n
from i18n import phrase, term, translate
import main


class TestLanguage(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        pref = patch.dict(os.environ, LOCALAPPDATA=temp.name)
        pref.start()
        self.addCleanup(pref.stop)

    def test_choice_is_per_user_and_auto_resolves_again(self):
        with patch('i18n.system_language', return_value='zh'):
            self.assertEqual(i18n.resolve(i18n.preference()), 'zh')
            self.assertFalse(i18n.preference_file().exists())
            self.assertTrue(i18n.remember('en'))
            self.assertEqual(i18n.resolve(i18n.preference()), 'en')
            self.assertTrue(i18n.remember('auto'))
            self.assertEqual(i18n.resolve(i18n.preference()), 'zh')
        with patch('i18n.system_language', return_value='en'):
            self.assertEqual(i18n.resolve(i18n.preference()), 'en')
            self.assertTrue(i18n.remember('zh'))
            self.assertEqual(i18n.resolve(i18n.preference()), 'zh')
        self.assertEqual(list(i18n.preference_file().parent.iterdir()), [i18n.preference_file()])

    def test_missing_corrupt_or_unwritable_settings(self):
        p = i18n.preference_file()
        p.parent.mkdir()
        for value in (b'bad', b'\xff', b'', b'zh-CN'):
            p.write_bytes(value)
            self.assertEqual(i18n.preference(), 'auto')
        p.write_bytes(b'zh')
        with patch.object(Path, 'replace', side_effect=PermissionError):
            self.assertFalse(i18n.remember('en'))
        self.assertEqual(i18n.preference(), 'zh')
        self.assertEqual(list(p.parent.iterdir()), [p])
        with patch.dict(os.environ, LOCALAPPDATA=''):
            self.assertEqual(i18n.preference(), 'auto')
            self.assertFalse(i18n.remember('en'))

    @unittest.skipUnless(os.name == 'nt', 'Windows UI language')
    def test_windows_ui_language_uses_primary_language_id(self):
        for code, expected in [(0x0804, 'zh'), (0x0404, 'zh'), (0x0c04, 'zh'),
                               (0x7c04, 'zh'), (0x0409, 'en'), (0x0411, 'en')]:
            with patch('ctypes.windll.kernel32.GetUserDefaultUILanguage', return_value=code):
                self.assertEqual(i18n.system_language(), expected)

    def test_message_fields_and_user_content(self):
        def fields(s):
            return sorted((x, spec, conv) for _, x, spec, conv in Formatter().parse(s) if x is not None)
        for key, value in i18n.EN.items():
            self.assertEqual(fields(key), fields(value), key)
            self.assertTrue(value.strip())
            if key != '简体中文':
                self.assertNotRegex(value, '[一-龥]', key)
        message = phrase('已保存分享卡   {0}', '露西亚')
        self.assertEqual(translate(message, 'en'), 'Share card saved   露西亚')
        self.assertEqual(translate(term('露西亚'), 'en'), 'Lucia')
        self.assertEqual(json.loads(json.dumps(message)), str(message))
        self.assertEqual(translate(main.explain(ValueError(message)), 'en'), message.en)

    def test_visible_messages_have_translations(self):
        # Report-only evidence, the bilingual export README and an internal
        # fallback profile name are data, not controls or user-facing diagnostics.
        for p in Path(__file__).parent.glob('*.py'):
            if p.stem in ('i18n', 'translations') or p.stem.startswith('test'):
                continue
            tree = ast.parse(p.read_text('utf-8-sig'))
            evidence = set()
            if p.stem in ('creator_index', 'world_source'):
                for assign in ast.walk(tree):
                    if isinstance(assign, (ast.Assign, ast.AugAssign)):
                        targets = assign.targets if isinstance(assign, ast.Assign) else [assign.target]
                        if any(ast.unparse(t) in ('evidence', "result['evidence']") for t in targets):
                            evidence.update(ast.walk(assign.value))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                    continue
                value = node.value
                if node in evidence or not re.search('[一-龥]', value):
                    continue
                if p.stem == 'bridge' and (value == '当前 ModMee 角色' or value.startswith('For matching 1.0.2.1')):
                    continue
                self.assertIn(value, i18n.EN, f'{p.name}:{node.lineno}')

    def test_notes_and_validation_messages(self):
        f = self.folder / '角色.txt'
        f.write_text('# Modmee profile 2\nsize .960\nskin 1\nface head_w 0.1\n'
                     'haircol 0 1 210 4 72 0 45 70 85 0\n# End Modmee profile 2\n', encoding='utf8')
        notes = creator_profile.load_profile(f)['unmapped']
        self.assertIn('肤色', ' '.join(notes))
        english = ' '.join(translate(note, 'en') for note in notes)
        self.assertIn('Skin tone (skin)', english)
        self.assertIn('Face sliders', english)
        self.assertNotRegex(english, '[一-龥]')
        with self.assertRaises(ValueError) as errors:
            main.current_file(self.folder)
        self.assertIn('No active ModMee', translate(main.explain(errors.exception), 'en'))

    def test_body_preview_and_cli_preserve_data(self):
        job = dict(mode='body', installed_sizes=(.96, 1.03), keep_lucia=True,
                   supplied={'1d70bfc2': .51}, summary=dict(size=.96, manual=1,
                   channels={'1d70bfc2': .51}, notes=['身高数值不受支持。']))
        original = bridge.card(job)
        args = SimpleNamespace(game='game', profile='demo', variant=None, body=True,
                               vodka=None, export=None, card=None, language='en')
        with patch('bridge.inspect', return_value=job):
            en = main.run_cli(args)
            args.language = 'zh'
            zh = main.run_cli(args)
        self.assertIn('Jason stays at 1.030', en['preview'])
        self.assertIn('Unsupported height scale', en['preview'])
        self.assertIn('杰森保持 1.030', zh['preview'])
        self.assertEqual(bridge.card(job), original)
        self.assertFalse(i18n.preference_file().exists())

    def test_live_switch_keeps_current_selection_and_height(self):
        import tkinter as tk
        import desktop
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        root.withdraw()
        self.addCleanup(root.destroy)
        ui = desktop.Window(root, SimpleNamespace(ui_check=True, language='zh', game='game',
                                                vodka='vodka', body=False, initial=None))
        ui.source = self.folder / '露西亚.txt'
        ui.source_path.set(str(ui.source))
        ui.received({'choices': [{'index': 10, 'kit': 123}]})
        ui.language_box.current(2)
        ui.change_language()
        self.assertEqual(ui.variant.get(), 'Select variant')
        self.assertIn('model name', ui.preview_text.get('1.0', 'end'))
        ui.reset()
        job = dict(info=dict(name='sample', index=10, kit=123), installed_sizes=(.96, 1.03),
                   summary=dict(size=.97, head='head', eyes='eyes', inherit_eyes=True, manual=1, matched_world=0,
                                channels={'1d70bfc2': .51}, makeup=[], notes=[]))
        ui.received(job)
        self.assertTrue(ui.keep.get())
        self.assertEqual(job['summary']['size'], .96)
        self.assertIn('empty override', ui.preview_text.get('1.0', 'end'))
        self.assertFalse(ui.stock_eyes.get())
        ui.eye_button.invoke()
        self.assertTrue(job['summary']['stock_eyes'])
        self.assertIn('9b098d4e', ui.preview_text.get('1.0', 'end'))
        with patch('bridge.inspect', side_effect=AssertionError('unexpected reload')):
            for idx, code, label, heading in [(1, 'zh', '生成并安装', '原型 #10'),
                                               (2, 'en', 'Build and install', 'Variant #10')]:
                ui.language_box.current(idx)
                ui.change_language()
                self.assertEqual(i18n.preference(), code)
                self.assertIs(ui.job, job)
                self.assertEqual(ui.apply.cget('text'), label)
                self.assertIn(heading, ui.title.cget('text'))
                self.assertEqual(ui.source_path.get(), str(ui.source))
                self.assertTrue(ui.keep.get())
                self.assertTrue(ui.stock_eyes.get())
                self.assertEqual(job['summary']['size'], .96)
        ui.eye_button.invoke()
        self.assertIn('empty override', ui.preview_text.get('1.0', 'end'))
        self.assertEqual(job['summary']['eyes'], 'eyes')
        ui.reset()
        self.assertFalse(ui.stock_eyes.get())
        self.assertFalse(ui.eye_button.winfo_manager())
        before = len(ui.labels)
        panel = ui.open_heights(dict(sizes=(.96, 1.03)))
        panel.fields[0].set('9')
        self.assertIn('Enter 0.942', panel.hint.cget('text'))
        self.assertEqual(panel.save.cget('state'), 'disabled')
        panel.win.destroy()
        self.assertEqual(len(ui.labels), before)
        ui.busy = True
        ui.enabled()
        self.assertEqual(str(ui.language_box.cget('state')), 'disabled')


if __name__ == '__main__':
    unittest.main()
