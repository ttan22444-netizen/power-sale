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

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  try {
    const { image, media_type } = await req.json();
    if (!image || typeof image !== "string") return json({ error: "no image" }, 400);
    if (image.length > 6_000_000) return json({ error: "image too large" }, 413);
    let txt = "";
    const gkey = Deno.env.get("GEMINI_API_KEY");
    const akey = Deno.env.get("ANTHROPIC_API_KEY");
    if (gkey) {
      // Google Gemini (ฟรี) — ลองชื่อรุ่นตามลำดับ
      const models = [Deno.env.get("GEMINI_MODEL"), "gemini-flash-latest"].filter(Boolean);
      let lastErr = "";
      for (const model of models) {
        const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
          method: "POST",
          headers: { "x-goog-api-key": gkey, "content-type": "application/json" },
          body: JSON.stringify({
            contents: [{ parts: [{ inline_data: { mime_type: media_type || "image/jpeg", data: image } }, { text: PROMPT }] }],
            generationConfig: { temperature: 0, responseMimeType: "application/json" },
          }),
        });
        const j = await r.json();
        if (r.ok) { txt = (j.candidates?.[0]?.content?.parts || []).map((p: { text?: string }) => p.text || "").join(""); lastErr = ""; break; }
        lastErr = j?.error?.message || `Gemini HTTP ${r.status}`;
        if (r.status !== 404 && r.status !== 400) break;
      }
      if (lastErr) return json({ error: lastErr, code: /quota|exhaust|rate/i.test(lastErr) ? "quota" : "ai_down" }, /quota|exhaust|rate/i.test(lastErr) ? 429 : 502);
    } else if (akey) {
      const r = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: { "x-api-key": akey, "anthropic-version": "2023-06-01", "content-type": "application/json" },
        body: JSON.stringify({
          model: "claude-sonnet-5-5",
          max_tokens: 3000,
          messages: [{ role: "user", content: [
            { type: "image", source: { type: "base64", media_type: media_type || "image/jpeg", data: image } },
            { type: "text", text: PROMPT },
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
    return json(JSON.parse(m[0]));
  } catch (e) {
    return json({ error: String(e) }, 500);
  }
});
