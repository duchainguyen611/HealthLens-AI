import Link from "next/link";

const EMERGENCY_SIGNS = [
  "Khó thở, thở rít, sưng môi, lưỡi hoặc họng",
  "Mất ý thức, lơ mơ, co giật, lú lẫn đột ngột",
  "Chảy máu nhiều không cầm được dù đã ép chặt",
  "Đau ngực, vã mồ hôi",
  "Phát ban kèm sốt, cứng cổ hoặc ban không mất màu khi ấn",
  "Da phồng rộp, bong tróc diện rộng",
];

export default function MedicalHelp() {
  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold">Tìm trợ giúp y tế</h1>

      <a href="tel:115" className="flex items-center justify-center gap-2 rounded-2xl bg-red-600 py-5 text-2xl font-bold text-white shadow-lg hover:bg-red-700">
        📞 Gọi cấp cứu 115
      </a>

      <section className="rounded-2xl border-2 border-red-300 bg-white p-4 dark:border-red-800 dark:bg-slate-900">
        <h2 className="font-semibold text-red-700 dark:text-red-300">Gọi 115 hoặc đến cơ sở y tế ngay nếu có:</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{EMERGENCY_SIGNS.map((s) => <li key={s}>{s}</li>)}</ul>
        <p className="mt-3 text-sm">Không chờ kết quả từ ứng dụng. Nếu được, nhờ người bên cạnh hỗ trợ.</p>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-4 text-sm dark:border-slate-800 dark:bg-slate-900">
        <h2 className="font-semibold">Khi gọi cấp cứu, hãy chuẩn bị</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>Địa chỉ chính xác, điểm mốc dễ nhận biết.</li>
          <li>Tình trạng hiện tại: tỉnh hay không, thở thế nào, chảy máu ở đâu.</li>
          <li>Tuổi, bệnh nền, thuốc đang dùng, dị ứng nếu biết.</li>
        </ul>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-4 text-sm dark:border-slate-800 dark:bg-slate-900">
        <h2 className="font-semibold">Không khẩn cấp nhưng cần khám</h2>
        <p className="mt-1">Liên hệ trạm y tế, phòng khám hoặc bệnh viện gần nhà. Mang theo báo cáo từ ứng dụng (nút “In / lưu PDF”) nếu hữu ích — đây chỉ là thông tin tham khảo cho bác sĩ.</p>
        <a
          href="https://www.google.com/maps/search/?api=1&query=b%E1%BB%87nh%20vi%E1%BB%87n"
          target="_blank"
          rel="noopener noreferrer"
          className="mt-3 inline-flex min-h-11 items-center rounded-xl border border-slate-300 px-4 font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
        >
          🗺 Tìm bệnh viện gần tôi (mở Google Maps)
        </a>
        <p className="mt-1 text-xs text-slate-500">HealthLens không đọc hay gửi vị trí của bạn; Google Maps sẽ tự hỏi quyền vị trí nếu cần.</p>
      </section>

      <Link href="/" className="block text-center text-sm underline">Về trang chủ</Link>
    </div>
  );
}
