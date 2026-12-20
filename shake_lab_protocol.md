# 実測データで停滞と再出発を測る回帰実験を作る

停滞後の探索 · 1/10 · 事前計画

I-Cheng Yeh の[Concrete Compressive Strength](https://doi.org/10.24432/C5PK67)（UCI、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。原表を数値CSVに変換し列名を短縮。7材料を小数1桁に丸めたキーで同じ配合の異なる材齢を同一区画に固定。学習は元の値を使う。切片・全入力・log(1+材齢)の最小二乗に式を1本加える。検証RMSEでのみ採択。独立な保留区画は第9件まで採点しない。開発時には単純な比と積を参考に比較。
