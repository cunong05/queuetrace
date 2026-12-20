Kerjakan satu sudut untuk proyek QueueTrace, entry Sentry Agent Tracing
Challenge DEV. Aturan resmi: https://dev.to/challenges/sentry-2026-12-02
Deadline 28 Des 2026 14:59 WIB. Repo: https://github.com/cunong05/queuetrace

Konteks: QueueTrace adalah agent Python yang mengubah catatan kerja
berantakan jadi antrean deadline, tool parse_date + dedupe_items, model
Groq free tier openai/gpt-oss-20b, tracing manual sentry-sdk 3.x
(gen_ai.invoke_agent / gen_ai.chat / gen_ai.execute_tool + conversation
id). Dua mode: buggy (kirim ulang notes penuh tiap loop, retry tool
rusak tanpa batas) vs fixed (dedupe dulu, history ringkas, tool error
tidak di-retry). Fondasi sudah jalan: tes 3/3, run fixed nyata 5 model
calls, 4 tool calls, 1 tool error, 2.315 input tokens, 7,19 detik.

Aturan umum: gratis saja, jangan daftar akun berbayar, jangan posting,
jangan submit, jangan buat akun Sentry. Jangan karang angka atau hasil
tes. Tandai yang belum terverifikasi. Kembalikan hasil format standar:
sudut; yang dikerjakan; bukti (output perintah atau link resmi); file
diubah/dibuat dengan path lengkap; risiko/celah; usulan integrasi.

SUDUT B - Perkuat agent dan mode buggy/fixed:
Tambah penanganan rate limit 429 dengan backoff sopan, dan pastikan
mode buggy benar-benar menunjukkan pemborosan token serta retry tool
rusak yang terlihat di traces, tanpa membuat run tidak pernah selesai.
Buktikan dengan tes. Jangan ubah format span yang sudah ada.

SUDUT C - Naskah demo video:
Buat naskah demo maksimal 2 menit: terminal run buggy, traces Sentry
(Conversations, waterfall, broken tool call, token), lalu run fixed
dan perbandingannya. Tulis langkah rekam persisnya, termasuk screenshot
wajib dari Sentry. Jangan karang angka, pakai slot [ANGKA DARI TRACES].

SUDUT D - Verifikasi dokumentasi Sentry:
Cek dokumentasi resmi Sentry Agent Tracing untuk Python. Verifikasi
nama span, atribut gen_ai.*, conversation id, dan data_collection yang
dipakai queuetrace/tracing.py sudah sesuai. Usulkan perbaikan konkret
bila ada yang kurang, dengan link resmi sebagai bukti.

SUDUT E - Draft postingan DEV:
Tulis draft bahasa Inggris mengikuti template challenge: How I Traced
My Agent, performa (latency, tokens, cost), what went wrong, how I
fixed it, bonus (Conversations, broken tool calls, wasted tokens).
Pakai hanya angka nyata di atas, slot [..] untuk angka traces dan link
video. Tanpa em dash. Jangan posting.
