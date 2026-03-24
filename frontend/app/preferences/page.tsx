"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { API_BASE_URL } from "../lib/api";

type FormState = {
  desiredJobTypes: string;
  desiredIndustries: string;
  desiredLocations: string;
  desiredEmploymentTypes: string;

  remote: boolean;
  hybrid: boolean;
  onsite: boolean;

  minSalary: string;
  employmentType: string;

  transferRequired: boolean;
  fullOnsiteOnly: boolean;

  salaryWeight: string;
  growthWeight: string;
  stabilityWeight: string;
  autonomyWeight: string;
  meaningWeight: string;

  education: string;
  currentRole: string;
  workHistory: string;
  skills: string;
  yearsOfExperience: string;
  managementExperience: boolean;
  jobChangeCount: string;
};

type AiAnalysis = {
  experienced_roles?: string[];
  experienced_industries?: string[];
  transferable_skills?: string[];
  strengths?: string[];
  suitable_roles?: string[];
  caution_points?: string[];
  reality_check?: string;
  summary?: string;
  provider?: string;
};

const initialForm: FormState = {
  desiredJobTypes: "",
  desiredIndustries: "",
  desiredLocations: "",
  desiredEmploymentTypes: "正社員",

  remote: false,
  hybrid: false,
  onsite: true,

  minSalary: "",
  employmentType: "正社員",

  transferRequired: false,
  fullOnsiteOnly: false,

  salaryWeight: "3",
  growthWeight: "5",
  stabilityWeight: "3",
  autonomyWeight: "4",
  meaningWeight: "4",

  education: "",
  currentRole: "",
  workHistory: "",
  skills: "",
  yearsOfExperience: "",
  managementExperience: false,
  jobChangeCount: "0"
};

export default function PreferencesPage() {
  const [form, setForm] = useState<FormState>(initialForm);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [aiAnalysis, setAiAnalysis] = useState<AiAnalysis | null>(null);

  useEffect(() => {
    const fetchPreference = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/preferences/1`);
        if (res.status === 404) {
          setLoading(false);
          return;
        }
        if (!res.ok) {
          throw new Error("希望条件の取得に失敗しました");
        }

        const data = await res.json();
        setForm({
          desiredJobTypes: (data.desired_job_types?.items || []).join(", "),
          desiredIndustries: (data.desired_industries?.items || []).join(", "),
          desiredLocations: (data.desired_locations?.items || []).join(", "),
          desiredEmploymentTypes: (data.desired_employment_types?.items || []).join(", "),

          remote: Boolean(data.work_style?.remote),
          hybrid: Boolean(data.work_style?.hybrid),
          onsite: Boolean(data.work_style?.onsite),

          minSalary: data.must_have_conditions?.min_salary?.toString?.() || "",
          employmentType: data.must_have_conditions?.employment_type || "正社員",

          transferRequired: Boolean(data.avoid_conditions?.transfer_required),
          fullOnsiteOnly: Boolean(data.avoid_conditions?.full_onsite_only),

          salaryWeight: String(data.priority_weights?.salary ?? 3),
          growthWeight: String(data.priority_weights?.growth ?? 5),
          stabilityWeight: String(data.priority_weights?.stability ?? 3),
          autonomyWeight: String(data.priority_weights?.autonomy ?? 4),
          meaningWeight: String(data.priority_weights?.meaning ?? 4),

          education: data.profile_summary?.education || "",
          currentRole: data.profile_summary?.current_role || "",
          workHistory: data.profile_summary?.work_history || "",
          skills: (data.profile_summary?.skills || []).join(", "),
          yearsOfExperience: data.profile_summary?.years_of_experience?.toString?.() || "",
          managementExperience: Boolean(data.profile_summary?.management_experience),
          jobChangeCount: String(data.profile_summary?.job_change_count ?? 0)
        });

        setAiAnalysis(data.profile_summary?.ai_analysis || null);
      } catch (e) {
        setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
      } finally {
        setLoading(false);
      }
    };

    fetchPreference();
  }, []);

  const updateField = <K extends keyof FormState>(key: K, value: FormState[K]) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const handleSave = async () => {
    setSaving(true);
    setError("");
    setMessage("");

    try {
      const payload = {
        user_id: 1,
        desired_job_types: {
          items: form.desiredJobTypes.split(",").map((item) => item.trim()).filter(Boolean)
        },
        desired_industries: {
          items: form.desiredIndustries.split(",").map((item) => item.trim()).filter(Boolean)
        },
        desired_locations: {
          items: form.desiredLocations.split(",").map((item) => item.trim()).filter(Boolean)
        },
        desired_employment_types: {
          items: form.desiredEmploymentTypes.split(",").map((item) => item.trim()).filter(Boolean)
        },
        work_style: {
          remote: form.remote,
          hybrid: form.hybrid,
          onsite: form.onsite
        },
        must_have_conditions: {
          min_salary: form.minSalary ? Number(form.minSalary) : null,
          employment_type: form.employmentType
        },
        avoid_conditions: {
          transfer_required: form.transferRequired,
          full_onsite_only: form.fullOnsiteOnly
        },
        priority_weights: {
          salary: Number(form.salaryWeight),
          growth: Number(form.growthWeight),
          stability: Number(form.stabilityWeight),
          autonomy: Number(form.autonomyWeight),
          meaning: Number(form.meaningWeight)
        },
        profile_summary: {
          education: form.education,
          current_role: form.currentRole,
          work_history: form.workHistory,
          skills: form.skills.split(",").map((item) => item.trim()).filter(Boolean),
          years_of_experience: form.yearsOfExperience ? Number(form.yearsOfExperience) : null,
          management_experience: form.managementExperience,
          job_change_count: Number(form.jobChangeCount || "0")
        }
      };

      const res = await fetch(`${API_BASE_URL}/preferences`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        throw new Error("希望条件の保存に失敗しました");
      }

      setMessage("希望条件とプロフィールを保存しました。");
    } catch (e) {
      setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
    } finally {
      setSaving(false);
    }
  };

  const handleAiAnalysis = async () => {
    setAiLoading(true);
    setError("");
    setMessage("");

    try {
      const res = await fetch(`${API_BASE_URL}/ai/profile-analysis/1`, {
        method: "POST"
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "AI分析に失敗しました");
      }

      setAiAnalysis(data.analysis);
      setMessage("AIでプロフィール分析を更新しました。");
    } catch (e) {
      setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
    } finally {
      setAiLoading(false);
    }
  };

  if (loading) {
    return <main>読み込み中です...</main>;
  }

  return (
    <main className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">希望条件・プロフィール入力</h2>
        <p className="text-sm text-gray-600 mt-2">
          価値観だけでなく、希望条件・経歴・得意領域も含めて、より現実的な提案に近づけます。
        </p>
      </div>

      {error && (
        <div className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {message && (
        <div className="rounded border border-green-300 bg-green-50 px-4 py-3 text-sm text-green-700">
          {message}
        </div>
      )}

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-4">
        <h3 className="font-semibold">希望職種・業界・勤務地</h3>

        <div className="space-y-2">
          <label className="block text-sm font-medium">希望職種（カンマ区切り）</label>
          <input
            className="w-full rounded border px-3 py-2"
            value={form.desiredJobTypes}
            onChange={(e) => updateField("desiredJobTypes", e.target.value)}
            placeholder="例: 営業職, 企画職, バックエンドエンジニア"
          />
        </div>

        <div className="space-y-2">
          <label className="block text-sm font-medium">希望業界（カンマ区切り）</label>
          <input
            className="w-full rounded border px-3 py-2"
            value={form.desiredIndustries}
            onChange={(e) => updateField("desiredIndustries", e.target.value)}
            placeholder="例: 不動産, IT・Web, 人材"
          />
        </div>

        <div className="space-y-2">
          <label className="block text-sm font-medium">希望勤務地（カンマ区切り）</label>
          <input
            className="w-full rounded border px-3 py-2"
            value={form.desiredLocations}
            onChange={(e) => updateField("desiredLocations", e.target.value)}
            placeholder="例: 東京都, 神奈川県"
          />
        </div>

        <div className="space-y-2">
          <label className="block text-sm font-medium">希望雇用形態（カンマ区切り）</label>
          <input
            className="w-full rounded border px-3 py-2"
            value={form.desiredEmploymentTypes}
            onChange={(e) => updateField("desiredEmploymentTypes", e.target.value)}
            placeholder="例: 正社員, 契約社員"
          />
        </div>
      </section>

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-4">
        <h3 className="font-semibold">働き方</h3>

        <div className="flex flex-wrap gap-4 text-sm">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={form.remote} onChange={(e) => updateField("remote", e.target.checked)} />
            リモート可
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={form.hybrid} onChange={(e) => updateField("hybrid", e.target.checked)} />
            ハイブリッド可
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={form.onsite} onChange={(e) => updateField("onsite", e.target.checked)} />
            出社可
          </label>
        </div>
      </section>

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-4">
        <h3 className="font-semibold">必須条件・避けたい条件</h3>

        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <label className="block text-sm font-medium">最低年収（万円）</label>
            <input
              type="number"
              className="w-full rounded border px-3 py-2"
              value={form.minSalary}
              onChange={(e) => updateField("minSalary", e.target.value)}
              placeholder="例: 400"
            />
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-medium">重視する雇用形態</label>
            <input
              className="w-full rounded border px-3 py-2"
              value={form.employmentType}
              onChange={(e) => updateField("employmentType", e.target.value)}
              placeholder="例: 正社員"
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-4 text-sm">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={form.transferRequired} onChange={(e) => updateField("transferRequired", e.target.checked)} />
            転勤必須は避けたい
          </label>

          <label className="flex items-center gap-2">
            <input type="checkbox" checked={form.fullOnsiteOnly} onChange={(e) => updateField("fullOnsiteOnly", e.target.checked)} />
            フル出社限定は避けたい
          </label>
        </div>
      </section>

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-4">
        <h3 className="font-semibold">プロフィール</h3>

        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <label className="block text-sm font-medium">最終学歴</label>
            <input
              className="w-full rounded border px-3 py-2"
              value={form.education}
              onChange={(e) => updateField("education", e.target.value)}
              placeholder="例: 大卒, 専門卒, 高卒"
          />
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-medium">現在の職種・役割</label>
            <input
              className="w-full rounded border px-3 py-2"
              value={form.currentRole}
              onChange={(e) => updateField("currentRole", e.target.value)}
              placeholder="例: 法人営業, 事務職, インフラエンジニア"
            />
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-medium">実務経験年数</label>
            <input
              type="number"
              className="w-full rounded border px-3 py-2"
              value={form.yearsOfExperience}
              onChange={(e) => updateField("yearsOfExperience", e.target.value)}
              placeholder="例: 2"
            />
          </div>

          <div className="space-y-2">
            <label className="block text-sm font-medium">転職回数</label>
            <input
              type="number"
              className="w-full rounded border px-3 py-2"
              value={form.jobChangeCount}
              onChange={(e) => updateField("jobChangeCount", e.target.value)}
              placeholder="例: 1"
            />
          </div>
        </div>

        <div className="space-y-2">
          <label className="block text-sm font-medium">得意領域・保有スキル・資格など（カンマ区切り）</label>
          <input
            className="w-full rounded border px-3 py-2"
            value={form.skills}
            onChange={(e) => updateField("skills", e.target.value)}
            placeholder="例: 提案営業, Excel, Python, 接客"
          />
        </div>

        <div className="space-y-2">
          <label className="block text-sm font-medium">職務経歴要約</label>
          <textarea
            className="w-full rounded border px-3 py-2 min-h-32"
            value={form.workHistory}
            onChange={(e) => updateField("workHistory", e.target.value)}
            placeholder="これまでの担当業務、成果、経験した役割などを簡潔に記入"
          />
        </div>

        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={form.managementExperience}
            onChange={(e) => updateField("managementExperience", e.target.checked)}
          />
          マネジメント経験あり
        </label>
      </section>

      <section className="rounded-lg border bg-white p-4 shadow-sm space-y-4">
        <h3 className="font-semibold">重視度（1〜5）</h3>

        <div className="grid gap-4 md:grid-cols-2">
          {[
            ["salaryWeight", "給与"],
            ["growthWeight", "成長機会"],
            ["stabilityWeight", "安定性"],
            ["autonomyWeight", "裁量"],
            ["meaningWeight", "納得感"]
          ].map(([key, label]) => (
            <div key={key} className="space-y-2">
              <label className="block text-sm font-medium">{label}</label>
              <select
                className="w-full rounded border px-3 py-2"
                value={form[key as keyof FormState] as string}
                onChange={(e) => updateField(key as keyof FormState, e.target.value as never)}
              >
                <option value="1">1</option>
                <option value="2">2</option>
                <option value="3">3</option>
                <option value="4">4</option>
                <option value="5">5</option>
              </select>
            </div>
          ))}
        </div>
      </section>

      {aiAnalysis && (
        <section className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
          <h3 className="font-semibold">AIプロフィール分析</h3>

          {aiAnalysis.summary && (
            <p className="text-sm text-gray-700 whitespace-pre-line">{aiAnalysis.summary}</p>
          )}

          {aiAnalysis.strengths && aiAnalysis.strengths.length > 0 && (
            <div className="space-y-1">
              <h4 className="text-sm font-medium">強み</h4>
              <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
                {aiAnalysis.strengths.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            </div>
          )}

          {aiAnalysis.transferable_skills && aiAnalysis.transferable_skills.length > 0 && (
            <div className="space-y-1">
              <h4 className="text-sm font-medium">持ち運びやすいスキル</h4>
              <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
                {aiAnalysis.transferable_skills.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            </div>
          )}

          {aiAnalysis.suitable_roles && aiAnalysis.suitable_roles.length > 0 && (
            <div className="space-y-1">
              <h4 className="text-sm font-medium">相性がありそうな職種候補</h4>
              <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
                {aiAnalysis.suitable_roles.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            </div>
          )}

          {aiAnalysis.caution_points && aiAnalysis.caution_points.length > 0 && (
            <div className="space-y-1">
              <h4 className="text-sm font-medium">見ておきたい点</h4>
              <ul className="list-disc pl-5 text-sm text-amber-700 space-y-1">
                {aiAnalysis.caution_points.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            </div>
          )}

          {aiAnalysis.reality_check && (
            <div className="rounded bg-gray-50 p-3 text-sm text-gray-700">
              {aiAnalysis.reality_check}
            </div>
          )}

          {aiAnalysis.provider && (
            <p className="text-xs text-gray-500">分析エンジン: {aiAnalysis.provider}</p>
          )}
        </section>
      )}

      <div className="flex gap-4 flex-wrap">
        <button
          onClick={handleSave}
          disabled={saving}
          className="rounded bg-black px-4 py-2 text-white disabled:opacity-50"
        >
          {saving ? "保存中..." : "保存する"}
        </button>

        <button
          onClick={handleAiAnalysis}
          disabled={aiLoading}
          className="rounded border px-4 py-2 disabled:opacity-50"
        >
          {aiLoading ? "AI分析中..." : "AIで経歴を分析する"}
        </button>

        <Link href="/recommendations" className="rounded border px-4 py-2">
          おすすめ求人へ進む
        </Link>
      </div>
    </main>
  );
}
