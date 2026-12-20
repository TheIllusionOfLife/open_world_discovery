# 既存のZoo属性表で分岐の上限と標本外の利益を比べる

Issue #80 · 16/20 · 事前計画

Richard Forsyth の [Zoo](https://doi.org/10.24432/C5R59V) は第三者の人工分類データ。元ファイル zoo.data を[UCI配布物](https://archive.ics.uci.edu/static/public/111/zoo.zip)から無改変で収録（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。名前は分割のみに使い、脚数・分類を除く二値15列から状態、左右の属性、標的を重複なしで全列挙（左右は列順）。選んだ属性の値をそのまま標的の予測とする。名前のSHA256整数の4剰余0を保留。訓練で選ぶ最良固定と最良表（同点はLL,LR,RL,RR順）、無測定の訓練多数決、保留での事後上限を比較。これは属性取得の新しい課題で、元の分類ベンチマークの成績ではない。
