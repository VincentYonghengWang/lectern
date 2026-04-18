function resolveApiBase() {
  if (import.meta.env.VITE_API_BASE) {
    return import.meta.env.VITE_API_BASE;
  }

  const { protocol, hostname } = window.location;
  return `${protocol}//${hostname}:8000`;
}

const API_BASE = resolveApiBase();

export async function fetchHealth() {
  const response = await fetch(`${API_BASE}/api/health`);
  if (!response.ok) throw new Error("Health check failed");
  return response.json();
}

export async function fetchPersonas() {
  const response = await fetch(`${API_BASE}/api/personas`);
  if (!response.ok) throw new Error("Unable to load presenters");
  return response.json();
}

export async function createJob({ slides, scriptText, personaId }) {
  const form = new FormData();
  slides.forEach((file) => form.append("slides", file, file.name));
  form.append("script_text", scriptText);
  form.append("persona_id", personaId);
  const response = await fetch(`${API_BASE}/api/jobs`, {
    method: "POST",
    body: form,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Unable to create job");
  return data;
}

export async function getJob(jobId) {
  const response = await fetch(`${API_BASE}/api/jobs/${jobId}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Unable to fetch job");
  return data;
}
