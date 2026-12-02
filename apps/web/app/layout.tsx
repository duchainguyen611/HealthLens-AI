import type { Metadata, Viewport } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "HealthLens AI — Trợ lý quan sát sức khỏe",
  description: "Prototype hỗ trợ quan sát dấu hiệu ngoài da, sàng lọc ban đầu và hướng dẫn tìm trợ giúp y tế.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#0d8b7f" },
    { media: "(prefers-color-scheme: dark)", color: "#123f3c" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi">
      <body className="min-h-dvh flex flex-col">
        <header className="no-print sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
          <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 px-4 py-3">
            <Link href="/" className="flex items-center gap-2 font-semibold text-brand-700 dark:text-brand-200">
              <span aria-hidden className="grid h-8 w-8 place-items-center rounded-lg bg-brand-600 text-white">◎</span>
              HealthLens AI
            </Link>
            <nav className="flex items-center gap-1 text-sm">
              <Link
                href="/medical-help"
                className="rounded-md bg-red-600 px-2.5 py-1.5 font-semibold text-white hover:bg-red-700"
              >
                Khẩn cấp
              </Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-6">{children}</main>
        <footer className="no-print border-t border-slate-200 px-4 py-4 text-center text-xs text-slate-500 dark:border-slate-800">
          Prototype — không phải thiết bị y tế, không thay thế chẩn đoán của bác sĩ. Không lưu dữ liệu: kết quả tự xóa sau 30 phút.
          Cấp cứu tại Việt Nam: gọi{" "}
          <a href="tel:115" className="font-semibold text-red-600 underline">115</a>.
          <p className="mt-2 font-medium text-slate-600 dark:text-slate-400">Made by Nguyễn Đức Hải</p>
        </footer>
      </body>
    </html>
  );
}
