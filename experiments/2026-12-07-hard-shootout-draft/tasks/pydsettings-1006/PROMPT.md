You are working in a checkout of the open-source repository pydantic/pydantic-settings, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: Named union aliases do not preserve inline union environment parsing

## Description

A named union type alias does not consistently follow the equivalent inline union's environment parsing.

Correction to the original report: on current main (`a85e7ffc627e8e925426123aefe22561f8ed4786`), `TypeAliasType('Value', list[int] | str)` with no validation alias and environment value `'[1, 2]'` already produces `[1, 2]`. That original example is not a reproducer.

The reproducible differences are:

- No validation alias, `'plain-string'`: the named alias raises `SettingsError`; the inline union preserves the string.
- No validation alias, malformed JSON `'[1,'`: the named alias raises `SettingsError`; the inline union preserves the string.
- `validation_alias='custom'`, `'[1, 2]'`: the named alias preserves the JSON text as a string; the inline union produces `[1, 2]`.

## Reproducer

```python
import os

from pydantic import Field
from pydantic_settings import BaseSettings
from typing_extensions import TypeAliasType

Value = TypeAliasType('Value', list[int] | str)

class Settings(BaseSettings):
    value: Value

os.environ['value'] = '[1,'
assert Settings().value == '[1,'  # main raises SettingsError
```

For the validation-alias variant, define `value: Value = Field(validation_alias='custom')`, set `os.environ['custom'] = '[1, 2]'`, and expect `[1, 2]`; main returns `'[1, 2]'`.

## Scope

The regression suite exercises plain, annotated and generic aliases; direct environment, dotenv and nested environment fields; validation aliases; NoDecode/ForceDecode and Json metadata. This extends the alias support in #644/#780 and metadata handling in #695. Resolving the annotation and collecting alias metadata consistently preserves raw-string fallback and decoding controls; the related PR also covers strict boolean coercion and nested dotenv extras.

## Verification

Fresh reproduction on Linux x86_64, Python 3.12.14, Pydantic 2.13.5, pydantic-settings main `a85e7ffc627e8e925426123aefe22561f8ed4786`, with the repository's committed dependency lock.

## Original validation context

The original 23-case regression matrix was checked on macOS arm64, Python 3.12.12, pydantic-settings 2.15.0 at `5927b441848c330853eac74c82358bc283cd3640`, Pydantic 2.13.5 and typing-extensions 4.16.0: 19 parent-source failures, then 23 candidate passes. Those matrix results do not establish the original standalone JSON-list example as a failing reproducer.

AI-assisted investigation and verification with OpenAI Codex.
