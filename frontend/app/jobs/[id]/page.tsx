"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { API_BASE_URL } from "../../lib/api";

type JobDetail = {
  id: number;
  company_name_raw: string;
  job_title_normalized: string;
  employment_type?: string;
  location_raw?: string;
  salary_text?: string;
  description_raw: string;
  description_summary?: string;
  requirements?: string;
  benefits?: string;
  url: string;
  feature_summary?: {
    summary: string[];
    suitable_for: string[];
    cautions: string[];
  };
};

export default function JobDetailPage({ params }: { params: { id: string } }) {
  const [job, setJob] = useState<JobDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchJob = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/jobs/${params.id}`);
        if (!res.ok) {
          throw new Error("求人詳細の取得に失敗しました");
        }

        const data = await res.json();
        setJob(data);
      } catch (e) {
        setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
      } finally {
        setLoading(false);
      }
    };

    fetchJob();
  }, [params.id]);

  if (loading) {
    return <main>求人詳細を読み込み中です...</main>;
  }

  if (error) {
    return (
      <main className="space-y-4">
        <h2 className="text-xl font-semibold">求人詳細</h2>
        <div className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      </main>
    );
  }

  if (!job) {
    return <main>求人が見つかりませんでした。</main>;
  }

  return (
    <main className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">{job.job_title_normalized}</h2>
        <p className="text-sm text-gray-700 mt-2">{job.company_name_raw}</p>
        <p className="text-sm text-gray-500">
          {job.location_raw || "勤務地未設定"} / {job.employment_type || "雇用形態未設定"}
        </p>
      </div>

      {job.salary_text && (
        <section className="rounded-lg border bg-white p-4 shadow-sm">
          <h3 className="font-semibold mb-2">給与</h3>
          <p>{job.salary_text}</p>
        </section>
      )}

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
        <h3 className="font-semibold">概要</h3>
        <p>{job.description_summary || "概要は未設定です。"}</p>
      </section>

      {job.feature_summary && (
        <>
          <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
            <h3 className="font-semibold">この求人の特徴</h3>
            <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
              {job.feature_summary.summary.length > 0 ? (
                job.feature_summary.summary.map((item, idx) => <li key={idx}>{item}</li>)
              ) : (
                <li>特徴を整理中です。</li>
              )}
            </ul>
          </section>

          <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
            <h3 className="font-semibold">向いていそうな人</h3>
            <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
              {job.feature_summary.suitable_for.length > 0 ? (
                job.feature_summary.suitable_for.map((item, idx) => <li key={idx}>{item}</li>)
              ) : (
                <li>仕事内容や働き方との相性を見ながら判断するのがおすすめです。</li>
              )}
            </ul>
          </section>

          {job.feature_summary.cautions.length > 0 && (
            <section className="rounded-lg border bg-amber-50 p-4 shadow-sm space-y-2">
              <h3 className="font-semibold">見ておきたい点</h3>
              <ul className="list-disc pl-5 text-sm text-amber-800 space-y-1">
                {job.feature_summary.cautions.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            </section>
          )}
        </>
      )}

      {job.requirements && (
        <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
          <h3 className="font-semibold">応募資格・求められる経験</h3>
          <p className="whitespace-pre-line">{job.requirements}</p>
        </section>
      )}

      {job.benefits && (
        <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
          <h3 className="font-semibold">福利厚生・制度</h3>
          <p className="whitespace-pre-line">{job.benefits}</p>
        </section>
      )}

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-2">
        <h3 className="font-semibold">仕事内容</h3>
        <p className="whitespace-pre-line">{job.description_raw}</p>
      </section>

      <div className="flex gap-4 text-sm underline">
        <Link href="/recommendations">おすすめ一覧へ戻る</Link>
        <a href={job.url} target="_blank" rel="noreferrer">
          元求人を見る
        </a>
      </div>
    </main>
  );
}
