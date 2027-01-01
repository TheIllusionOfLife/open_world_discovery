# 外部からの刺激で、LLMの知的停滞を打破できるか

**Open World Discovery** は、大規模言語モデル（LLM）が同じ仮説を繰り返して行き詰まったとき、人や別のAIの経験、反例、問いかけが新しい仮説や実験を生むかを調べる研究です。目指すのは、AIが外から得た視点を次の問題にも生かし、自ら法則を見つけて検証し、発見を次の世代に引き継ぐことです。

**[現行方針と判定方法](research/plateau_ja.md)**　停滞のたびに相談できる場合の上積みを調べています。以下の図は、交流後の単独判断を主に追っていた時期の記録です。

![研究の全体図。Gemmaが同じ式を3回提案した後、Codexの問いと誤差表で別の式を提案。停滞した5件中3件で未知の配合に対する予測が改善。刺激を外した後の2回でさらに改善したのは全8件中0件。現在は、別の問題でも自力で仮説を見分ける実験を選べるかを検証する段階。](overview-ja.png)

[図を拡大する](./overview-ja.png) ・ [研究の5段階と到達条件](https://github.com/TheIllusionOfLife/open_world_discovery/issues/298)

## 何をきっかけに、同じ案の繰り返しから抜け出したか

[コンクリートの強度予測](shake_review_ja.md)で、同じGemma 4 26Bに発案役と反証役を交互に任せました。配合と経過日数から強度を予測するモデルに、どんな計算式を加えると誤差を減らせるかを考えさせました。プログラムが毎回採点し、改善した式だけを残します。

同じ測定記録の分け方を8通りに変え、各6回提案させると、48案すべてが水量と割り算を使いました。最後の3回で予測誤差がほとんど下がらなかった5件を、ここでは「停滞」と呼びます。判定には開発用データを使い、誤差の減少が0.05 MPa未満という基準を設けました。[図に示した1件](evidence/shake_plateau.json#L118-L161)を追ってみます。

| 提案 | 実際に起きたこと |
|---|---|
| 4〜6回目 | Gemmaは3回続けて同じ式を提案しました。毎回却下され、採用中の式の予測誤差は7.603 MPaのままでした。 |
| 7回目 | 別のAIであるCodexが誤差表と「ある材料が遅れて効く様子を、掛け算で表せないか」という[問い（要約）](shake_letters.py)を渡しました。Gemmaは材料の一つであるスラグの量と経過日数を組み合わせる式を提案し、誤差が7.341 MPaに下がりました。 |
| 8〜9回目 | 問いと誤差表を外すと、2回とも以前と同じ式を再提案しました。プログラムが7回目の式を残したため、[成績は維持されました](evidence/shake_withdraw.json#L700-L723)。 |

## 他の配合でも改善したか。刺激を外しても続いたか。

- **未知の配合での成績**　探索に使わなかった共通の94配合で9回目の結果を採点すると、[停滞5件のうち3件](shake_holdout_report.md)で、問いと誤差表を与えた方が、通常の継続と無関係な雑談の両方を上回りました。全8件の平均誤差（RMSE）は通常継続7.5683、雑談7.5709、個別の問いと誤差表7.4632 MPaです。通常継続に比べて約1.4%下がりました。
- **次の提案での伸び**　停滞しなかった3件も含めた[全8件](shake_withdraw_report.md)で、問いと誤差表を外した後の2回に開発用データの誤差をさらに減らせた例はありませんでした。2回より先は未検証です。

Codexは、スラグ量と経過日数を組み合わせる参考式をすでに試していました。個別の問いにはその知識が入っています。また、8件は同じ測定記録を共有します。[この結果](shake_audit_report.md)から、Gemmaが独力で新しい物理法則を発見したとも、効果を独立に8回再現したとも言えません。

## 以前の主な問い　外から得た視点を、初めての問題で使えるか

例えば「材料の割合だけで強度が決まる」と「時間とともに材料の効き方も変わる」という二つの説明があるとします。同じ配合で日数を変えた試料を比べれば、予測の違いを試せます。**仮説を見分ける実験を、助言がない場面でも自分で選べるか**が、[5段階のうち第3段階](https://github.com/TheIllusionOfLife/open_world_discovery/issues/298)の問いです。

[模擬装置4台の試験](encore_interact_report.md)では、毎回手順を示すと、表示順を変えても正しく次の測定を選べたのはMuseが4台、Gemmaが2台でした。[別のAIへの相談後に単独で解く試験](frontier_second_report.md)では、どの条件でも先頭の選択肢を選び、正答率は一律52.60%でした。[表示順を変えた追試](frontier_audit_report.md)で相談した側が上回ったものの、差は6件中1件だけから生じており、安定した効果は確認できませんでした。

### 最近の実験で、正答率の上昇だけを成功としない理由

次の2件では、プログラムが学習者の失敗に応じて練習内容を調整しました。学ぶ側は練習によって点数や集計値が変わる小型のモデルです。練習数をそろえ、教え手と教材を外してから、初めての事例で測定先を選ばせました。

| 課題と変えたもの | 単独練習 | 別の学習者向け | 本人向け | 本人向けの正答率の差（ポイント、括弧内は95%区間） |
|---|---:|---:|---:|---|
| [住宅の温湿度](research/guard/room-order/report_ja.md)・6課題の順序 | 63.24% | 63.10% | 63.17% | 単独比 −0.07（−1.24〜+1.11）、別人向け比 +0.07（−1.23〜+1.42） |
| [北京の大気観測](research/guard/air-lessons/report_ja.md)・32例から選ぶ8例 | 67.16% | 67.22% | 68.18% | 単独比 +1.03（+0.68〜+1.37）、別人向け比 +0.97（+0.70〜+1.23） |

住宅では優位を確認できませんでした。北京では、気温に応じて測器を選び、PM2.5やNO₂が増えたかを推定しました。測器の使用回数を保って気温との対応を崩しても、別人向けとの差は **+0.90ポイント** 残りました。常に一酸化炭素を測る方法は72.15%です。よく使う測器が変わるだけでも予測は改善し得るため、状況に応じた判断の上達は未確認です。

差は丸める前の値から計算しました。区間は住宅1軒の8日ずつ16組、北京の36か月をそれぞれ単位とする記述値です。異なる課題・学習器の優劣や、別の建物・都市での効果は分かりません。

## 当時の転移試験の条件（現在は副次評価）

1. **修正できる行き詰まりを探す。** [Museでの事前確認](https://github.com/TheIllusionOfLife/open_world_discovery/issues/381#issuecomment-8100045090)では、練習が全問正解で、個別の問いを作れる履歴が0/12でした。表示順を変えても同じ誤りが起き、一般的な手順を示せば直る課題が見つかるまで、[言語モデルの本試験](https://github.com/TheIllusionOfLife/open_world_discovery/issues/362)は保留です。
2. **助言を外して比べる。** LLMの重みを固定し、交流後は自分で書いた短いメモだけを残します。[確認試験の目標](https://github.com/TheIllusionOfLife/open_world_discovery/issues/381#issuecomment-8100466912)は、未見の2系列でともに改善し、単独練習と別人向けの助言の再利用を平均各3ポイント以上上回り、同時95%区間の下限も正になることです。観測と選択の対応を崩すと差が縮むかも確かめます。
3. **未知の法則と継承へ進む。** 将来は、候補にない説明をAI自身が提案し、別の説明と予測が分かれる条件で検証します。さらに、次の世代が検証済みの知識を引き継ぐと、同じ費用で新しい発見が増えるかを問います。どちらも未実証です。

<details>
<summary>図と表の結果を再現する</summary>

保存済みの応答と測定記録を使って採点し直します。各 `diff` の出力が空なら、保存結果と一致します。

```sh
uv run python shake_plateau.py evidence/shake_plateau.jsonl | diff - evidence/shake_plateau.json
uv run python shake_letters.py evidence/shake_letters.jsonl | diff - evidence/shake_letters.json
uv run python shake_withdraw.py evidence/shake_withdraw.jsonl | diff - evidence/shake_withdraw.json
uv run python shake_holdout.py | diff - evidence/shake_holdout.json
uv run python shake_audit.py | diff - evidence/shake_audit.json
uv run python encore_interact.py evidence/encore_interact.jsonl | diff - evidence/encore_interact.json
uv run python frontier_second.py evidence/frontier_second.jsonl | diff - evidence/frontier_second.json
uv run python frontier_audit.py evidence/frontier_audit.jsonl | diff - evidence/frontier_audit.json
uv run python room_order.py | diff - evidence/room_order.json
uv run python air_lessons.py | diff - evidence/air_lessons.json
```

</details>

[実験索引](RESEARCH_INDEX.md) ・ [以前の研究計画](https://github.com/TheIllusionOfLife/open_world_discovery/issues/381#issuecomment-8100466912)
