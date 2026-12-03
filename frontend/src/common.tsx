import { useQuery } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertCircle, FolderOpen } from 'lucide-react';
import { api, type Book } from './api';

export function useBooks() {
  return useQuery({ queryKey: ['books'], queryFn: () => api<Book[]>('/books') });
}
export function ErrorNote({ error }: { error?: unknown }) {
  return error ? <div className="notice error" role="alert"><AlertCircle size={17}/>{error instanceof Error ? error.message : String(error)}</div> : null;
}
export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <div className="empty"><FolderOpen size={25}/><strong>{title}</strong>{children && <div>{children}</div>}</div>;
}
export function Heading({ title, subtitle, children }: { title: string; subtitle?: string; children?: ReactNode }) {
  return <header className="page-heading"><div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>{children}</header>;
}
export function useBookChoice() {
  const [params, setParams] = useSearchParams();
  const books = useBooks();
  const id = params.get('book') || books.data?.[0]?.id || '';
  return { books, id, select: (value: string) => setParams({ book: value }) };
}
export function BookSelect({ books, id, select }: ReturnType<typeof useBookChoice>) {
  return <label className="field">Libro<select value={id} onChange={event => select(event.target.value)}>
    <option value="" disabled>Selecciona un libro</option>{books.data?.map(book => <option key={book.id} value={book.id}>{book.title}</option>)}
  </select></label>;
}
