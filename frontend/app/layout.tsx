import "./globals.css";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata = {
  title: "Job Agent MVP",
  description: "就職・転職支援AIエージェント MVP"
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="ja">
      <body>
        <div className="max-w-5xl mx-auto p-6">
          <header className="mb-8">
            <h1 className="text-2xl font-bold mb-3">就職・転職支援AIエージェント MVP</h1>
            <nav className="flex gap-4 text-sm underline flex-wrap">
              <Link href="/">Home</Link>
              <Link href="/diagnosis">診断</Link>
              <Link href="/preferences">希望条件</Link>
              <Link href="/recommendations">おすすめ求人</Link>
              <Link href="/url-eval">URL相性チェック</Link>
              <Link href="/admin/import">管理</Link>
            </nav>
          </header>
          {children}
        </div>
      </body>
    </html>
  );
}
