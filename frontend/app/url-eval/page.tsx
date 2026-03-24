"use client";

import { useState } from "react";
import { API_BASE_URL } from "../lib/api";

type EvalResponse = {
  score: number;
  reasons: string[];
  warnings: string[];
  eligibility_label?: string;
  eligibility_reasons: string[];
  evaluated_job: {
    source_site: string;
    company_name: string;
    job_title: string;
    employment_type?: string;
    location?: string;
    salary_text?: string;
    description_summary?: string;
    description_full?: string;
    requirements: string[];
    preferred_skills: string[];
    work_style: string[];
    benefits: string[];
    url: string;
  };
};

function getScoreLabel(score: number) {
  if (score >= 120) return "かなり相性が良さそう";
  if (score >= 95) return "相性が良さそう";
  if (score >= 70) return "比較的相性が良さそう";
  return "参考候補";
}

export default function UrlEvalPage() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<EvalResponse | null>(null);
  const [expanded, setExpanded] = useState(false);

  const handleEvaluate = async () => {
    setLoading(true);
    setError("");
    setResult(null);
    setExpanded(false);

    try {
      const res = await fetch(`${API_BASE_URL}/url-eval`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          user_id: 1,
          url
        })
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "URL評価に失敗しました");
      }

      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
    } finally {
      setLoading(false);
    }
  };

  const summaryText =
    expanded
      ? result?.evaluated_job.description_full
      : result?.evaluated_job.description_summary;

  const renderListSection = (title: string, items: string[]) => {
    if (!items || items.length === 0) return null;

    return (
      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
        <h4 className="font-semibold">{title}</h4>
        <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
          {items.map((item, idx) => <li key={idx}>{item}</li>)}
        </ul>
      </section>
    );
  };

  return (
    <main className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">求人URL相性チェック</h2>
        <p className="text-sm text-gray-600 mt-2">
          現在は Green の求人詳細URLのみ対応しています。気になる求人を貼ると、診断結果・希望条件・プロフィールとの相性を確認できます。
        </p>
      </div>

      {error && (
        <div className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
        <label className="block text-sm font-medium">求人URL</label>
        <input
          className="w-full rounded border px-3 py-2"
          placeholder="https://www.green-japan.com/..."
          value={url}
          onChange={(e) => setUrl(e.target.value)}
        />
        <button
          onClick={handleEvaluate}
          disabled={!url || loading}
          className="rounded bg-black px-4 py-2 text-white disabled:opacity-50"
        >
          {loading ? "評価中..." : "相性をチェックする"}
        </button>
      </section>

      {result && (
        <section className="space-y-4">
          <div className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
            <div className="flex items-start justify-between gap-4">
              <div className="space-y-1">
                <h3 className="text-lg font-semibold">{result.evaluated_job.job_title}</h3>
                <p className="text-sm text-gray-700">{result.evaluated_job.company_name}</p>
                <p className="text-sm text-gray-500">
                  {result.evaluated_job.location || "勤務地未取得"} / {result.evaluated_job.employment_type || "雇用形態未取得"}
                </p>
              </div>
              <div className="rounded-full border px-3 py-1 text-sm font-medium whitespace-nowrap">
                相性スコア {result.score}
              </div>
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              <p className="text-sm text-gray-600">{getScoreLabel(result.score)}</p>
              {result.eligibility_label && (
                <span className="rounded-full bg-blue-50 px-2 py-0.5 text-xs text-blue-700">
                  {result.eligibility_label}
                </span>
              )}
            </div>

            {result.evaluated_job.salary_text && (
              <p className="text-sm">給与: {result.evaluated_job.salary_text}</p>
            )}

            {(result.evaluated_job.description_summary || result.evaluated_job.description_full) && (
              <section className="rounded bg-gray-50 p-3 space-y-2">
                <h4 className="text-sm font-medium">求人概要</h4>
                <p className="text-sm text-gray-700 leading-6 whitespace-pre-line">
                  {summaryText}
                </p>
                {result.evaluated_job.description_full &&
                  result.evaluated_job.description_summary &&
                  result.evaluated_job.description_full !== result.evaluated_job.description_summary && (
                    <button
                      onClick={() => setExpanded((prev) => !prev)}
                      className="text-sm underline"
                    >
                      {expanded ? "一部表示に戻す" : "全文を表示する"}
                    </button>
                  )}
              </section>
            )}

            <a
              href={result.evaluated_job.url}
              target="_blank"
              rel="noreferrer"
              className="text-sm underline"
            >
              元求人を見る
            </a>
          </div>

          {renderListSection("応募条件・求められそうな経験", result.evaluated_job.requirements)}
          {renderListSection("歓迎スキル・あると良さそうな要素", result.evaluated_job.preferred_skills)}
          {renderListSection("働き方", result.evaluated_job.work_style)}
          {renderListSection("福利厚生・制度", result.evaluated_job.benefits)}

          {result.eligibility_reasons.length > 0 && (
            <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
              <h4 className="font-semibold">応募条件との距離感</h4>
              <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
                {result.eligibility_reasons.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            </section>
          )}

          <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
            <h4 className="font-semibold">相性が良さそうな理由</h4>
            <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
              {result.reasons.length > 0 ? (
                result.reasons.map((item, idx) => <li key={idx}>{item}</li>)
              ) : (
                <li>現時点では明確な一致理由を十分に抽出できていません。</li>
              )}
            </ul>
          </section>

          {result.warnings.length > 0 && (
            <section className="rounded-lg border bg-amber-50 p-4 shadow-sm space-y-2">
              <h4 className="font-semibold">見ておきたい点</h4>
              <ul className="list-disc pl-5 text-sm text-amber-800 space-y-1">
                {result.warnings.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            </section>
          )}
        </section>
      )}
    </main>
  );
}
