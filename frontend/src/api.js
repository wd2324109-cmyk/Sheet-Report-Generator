const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:5000";

async function handle(res) {
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data.error) msg = data.error;
    } catch {
      /* ignore */
    }
    throw new Error(msg);
  }
  return res.json();
}

export async function uploadFile(file) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/api/upload`, { method: "POST", body: form });
  return handle(res);
}

export async function switchSheet(sessionId, sheetName) {
  const res = await fetch(`${API_BASE}/api/sheet`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, sheet_name: sheetName }),
  });
  return handle(res);
}

export async function generateReport(payload) {
  const res = await fetch(`${API_BASE}/api/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handle(res);
}

export function downloadUrl(filename) {
  return `${API_BASE}/api/download/${filename}`;
}
