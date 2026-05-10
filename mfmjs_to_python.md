# mfm.js をPythonに移植するための仕様書
## 概要
mfm.js (MFM: Markup language For Misskey)とは、SNSソフトウェア Misskeyで使用される文字表現の構文をパースするJavaScriptライブラリである。
これを、Python向けに移植する。

参考にするソースコードは ./mfm.js/src 以下 にある。

## 要件
- Python版MFMパーサーは、`./mfmpy` 以下に作成する。
- なるべく高速化を心がける。ただし、mfm.jsの実装を逸脱したり、過度にアレンジしないこと。
