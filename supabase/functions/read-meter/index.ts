// Supabase Edge Function: read-meter
// อ่านตาราง "Measuring Data Log" จากรูปจอ SCADA ด้วย AI (Gemini ฟรี / Claude) แล้วส่งค่า kWH- / kWH+ กลับเป็น JSON
// ต้องตั้ง Secret: GEMINI_API_KEY (ฟรี จาก aistudio.google.com) หรือ ANTHROPIC_API_KEY (Supabase > Edge Functions > Secrets)
const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (b: unknown, s = 200) =>
  new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });

const PROMPT = `This photo should show a SCADA screen with a "Measuring Data Log" table.
Columns: Hour, Voltage, Current, Freq., kW, kvar, kVA, P.F., kWH-, kWH+.
The Hour column looks like "[12-10] 04:00" (month-day hour:minute).
Read every row you can see, top to bottom, keeping each kWH- and kWH+ on the same row as its Hour. Do NOT guess digits: if any digit of kWH- or kWH+ in a row is unclear, set "confident": false for that row.
Also judge the photo quality: "ok", "blurry", "dark", or "not_scada" (if it is not this table).
Reply with ONLY this JSON, nothing else:
{"quality":"ok","rows":[{"hour":"12-10 04:00","kw":-3316,"kwh_minus":13400927,"kwh_plus":17690716,"confident":true}]}`;

// kind:"stg" → จอ Power Management — อ่านกล่องเขียว GE01 P (kW) และ GE02 P (kW)
const PROMPT_STG = `This photo should show a SCADA "Power Management" screen.
Near the top there are green value boxes labelled "GE01 P (kW):" and "GE02 P (kW):" (e.g. 13231.3 and 14275.9).
Read those two values exactly, including the decimal. Do NOT guess digits: if any digit is unclear set "confident": false.
Also judge the photo quality: "ok", "blurry", "dark", or "not_scada" (if those boxes are not visible).
Reply with ONLY this JSON, nothing else:
{"quality":"ok","ge01_kw":13231.3,"ge02_kw":14275.9,"confident":true}`;

// kind:"gen" → จอ HMI โรง 2 (LS) — กล่อง Generator 1 / Generator 2 ค่า kW ตัวใหญ่สีดำบนพื้นขาว
const PROMPT_GEN = `This photo should show an HMI screen with two blue panels titled "Generator 1" and "Generator 2".
In each panel the large black number in a white box next to "kW" is the actual power (e.g. 4461 and 4224).
IGNORE the small green numbers (setpoints like 3400 or 1000) and the kvar / A / PF values.
Read the two kW values exactly. Do NOT guess digits: if any digit is unclear set "confident": false.
Also judge the photo quality: "ok", "blurry", "dark", or "not_scada" (if those panels are not visible).
Reply with ONLY this JSON, nothing else:
{"quality":"ok","gen1_kw":4461,"gen2_kw":4224,"confident":true}`;

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  try {
    const { image, media_type, kind } = await req.json();
    const prompt = kind === "stg" ? PROMPT_STG : kind === "gen" ? PROMPT_GEN : PROMPT;
    if (!image || typeof image !== "string") return json({ error: "no image" }, 400);
    if (image.length > 6_000_000) return json({ error: "image too large" }, 413);
    let txt = "", usedModel = "";
    const gkey = Deno.env.get("GEMINI_API_KEY");
    const akey = Deno.env.get("ANTHROPIC_API_KEY");
    if (gkey) {
      // Google Gemini (ฟรี) — รุ่นหลักก่อน ถ้ายุ่ง (503) ลองใหม่ แล้วสลับรุ่นสำรอง (แต่ละรุ่นมีโควตาแยกกัน)
      // รุ่นเรียงจากแม่นสุด → สำรอง (แต่ละรุ่นมีโควตาแยกกัน) · รุ่นที่ไม่มี (404) จะถูกข้ามเอง
      const models = [...new Set([Deno.env.get("GEMINI_MODEL"),
        "gemini-flash-latest", "gemini-2.5-flash", "gemini-3-flash-preview",
        "gemini-flash-lite-latest", "gemini-2.5-flash-lite",
        "gemini-2.0-flash", "gemini-2.0-flash-lite"].filter(Boolean))] as string[];
      const t0 = Date.now(), DEADLINE = 125_000; // Supabase ตัดที่ 150 วินาที
      const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
      const skip = new Set<string>(); // รุ่นที่ไม่มี/โควตาหมด → ไม่ลองซ้ำในรอบถัดไป
      let lastErr = "", lastStatus = 0;
      // วนทุกรุ่นหลายรอบจนกว่าจะได้คำตอบหรือหมดเวลา (ยุ่ง 503 มักหายในไม่กี่วินาที)
      outer: for (let round = 1; round <= 4; round++) {
        for (const model of models) {
          if (skip.has(model)) continue;
          if (Date.now() - t0 > DEADLINE) break outer;
          let r: Response, j: any;
          try {
            r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
              method: "POST",
              headers: { "x-goog-api-key": gkey, "content-type": "application/json" },
              body: JSON.stringify({
                contents: [{ parts: [{ inline_data: { mime_type: media_type || "image/jpeg", data: image } }, { text: prompt }] }],
                generationConfig: { temperature: 0, responseMimeType: "application/json" },
              }),
            });
            j = await r.json().catch(() => ({}));
          } catch (e) { lastErr = String(e); lastStatus = 503; continue; }
          if (r.ok) {
            txt = (j.candidates?.[0]?.content?.parts || []).map((p: { text?: string }) => p.text || "").join("");
            if (txt) { usedModel = model; lastErr = ""; break outer; }
            lastErr = "AI ไม่ตอบข้อความ"; lastStatus = 502; continue;
          }
          const msg = j?.error?.message || `Gemini HTTP ${r.status}`;
          if (r.status === 404 || r.status === 400) { skip.add(model); if (!lastErr) lastErr = msg; continue; } // ไม่มีรุ่นนี้
          lastErr = msg; lastStatus = r.status;
          if (r.status === 429 || /quota|exhaust/i.test(msg)) skip.add(model); // โควตารุ่นนี้หมด
        }
        if (models.every((m) => skip.has(m))) break;
        await sleep(round * 5000); // ทุกรุ่นยุ่ง → รอ 5, 10, 15 วิ แล้ววนใหม่
      }
      if (lastErr || !txt) {
        const quota = lastStatus === 429 || /quota|exhaust|rate/i.test(lastErr);
        return json({ error: lastErr || "AI ไม่ตอบ", code: quota ? "quota" : "ai_down" }, quota ? 429 : 502);
      }
    } else if (akey) {
      const r = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: { "x-api-key": akey, "anthropic-version": "2023-06-01", "content-type": "application/json" },
        body: JSON.stringify({
          model: "claude-sonnet-5-5",
          max_tokens: 3000,
          messages: [{ role: "user", content: [
            { type: "image", source: { type: "base64", media_type: media_type || "image/jpeg", data: image } },
            { type: "text", text: prompt },
          ] }],
        }),
      });
      const j = await r.json();
      if (!r.ok) return json({ error: j?.error?.message || "AI error" }, 502);
      txt = (j.content || []).find((c: { type: string }) => c.type === "text")?.text || "";
    } else {
      return json({ error: "ยังไม่ได้ตั้ง GEMINI_API_KEY ใน Supabase" }, 500);
    }
    const m = txt.match(/\{[\s\S]*\}/);
    if (!m) return json({ error: "AI อ่านไม่ออก", raw: txt.slice(0, 300) }, 422);
    const out = JSON.parse(m[0]);
    if (usedModel) out.model = usedModel;
    return json(out);
  } catch (e) {
    return json({ error: String(e) }, 500);
  }
});
