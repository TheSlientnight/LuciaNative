"""Bilingual display strings. Profiles, paths and game data are never translated."""
import locale
import os
from pathlib import Path
import tempfile

from translations import EN

LANGUAGES = ('auto', 'zh', 'en')


def system_language():
    """Use the Windows display language in preference to regional number formats."""
    if os.name == 'nt':
        try:
            import ctypes
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            if lang_id:
                return 'zh' if lang_id & 0x3ff == 4 else 'en'
        except (AttributeError, OSError):
            pass
    try:
        name = locale.getlocale()[0] or ''
    except (ValueError, TypeError):
        name = ''
    name = name.lower().replace('-', '_').split('_')[0]
    return 'zh' if name == 'zh' or name.startswith('chinese') else 'en'


def preference_file():
    base = os.environ.get('LOCALAPPDATA')
    if not base or not Path(base).is_absolute():
        return None
    return Path(base) / 'LuciaNative' / 'language.txt'


def preference():
    path = preference_file()
    if path is not None:
        try:
            with path.open('r', encoding='ascii') as stream:
                code = stream.read(16).strip()
                if code in LANGUAGES:
                    return code
        except (OSError, UnicodeError):
            pass
    return 'auto'


def remember(code):
    """Only called after an explicit selection, even on a portable install."""
    if code not in LANGUAGES:
        raise ValueError(code)
    path = preference_file()
    if path is None:
        return False
    temp = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', encoding='ascii',
                                         prefix='.language-', delete=False) as stream:
            temp = Path(stream.name)
            stream.write(code + '\n')
        temp.replace(path)
        return True
    except OSError:
        if temp:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
        return False


def resolve(code):
    return code if code in ('en', 'zh') else system_language()


class Message(str):
    """Keep existing Chinese diagnostics compatible with Python callers and JSON."""
    def __new__(cls, zh, en):
        obj = super().__new__(cls, zh)
        obj.en = en
        return obj

    def __getnewargs__(self):
        return str(self), self.en


def translate(value, language):
    if language == 'en':
        if isinstance(value, Message):
            return value.en
        return EN.get(value, value)
    return str(value)


def term(key):
    """Mark a nested UI term explicitly. Plain format arguments stay literal."""
    if isinstance(key, Message):
        return key
    return Message(key, EN[key])


def phrase(template, *fields):
    en_fields = (item.en if isinstance(item, Message) else item for item in fields)
    return Message(template.format(*fields), EN[template].format(*en_fields))
