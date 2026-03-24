"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { API_BASE_URL } from "../../lib/api";

type ScoreItem = {
  axis_key: string;
  score: number;
};

type ResultResponse = {
  user_id: number;
  scores: ScoreItem[];
};

const AXIS_LABELS: Record<string, { left: string; right: string }> = {
  challenge_stability: { left: "安定志向", right: "挑戦志向" },
  autonomy_rule: { left: "明確ルール志向", right: "裁量志向" },
  solo_collab: { left: "単独集中志向", right: "協働志向" },
  content_environment: { left: "業務内容重視", right: "環境重視" },
  specialist_generalist: { left: "専門特化志向", right: "幅広経験志向" },
  reward_meaning: { left: "報酬重視", right: "納得感重視" }
};

function getPositionPercent(score: number) {
  return ((score + 100) / 200) * 100;
}

function getInterpretation(axisKey: string, score: number) {
  const labels = AXIS_LABELS[axisKey];
  if (!labels) return "傾向を分析中です。";

  if (score >= 60) return `${labels.right}がかなり強めです。`;
  if (score >= 20) return `${labels.right}寄りです。`;
  if (score <= -60) return `${labels.left}がかなり強めです。`;
  if (score <= -20) return `${labels.left}寄りです。`;
  return `どちらか一方に強く偏らず、状況に応じて判断する傾向があります。`;
}

function getOverallComment(scores: ScoreItem[]) {
  const map = Object.fromEntries(scores.map((item) => [item.axis_key, item.score]));

  const comments: string[] = [];

  if ((map.challenge_stability ?? 0) >= 20) {
    comments.push("変化や成長機会に前向きな傾向があります。");
  }
  if ((map.autonomy_rule ?? 0) >= 20) {
    comments.push("ある程度の裁量を持って進められる環境と相性が良さそうです。");
  }
  if ((map.content_environment ?? 0) >= 20) {
    comments.push("仕事内容だけでなく、働く環境や人との相性も重視しやすいようです。");
  }
  if ((map.reward_meaning ?? 0) >= 20) {
    comments.push("条件面だけでなく、仕事への納得感も大切にしやすい傾向があります。");
  }

  if (comments.length === 0) {
    return "全体として、特定の一方向に強く偏るよりも、バランスを見ながら仕事を選ぶ傾向がありそうです。";
  }

  return comments.slice(0, 3).join(" ");
}

export default function DiagnosisResultPage() {
  const [data, setData] = useState<ResultResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchResult = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/diagnosis/result/1`);
        if (!res.ok) {
          throw new Error("診断結果の取得に失敗しました");
        }
        const json = await res.json();
        setData(json);
      } catch (e) {
        setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
      } finally {
        setLoading(false);
      }
    };

    fetchResult();
  }, []);

  const sortedScores = useMemo(() => {
    if (!data) return [];
    return [...data.scores];
  }, [data]);

  const overallComment = useMemo(() => {
    if (!data) return "";
    return getOverallComment(data.scores);
  }, [data]);

  if (loading) {
    return <main>結果を読み込み中です...</main>;
  }

  if (error) {
    return (
      <main className="space-y-4">
        <h2 className="text-xl font-semibold">診断結果</h2>
        <div className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      </main>
    );
  }

  return (
    <main className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">診断結果</h2>
        <p className="text-sm text-gray-600 mt-2">
          この結果は、価値観や傾向をもとにした参考情報です。天職を断定するものではありません。
        </p>
      </div>

      <section className="rounded-lg border bg-gray-50 p-4 space-y-2">
        <h3 className="font-semibold">全体コメント</h3>
        <p className="text-sm text-gray-700">{overallComment}</p>
      </section>

      <div className="space-y-5">
        {sortedScores.map((item) => {
          const labels = AXIS_LABELS[item.axis_key];
          const position = getPositionPercent(item.score);

          return (
            <section key={item.axis_key} className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between gap-4">
                <span className="text-sm text-gray-600">{labels?.left}</span>
                <span className="font-medium">{labels?.left} ↔ {labels?.right}</span>
                <span className="text-sm text-gray-600">{labels?.right}</span>
              </div>

              <div className="relative h-3 rounded-full bg-gray-200">
                <div
                  className="absolute top-1/2 h-5 w-5 -translate-y-1/2 rounded-full border border-black bg-white"
                  style={{ left: `calc(${position}% - 10px)` }}
                />
              </div>

              <div className="flex items-center justify-between text-sm">
                <span>スコア: {item.score}</span>
                <span>{getInterpretation(item.axis_key, item.score)}</span>
              </div>
            </section>
          );
        })}
      </div>

      <div className="rounded-lg border bg-gray-50 p-4 space-y-3">
        <h3 className="font-semibold">読み取りのヒント</h3>
        <p className="text-sm text-gray-700">
          数値が高いほど右側の傾向、低いほど左側の傾向が強いことを表します。
          ただし、強く偏っていない軸は「柔軟性がある」とも捉えられます。
        </p>
      </div>

      <div className="flex gap-4">
        <Link
          href="/preferences"
          className="rounded bg-black px-4 py-2 text-white"
        >
          希望条件を入力する
        </Link>
        <Link
          href="/recommendations"
          className="rounded border px-4 py-2"
        >
          おすすめ求人を見る
        </Link>
      </div>
    </main>
  );
}
