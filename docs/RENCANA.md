# Sentry Agent Tracing Challenge - Rencana

- Resmi: https://dev.to/challenges/sentry-2026-12-02
- Deadline: 27 Des 2026 23:59 PST = 28 Des 2026 14:59 WIB
- Hadiah: 3 pemenang x $1.000 + DEV++ + badge
- Gratis: plan Developer Sentry termasuk Agent Tracing, tanpa promo code
- Entry: 1 post DEV, tag #sentrychallenge, umur 18+, tim maks 4 orang
- Wajib: traces nyata ke Sentry (model calls, tool calls, token usage),
  screenshot traces, write-up performa + yang salah + cara fix, demo
  video atau link hidup. Bonus: Conversations, broken tool calls,
  wasted tokens.
- Bahasa Inggris untuk eligible hadiah.

## Konsep: QueueTrace

Agent triage catatan kerja berantakan jadi antrean deadline
(OVERDUE/BLOCKED), tool parse_date + dedupe_items, model Groq free tier
openai/gpt-oss-20b (OpenAI-compatible, bisa diganti endpoint lain).
Dua mode: buggy (kirim ulang notes penuh tiap loop, retry tool rusak
tanpa batas) vs fixed (dedupe dulu, history ringkas, tool error tidak
di-retry). Cerita postingan: traces menunjukkan token terbuang dan
broken tool call, lalu fix-nya diukur dari traces juga.

## Bukti fondasi (21 Des 2026)

- sentry-sdk 3.1.0, manual instrumentation gen_ai.invoke_agent /
  gen_ai.chat / gen_ai.execute_tool + conversation id.
- Tes 3/3 lolos.
- Run fixed nyata (Groq): 5 model calls, 4 tool calls, 1 tool error
  (tanggal mustahil 2026-13-40), 2.315 input tokens, 374 output
  tokens, 7,19 detik. Belum terkirim ke Sentry (DSN belum ada).
- Bug nyata ketemu saat run pertama: span.set_status tidak ada di
  SDK 3.x, diganti span.status = "error".
- Run buggy pembanding belum dapat angka: Groq free tier kena rate
  limit 429 (10 RPM). Jalankan lagi nanti, jangan karang angka.

## Sisa sebelum posting

1. User buat akun/proyek Sentry gratis, DSN masuk Secure Vault
   (jangan di chat). Ini satu-satunya langkah manusia.
2. Run buggy + fixed terkirim ke Sentry, ambil screenshot
   Explore -> Agents (Conversations, Traces, LLM Calls) + waterfall.
3. Angka pembanding buggy vs fixed dari traces asli.
4. Demo video singkat atau link hidup.
5. Draft DEV final bahasa Inggris, posting atas persetujuan user.

## Pola 5 agent

A (Muse ini): integrasi + verifikasi. B-E: prompt siap forward di
docs/prompt-sudut-b-e.md. B-E tidak posting/daftar/submit sendiri.
