import Link from "next/link";

const STEPS = [
  { t: "Chọn vùng", d: "Bạn quyết định dùng camera và có gửi ảnh cho AI nhận diện hay không." },
  { t: "Camera trực tiếp", d: "Ứng dụng tự kiểm tra ánh sáng, độ nét và chọn khung hình tốt nhất." },
  { t: "Trả lời vài câu hỏi", d: "Dấu hiệu nguy hiểm được kiểm tra trước tiên, ở mọi bước." },
  { t: "Nhận hướng dẫn", d: "Mức độ cần chăm sóc, khi nào nên khám, chăm sóc — kèm nguồn tham khảo." },
];

export default function Home() {
  return (
    <div className="space-y-8">
      <section className="rounded-3xl bg-gradient-to-br from-brand-600 to-brand-800 p-6 text-white shadow-lg">
        <p className="text-sm font-medium text-brand-100">Your Personal Health Companion</p>
        <h1 className="mt-2 text-3xl font-bold leading-tight">Quan sát dấu hiệu ngoài da, biết khi nào cần đi khám.</h1>
        <p className="mt-3 text-brand-50">
          HealthLens hỗ trợ quan sát qua camera, hỏi thêm triệu chứng và gợi ý hướng chăm sóc. Đây là công cụ
          sàng lọc ban đầu — <strong>không phải chẩn đoán</strong>.
        </p>
        <Link
          href="/scan"
          className="mt-5 inline-flex min-h-12 items-center rounded-xl bg-white px-5 font-semibold text-brand-800 shadow hover:bg-brand-50"
        >
          Bắt đầu kiểm tra →
        </Link>
      </section>

      <Link
        href="/medical-help"
        className="flex items-center gap-3 rounded-2xl border-2 border-red-500 bg-red-50 p-4 text-red-900 dark:bg-red-950 dark:text-red-100"
      >
        <span className="text-2xl" aria-hidden>🚨</span>
        <span>
          <strong className="block">Khó thở, chảy máu không cầm, mất ý thức?</strong>
          <span className="text-sm">Đừng dùng ứng dụng — gọi 115 ngay hoặc xem hướng dẫn tìm trợ giúp.</span>
        </span>
      </Link>

      <section>
        <h2 className="text-lg font-semibold">Cách hoạt động</h2>
        <ol className="mt-3 grid gap-3 sm:grid-cols-2">
          {STEPS.map((s, i) => (
            <li key={s.t} className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <span className="grid h-7 w-7 place-items-center rounded-full bg-brand-100 text-sm font-bold text-brand-800 dark:bg-brand-900 dark:text-brand-100">{i + 1}</span>
              <p className="mt-2 font-medium">{s.t}</p>
              <p className="text-sm text-slate-600 dark:text-slate-400">{s.d}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
        <h2 className="font-semibold text-slate-900 dark:text-slate-100">Giới hạn cần biết</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>Hỗ trợ: khuôn mặt, da, vết thương. Đang thử nghiệm: mắt, miệng, răng, da đầu, móng, tay/chân, nốt ruồi.</li>
          <li>Không đánh giá bệnh gan, thận, tim, tiểu đường, ung thư hay sức khỏe toàn thân qua ngoại hình.</li>
          <li>Không nhận diện danh tính khuôn mặt. <strong>Không lưu dữ liệu</strong>: ảnh không được giữ lại, kết quả tự xóa sau 30 phút.</li>
          <li>Nội dung hướng dẫn là bản nháp, chưa được chuyên gia y tế kiểm duyệt.</li>
        </ul>
      </section>
    </div>
  );
}
