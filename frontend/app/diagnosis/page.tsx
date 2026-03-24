"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { API_BASE_URL } from "../lib/api";

type Question = {
  id: string;
  axis_key: string;
  axis_label: string;
  question: string;
  direction: number;
};

const OPTIONS = [
  { label: "かなりそう思う", value: 2 },
  { label: "ややそう思う", value: 1 },
  { label: "どちらでもない", value: 0 },
  { label: "あまりそう思わない", value: -1 },
  { label: "まったくそう思わない", value: -2 }
];

export default function DiagnosisPage() {
  const router = useRouter();
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchQuestions = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/diagnosis/questions`);
        if (!res.ok) {
          throw new Error("質問の取得に失敗しました");
        }
        const data = await res.json();
        setQuestions(data.questions || []);
      } catch (e) {
        setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
      } finally {
        setLoading(false);
      }
    };

    fetchQuestions();
  }, []);

  const handleChange = (questionId: string, value: number) => {
    setAnswers((prev) => ({
      ...prev,
      [questionId]: value
    }));
  };

  const allAnswered = questions.length > 0 && questions.every((q) => q.id in answers);

  const handleSubmit = async () => {
    if (!allAnswered) {
      setError("すべての質問に回答してください。");
      return;
    }

    setSubmitting(true);
    setError("");

    try {
      const payload = {
        user_id: 1,
        answers: questions.map((q) => ({
          question_id: q.id,
          answer_value: answers[q.id]
        }))
      };

      const res = await fetch(`${API_BASE_URL}/diagnosis/answers`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        throw new Error("診断結果の送信に失敗しました");
      }

      router.push("/diagnosis/result");
    } catch (e) {
      setError(e instanceof Error ? e.message : "不明なエラーが発生しました");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <main>読み込み中です...</main>;
  }

  return (
    <main className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">診断ページ</h2>
        <p className="text-sm text-gray-600 mt-2">
          仕事に対する価値観や傾向を把握するための質問です。直感に近いものを選んでください。
        </p>
      </div>

      {error && (
        <div className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="space-y-6">
        {questions.map((q, index) => (
          <section key={q.id} className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
            <div className="text-sm text-gray-500">
              Q{index + 1} / {questions.length} ・ {q.axis_label}
            </div>
            <h3 className="font-medium">{q.question}</h3>

            <div className="grid gap-2 md:grid-cols-5">
              {OPTIONS.map((option) => {
                const checked = answers[q.id] === option.value;
                return (
                  <label
                    key={option.value}
                    className={`cursor-pointer rounded border p-3 text-sm ${
                      checked ? "border-blue-500 bg-blue-50" : "border-gray-200 bg-white"
                    }`}
                  >
                    <input
                      type="radio"
                      name={q.id}
                      className="mr-2"
                      checked={checked}
                      onChange={() => handleChange(q.id, option.value)}
                    />
                    {option.label}
                  </label>
                );
              })}
            </div>
          </section>
        ))}
      </div>

      <div className="flex items-center gap-4">
        <button
          onClick={handleSubmit}
          disabled={!allAnswered || submitting}
          className="rounded bg-black px-4 py-2 text-white disabled:cursor-not-allowed disabled:opacity-50"
        >
          {submitting ? "送信中..." : "診断結果を見る"}
        </button>
        <span className="text-sm text-gray-600">
          回答済み: {Object.keys(answers).length} / {questions.length}
        </span>
      </div>
    </main>
  );
}
