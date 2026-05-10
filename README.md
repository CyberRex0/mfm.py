# mfm.py
An MFM parser implementation with Python but ported from JavaScript implementation.

## 概要
このライブラリはGPT-5.5を使用して [mfm.js](https://github.com/misskey-dev/mfm.js) をPython向けに移植したものです。

機械的に移植したものであるため、以下の点に注意して使用してください。

- 異なる構文解釈

  mfm.jsとは違う構文解釈をする可能性があります

- パース速度の低下

  ただし、言語の特性によってやむなく速度低下していることもあります

- 不適切な構文に対する安全性の低下

  不完全な移植で安全性が落ちていることがあります

  そのような箇所を発見した場合はすみやかにお知らせください


移植に使用したプロンプトは mfmjs_to_python.md に記載しています。

## 使い方

```py

import mfmpy as mfm

text = """
$[tada Hello!] This is $[sparkle mfm.py], an MFM parser implementation with <i>Python</i> .
"""

parsed = mfm.parse(text.strip())
print(parsed)

# [{'type': 'fn', 'props': {'name': 'tada', 'args': {}}, 'children': [{'type': 'text', 'props': {'text': 'Hello!'}}]}, {'type': 'text', 'props': {'text': ' This is '}}, {'type': 'fn', 'props': {'name': 'sparkle', 'args': {}}, 'children': [{'type': 'text', 'props': {'text': 'mfm.py'}}]}, {'type': 'text', 'props': {'text': ', MFM parser implementation with '}}, {'type': 'italic', 'children': [{'type': 'text', 'props': {'text': 'Python'}}]}, {'type': 'text', 'props': {'text': ' .'}}]

```

HTMLに変換するなどの最終的な組み立て処理は各自で行ってください。

参考: https://github.com/misskey-dev/misskey/blob/master/packages/backend/src/core/MfmService.ts