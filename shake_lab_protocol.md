# 実測データで停滞と再出発を測る回帰実験を作る

停滞後の探索 · 1/10 · 事前計画

I-Cheng Yeh の[Concrete Compressive Strength](https://doi.org/10.24432/C5PK67)（UCI、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。原表を数値CSVに変換し列名を短縮。7材料を小数1桁に丸めたキーで同じ配合の異なる材齢を同一区画に固定。学習は元の値を使う。切片・全入力・log(1+材齢)の最小二乗に式を1本加える。検証RMSEでのみ採択。独立な保留区画は第9件まで採点しない。開発時には単純な比と積を参考に比較。

## データ変換の記録

[配布ZIP](https://archive.ics.uci.edu/static/public/165/concrete+compressive+strength.zip) の Concrete_Data.xls のSHA256は 710076c66b9ca3f8050e7942f3dcbdbe04013534daeb0077ffd3079a52d8e0c4。xlrd 2.0.2で最初のシートの先頭行を除き、残りを行順にPythonのcsv.writerでLF改行で書き出した。列はセメント、スラグ、フライアッシュ、水、減水剤、粗骨材、細骨材、材齢、強度の順。CSVは evidence/shake_concrete.csv。実験の再生にはxlrd不要。
