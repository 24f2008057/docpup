export async function searchSymptoms(query, signal) {
  const params = new URLSearchParams({ q: query });
  const res = await fetch(`/api/symptoms?${params}`, { signal });
  if (!res.ok) throw new Error(`Request failed with status ${res.status}`);
  return res.json();
}