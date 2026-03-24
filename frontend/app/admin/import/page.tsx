"use client";

import { useState } from "react";
import { API_BASE_URL } from "../../lib/api";

type DedupResult = {
  job_id: number;
  duplicate_status: string;
  duplicate_group_id?: string | null;
  confidence_score: number;
  reason?: string | null;
};

type DiscoveryResult = {
  checked_count: number;
  matched_count: number;
  saved_count: number;
  saved_job_ids: number[];
  site_breakdown: Record<string, number>;
};

export default function AdminImportPage() {
  const [seedMessage, setSeedMessage] = useState("");
  const [dedupResults, setDedupResults] = useState<DedupResult[]>([]);
  const [dedupMessage, setDedupMessage] = useState("");
  const [discoveryMessage, setDiscoveryMessage] = useState("");
  const [error, setError] = useState("");
  const [loadingSeed, setLoadingSeed] = useState(false);
  const [loadingDedup, setLoadingDedup] = useState(false);
  const [loadingDiscovery, setLoadingDiscovery] = useState(false);

  const handleSeed = async () => {
    setLoadingSeed(true);
    setError("");
    setSeedMessage("");

    try {
      const res = await fetch(`${API_BASE_URL}/jobs/seed`, { method: "POST" });
      if (!res.ok) throw new Error("サンプル求人の投入に失敗しました");
      const data = await res.json();
      setSeedMessage(`${data.length}件のサンプル求人を投入しました。`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
    } finally {
      setLoadingSeed(false);
    }
  };

  const handleDedup = async () => {
    setLoadingDedup(true);
    setError("");
    setDedupMessage("");

    try {
      const res = await fetch(`${API_BASE_URL}/dedup/run`, { method: "POST" });
      if (!res.ok) throw new Error("重複判定の実行に失敗しました");
      const data = await res.json();
      setDedupResults(data);
      setDedupMessage(`${data.length}件の重複判定結果を更新しました。`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
    } finally {
      setLoadingDedup(false);
    }
  };

  const handleDiscovery = async () => {
    setLoadingDiscovery(true);
    setError("");
    setDiscoveryMessage("");

    try {
      const res = await fetch(`${API_BASE_URL}/discovery/run/1`, { method: "POST" });
      const data: DiscoveryResult | { detail?: string } = await res.json();

      if (!res.ok) {
        throw new Error(("detail" in data && data.detail) || "横断探索に失敗しました");
      }

      const greenCount = data.site_breakdown?.green ?? 0;
      const stanbyCount = data.site_breakdown?.stanby ?? 0;

      setDiscoveryMessage(
        `横断探索候補 ${data.checked_count}件中、条件一致 ${data.matched_count}件、保存 ${data.saved_count}件（Green ${greenCount}件 / スタンバイ ${stanbyCount}件）`
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
    } finally {
      setLoadingDiscovery(false);
    }
  };

  return (
    <main className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">管理・取り込み</h2>
        <p className="text-sm text-gray-600 mt-2">
          サンプル求人投入、横断探索、重複判定などの検証用操作をここで実行できます。
        </p>
      </div>

      {error && (
        <div className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
        <h3 className="font-semibold">求人投入・探索</h3>

        <div className="flex flex-wrap gap-3">
          <button
            onClick={handleSeed}
            disabled={loadingSeed}
            className="rounded bg-black px-4 py-2 text-white disabled:opacity-50"
          >
            {loadingSeed ? "投入中..." : "サンプル求人を投入"}
          </button>

          <button
            onClick={handleDiscovery}
            disabled={loadingDiscovery}
            className="rounded bg-emerald-700 px-4 py-2 text-white disabled:opacity-50"
          >
            {loadingDiscovery ? "探索中..." : "求人を探す（横断探索）"}
          </button>
        </div>

        {seedMessage && (
          <div className="rounded border border-green-300 bg-green-50 px-4 py-3 text-sm text-green-700">
            {seedMessage}
          </div>
        )}

        {discoveryMessage && (
          <div className="rounded border border-blue-300 bg-blue-50 px-4 py-3 text-sm text-blue-700">
            {discoveryMessage}
          </div>
        )}
      </section>

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
        <h3 className="font-semibold">重複判定</h3>

        <button
          onClick={handleDedup}
          disabled={loadingDedup}
          className="rounded bg-black px-4 py-2 text-white disabled:opacity-50"
        >
          {loadingDedup ? "実行中..." : "重複判定を実行"}
        </button>

        {dedupMessage && (
          <div className="rounded border border-green-300 bg-green-50 px-4 py-3 text-sm text-green-700">
            {dedupMessage}
          </div>
        )}

        {dedupResults.length > 0 && (
          <div className="space-y-3">
            <h4 className="font-medium">重複判定結果</h4>
            <div className="space-y-3">
              {dedupResults.map((item, idx) => (
                <div key={`${item.job_id}-${idx}`} className="rounded border p-3 text-sm space-y-1">
                  <div>job_id: {item.job_id}</div>
                  <div>status: {item.duplicate_status}</div>
                  <div>group: {item.duplicate_group_id || "-"}</div>
                  <div>confidence: {item.confidence_score}</div>
                  <div>{item.reason || "理由なし"}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>
    </main>
  );
}
