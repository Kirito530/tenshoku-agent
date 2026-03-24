"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { API_BASE_URL } from "../lib/api";

type Recommendation = {
  job_id: number;
  job_title: string;
  company_name: string;
  source_site: string;
  salary_text?: string;
  location?: string;
  employment_type?: string;
  score: number;
  reasons: string[];
  warnings: string[];
  url: string;
  duplicate_group_id?: string | null;
  duplicate_count: number;
  eligibility_label?: string;
  eligibility_reasons: string[];
  strong_condition_match: boolean;
  recommendation_bucket: "primary" | "reference" | "gap";
};

function displayScore(score: number) {
  const normalized = Math.max(45, Math.min(98, Math.round(score / 2)));
  return normalized;
}

function getScoreLabel(score: number) {
  const s = displayScore(score);
  if (s >= 90) return "かなり相性が良さそう";
  if (s >= 75) return "相性が良さそう";
  if (s >= 60) return "比較的相性が良さそう";
  return "参考候補";
}

function siteLabel(site: string) {
  if (site === "green") return "Green";
  if (site === "stanby") return "スタンバイ";
  return site;
}

function RecommendationCard({ item, index }: { item: Recommendation; index: number }) {
  return (
    <section className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="rounded-full border px-2 py-0.5 text-xs font-medium">#{index + 1}</span>
            <span className="text-xs text-gray-500">{getScoreLabel(item.score)}</span>
            <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-700">
              {siteLabel(item.source_site)}
            </span>
            {item.duplicate_count >= 2 && (
              <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-600">
                他サイト掲載あり
              </span>
            )}
            {item.eligibility_label && (
              <span className="rounded-full bg-blue-50 px-2 py-0.5 text-xs text-blue-700">
                {item.eligibility_label}
              </span>
            )}
          </div>

          <h3 className="text-lg font-semibold">{item.job_title}</h3>
          <p className="text-sm text-gray-700">{item.company_name}</p>
          <p className="text-sm text-gray-500">
            {item.location || "勤務地未設定"} / {item.employment_type || "雇用形態未設定"}
          </p>
        </div>

        <div className="rounded-full border px-3 py-1 text-sm font-medium whitespace-nowrap">
          相性スコア {displayScore(item.score)}
        </div>
      </div>

      {item.salary_text && <p className="text-sm">給与: {item.salary_text}</p>}

      {item.reasons.length > 0 && (
        <div className="space-y-2">
          <h4 className="font-medium">この求人を提案した理由</h4>
          <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
            {item.reasons.map((reason, idx) => (
              <li key={idx}>{reason}</li>
            ))}
          </ul>
        </div>
      )}

      {item.eligibility_reasons.length > 0 && (
        <div className="space-y-2">
          <h4 className="font-medium">現実性の見立て</h4>
          <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
            {item.eligibility_reasons.map((reason, idx) => (
              <li key={idx}>{reason}</li>
            ))}
          </ul>
        </div>
      )}

      {item.warnings.length > 0 && (
        <div className="space-y-2">
          <h4 className="font-medium">見ておきたい点</h4>
          <ul className="list-disc pl-5 text-sm text-amber-700 space-y-1">
            {item.warnings.map((warning, idx) => (
              <li key={idx}>{warning}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex gap-4 text-sm underline">
        <Link href={`/jobs/${item.job_id}`}>詳細を見る</Link>
        <a href={item.url} target="_blank" rel="noreferrer">元求人を見る</a>
      </div>
    </section>
  );
}

export default function RecommendationsPage() {
  const [items, setItems] = useState<Recommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchRecommendations = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/jobs/recommendations/1`);
        if (!res.ok) throw new Error("おすすめ求人の取得に失敗しました");
        const data = await res.json();
        setItems(data);
      } catch (e) {
        setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
      } finally {
        setLoading(false);
      }
    };

    fetchRecommendations();
  }, []);

  const primaryItems = useMemo(
    () => items.filter((item) => item.recommendation_bucket === "primary"),
    [items]
  );

  const referenceItems = useMemo(
    () => items.filter((item) => item.recommendation_bucket === "reference"),
    [items]
  );

  const gapItems = useMemo(
    () => items.filter((item) => item.recommendation_bucket === "gap"),
    [items]
  );

  if (loading) {
    return <main>おすすめ求人を読み込み中です...</main>;
  }

  return (
    <main className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">おすすめ求人</h2>
        <p className="text-sm text-gray-600 mt-2">
          希望条件・適性・現実性の3つの観点から整理して表示しています。
        </p>
      </div>

      {error && (
        <div className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {!error && items.length === 0 && (
        <div className="rounded border bg-white p-4">
          求人データがまだありません。管理ページから求人探索を実行してください。
        </div>
      )}

      {primaryItems.length > 0 && (
        <section className="space-y-4">
          <div className="rounded-lg border bg-blue-50 p-4 space-y-2">
            <h3 className="font-semibold">希望条件に合いやすい候補</h3>
            <p className="text-sm text-gray-700">
              希望職種・希望業界・働き方などの条件に比較的近く、現時点でも検討しやすい求人です。
            </p>
          </div>
          <div className="space-y-4">
            {primaryItems.map((item, index) => (
              <RecommendationCard key={item.job_id} item={item} index={index} />
            ))}
          </div>
        </section>
      )}

      {referenceItems.length > 0 && (
        <section className="space-y-4">
          <div className="rounded-lg border bg-gray-50 p-4 space-y-2">
            <h3 className="font-semibold">適性から見た参考候補</h3>
            <p className="text-sm text-gray-700">
              希望条件とは少しずれるものの、診断結果やこれまでの経験、AI補助分析の観点では相性が見込まれる候補です。
            </p>
          </div>
          <div className="space-y-4">
            {referenceItems.map((item, index) => (
              <RecommendationCard key={item.job_id} item={item} index={index} />
            ))}
          </div>
        </section>
      )}

      {gapItems.length > 0 && (
        <section className="space-y-4">
          <div className="rounded-lg border bg-amber-50 p-4 space-y-2">
            <h3 className="font-semibold">ギャップがあるが希望に近い候補</h3>
            <p className="text-sm text-gray-700">
              希望方向には近いものの、応募条件や経験面で一部ギャップがありそうな求人です。今後の選択肢として参考になります。
            </p>
          </div>
          <div className="space-y-4">
            {gapItems.map((item, index) => (
              <RecommendationCard key={item.job_id} item={item} index={index} />
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
