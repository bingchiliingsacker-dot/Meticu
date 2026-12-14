from pathlib import Path
import json
import sys
import os
from _logger import log

def _default_path() -> Path:
    if sys.platform == 'win32':
        return Path.home() / 'Downloads'

    if sys.platform == 'android' or Path('/storage/emulated/0').exists():
        return Path('/storage/emulated/0') / 'Download'

    # Linux/macOS: honor XDG if set, else fall back to ~/Downloads

    xdg = os.environ.get('XDG_DOWNLOAD_DIR')
    return Path(xdg) if xdg else Path.home() / 'Downloads'


PATH = _default_path()
PATH.mkdir(parents=True, exist_ok=True)

class CreateParsable:
    def __init__(self, syntax):
        self.syntax = syntax

    def parse_letter(self, stdout=False) -> list[str]:
        output = []

        for s in self.syntax:
            if s == ' ':
                continue

            output.append(s)

        if stdout:
            log._stdout(output)

        return output

    def parse_word(self, stdout=False) -> list[str]:
        output = []
        word = ''

        for s in self.syntax:
            if s == ' ':
                if word:
                    output.append(word)
                    word = ''
                continue

            word += s

        if word:
            output.append(word)

        if stdout:
            log._stdout(output)

        return output

    def parse_token(self, stdout=False, split_on='') -> list:
            output = []
            word = ''
            s = self.syntax

            def flush():
                nonlocal word

                if word:
                    try:
                        output.append(int(word))
                    except ValueError:
                        try:
                            output.append(float(word))
                        except ValueError:
                            output.append(word)

                word = ''

            i = 0

            while i < len(s):
                ch = s[i]

                if ch == split_on:
                    flush()
                    i += 1
                    continue

                if ch == '-' and i + 1 < len(s):
                    next_char = s[i + 1]

                    if (
                        next_char.isdigit()
                        or next_char == '-'
                    ) and (
                        not word
                        and (
                            not output
                            or (
                                isinstance(output[-1], str)
                                and output[-1] in '()+-*/%'
                            )
                        )
                    ):
                        word += ch
                        i += 1
                        continue

                if ch in '()+-*/%':
                    flush()

                    if s[i:i + 2] in ('**', '//'):
                        output.append(s[i:i + 2])
                        i += 2
                    else:
                        output.append(ch)
                        i += 1

                    continue

                word += ch
                i += 1

            flush()

            i = 0

            while i < len(output) - 1:
                if (
                    isinstance(output[i], (int, float))
                    and output[i] < 0
                    and output[i + 1] == '**'
                ):
                    output[i:i + 1] = ['-', abs(output[i])]

                i += 1

            if stdout:
                log._stdout(output)

            return output

    def parse_kwargs(
            self,
            save_json: bool = False,
            stdout: bool = False,
            stderr: bool = False
    ) -> dict:

        if self.syntax.find('=') == -1:
            if stderr:
                log._stderr(
                    '💥 SciMatic failed [Scm-].'
                )
            raise ValueError(
                f"Text invalid: '=' expected, got '{self.syntax}'."
            )

        value = ''
        key = ''
        output = {}
        equal = False
        quoted = False

        for s in self.syntax:
            if s == '"' and not quoted:
                quoted = True
                continue

            elif s == '"' and quoted:
                quoted = False
                continue

            if s == '=':
                if not key:
                    raise KeyError('Expected key argument, got None.')
                else:
                    equal = True
                    continue

            if s == '"':
                quoted = True

            if s == ' ' and not quoted:
                if not value:
                    output[key] = None
                else:
                    try:
                        val_num = int(value)
                    except ValueError:
                        try:
                            val_num = float(value)
                        except ValueError:
                            output[key] = value
                            key = ''
                            value = ''
                            equal = False
                            continue

                    output[key] = val_num

                key = ''
                value = ''
                val_num = 0
                equal = False
                continue

            if not equal:
                key += s
            else:
                value += s

        if key:
            if not value:
                output[key] = None
            else:
                try:
                    val_num = int(value)
                    output[key] = val_num
                except ValueError:
                    try:
                        val_num = float(value)
                        output[key] = val_num
                    except ValueError:
                        output[key] = value

        if 'json' not in output and save_json:
            raise ValueError('No json key argument given.')

        if 'json' in output and save_json:
            if output['json'] is None:
                print('Tip: File cannot be None.')
                print('No JSON file found.')
                raise FileNotFoundError(
                    'Key argument json does not have a file.'
                )

            location = PATH / output['json']

            if not location.exists():
                location.touch()

            with location.open('w') as f:
                del output['json']
                json.dump(output, f)

        if stdout:
            log._stdout(output)

        return output