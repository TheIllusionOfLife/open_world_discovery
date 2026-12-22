## 表示と記号を独立に変えた8配置で明示手順を検査する

#298 ・ `after_calibrate_protocol.md`

新規20要求はすべて通常停止。Museは10/10盤（80/80行）、Gemmaは0/10盤（0/80行）。Gemmaは参照表のABCが混ざり、XYZによる指定を守れなかった。回答を読み替えず、予備試験はMuseだけで続ける。

各盤で8配置を同時に示した。指示の転記に近く、初手後の判断の校正には弱い。独立標本は80件ではない。次は本人に別課題の二手の計画を作らせ、実際の失敗を記録する。

### 再現
`uv run python after_calibrate.py evidence/after_calibrate.jsonl | diff - evidence/after_calibrate.json`

`uv run python -m unittest test_after_calibrate` と Ruff の検査を実施。新規推論の保存記録をオフラインで検証できる。
