const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export async function chat(message, signal = null, session = {}) {
  const res = await fetch(`${BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session }),
    signal: signal
  });
  if (!res.ok) throw new Error(`Chat API ${res.status}`);
  return res.json();
}