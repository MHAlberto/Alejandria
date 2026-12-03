export type Book = { id: string; title: string; author: string; pages: number; sha256: string; digital: number; created: number };
export type Job = { id: string; book: string; state: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled'; kind: string; progress: number; total: number; error?: string; params: { first?: number; last?: number; engine?: string; format?: string; final?: boolean } };
export type Chapter = { id: string; title: string; first: number; last: number; approved: number };
export type Origin = { anchor: string; page: number; run: string; chapter?: string };
export type Manuscript = { id: string | null; markdown: string; origin: Origin[] };
export type Revision = { id: string; created: number };
export type OCR = { engine: string; version: string; page: number; text?: string; width: number; height: number; duration?: number; words?: { text: string; confidence: number; bbox: [number, number, number, number] }[]; raw?: string; raw_format?: string };
export type Engine = { engine: string; version?: string; model?: string; state: string; languages?: string[] };
export type Review = { id: string; page: number; severity: string; kind: string; state: string; recognized: string; proposed: string; reason: string; author: string };
export const jobNames: Record<string, string> = { queued: 'En cola', running: 'En curso', completed: 'Completado', failed: 'Fallido', cancelled: 'Cancelado' };
export const types: Record<string, string> = { ocr: 'OCR', preprocess: 'Preprocesamiento', export: 'Exportación' };
export const url = (path: string) => '/api/v1' + path;
export const bookPath = (id: string) => '/books/' + id;
export function date(seconds: number) { return new Intl.DateTimeFormat('es-MX', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(seconds * 1000)); }

export async function api<T>(path: string, body?: unknown, method?: string): Promise<T> {
  const response = await fetch(url(path), body === undefined ? undefined : {
    method: method || 'POST',
    ...(body instanceof FormData ? { body } : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = Array.isArray(data.detail) ? data.detail.map((item: { msg: string }) => item.msg).join('. ') : data.detail;
    throw new Error(message || 'La solicitud falló (' + response.status + ').');
  }
  return response.json();
}
