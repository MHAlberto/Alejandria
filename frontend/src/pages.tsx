import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowUpRight, BookOpen, ChevronRight, FileText, Search, Upload } from 'lucide-react';
import { useRef, useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, bookPath, date, jobNames, types, url, type Book, type Engine, type Job, type Review } from './api';
import { BookSelect, Empty, ErrorNote, Heading, useBookChoice, useBooks } from './common';

type System = { books: number; pages: number; chapters: number; reviews: number; active_jobs: number };
const metrics: [keyof System, string][] = [['books','Libros registrados'], ['pages','Páginas en el archivo'], ['chapters','Capítulos registrados'], ['reviews','Incidencias abiertas'], ['active_jobs','Trabajos activos']];
const useEngines = () => useQuery({ queryKey: ['engines'], queryFn: () => api<Engine[]>('/engines'), refetchInterval: 15000 });
export function Home() {
  const stats = useQuery({ queryKey: ['system'], queryFn: () => api<System>('/system'), refetchInterval: 5000 });
  const books = useBooks();
  const events = useQuery({ queryKey: ['notifications'], queryFn: () => api<{ id: number; message: string; created: number }[]>('/notifications'), refetchInterval: 3500 });
  const engines = useEngines();
  return <><Heading title="Inicio" subtitle="Biblioteca y actividad de trabajo"><Link className="button primary" to="/digitalizar"><Upload size={16}/> Importar PDF</Link></Heading>
    <ErrorNote error={stats.error || books.error || events.error || engines.error}/>
    <div className="metrics">{metrics.map(([key,label]) => <div key={key}><span>{label}</span><strong>{stats.data?.[key] ?? '…'}</strong></div>)}</div>
    <div className="overview"><section className="section"><div className="section-head"><h2>Biblioteca reciente</h2><Link to="/biblioteca">Ver biblioteca <ChevronRight size={15}/></Link></div>
      {books.isSuccess && books.data.length === 0 ? <Empty title="Tu biblioteca está vacía"><Link to="/digitalizar">Importa el primer PDF</Link></Empty> : books.data?.slice(0,5).map(book =>
        <Link className="list-row" key={book.id} to={'/editor/' + book.id}><BookOpen size={17}/><span><strong>{book.title}</strong><small>{book.author || 'Autor sin registrar'}</small></span><span>{book.pages} págs.</span><ArrowUpRight size={15}/></Link>)}</section>
      <section className="section"><div className="section-head"><h2>Motores de reconocimiento</h2><Link to="/modelos">Modelos <ChevronRight size={15}/></Link></div>
        {engines.data?.map(engine => <div className="list-row" key={engine.engine}><span className={'status-dot ' + (engine.state === 'ready' ? 'on' : '')}/><strong>{engine.engine}</strong><span className="push">{engine.state === 'ready' ? 'Disponible' : 'Sin conexión'}</span></div>)}
      </section></div>
    <section className="section"><div className="section-head"><h2>Actividad reciente</h2></div>
      {events.isSuccess && !events.data.length && <Empty title="No hay actividad registrada"/>}
      {events.data?.slice(0,8).map(event => <div className="list-row" key={event.id}><FileText size={16}/><span>{event.message}</span><small className="push">{date(event.created)}</small></div>)}
    </section></>;
}
export function Library() {
  const books = useBooks();
  const [search, setSearch] = useState('');
  const [author, setAuthor] = useState('');
  const authors = [...new Set(books.data?.map(book => book.author).filter(Boolean))].sort();
  const filtered = books.data?.filter(book => (!author || book.author === author) && (book.title + ' ' + book.author).toLowerCase().includes(search.toLowerCase()));
  return <><Heading title="Biblioteca"><Link className="button primary" to="/digitalizar"><Upload size={16}/> Importar PDF</Link></Heading>
    <ErrorNote error={books.error}/><div className="toolbar"><label className="search"><Search size={16}/><input placeholder="Buscar por título o autor" aria-label="Buscar libros" value={search} onChange={e => setSearch(e.target.value)}/></label>
      <select aria-label="Filtrar por autor" value={author} onChange={e => setAuthor(e.target.value)}><option value="">Todos los autores</option>{authors.map(name => <option key={name}>{name}</option>)}</select></div>
    {books.isLoading && <p role="status">Cargando biblioteca…</p>}
    {filtered?.length === 0 && <Empty title="No se encontraron libros"><Link to="/digitalizar">Importar PDF</Link></Empty>}
    <div className="book-grid">{filtered?.map(book => <article className="section book-card" key={book.id}><Link to={'/editor/' + book.id}><div className="book-cover"><img alt="" loading="lazy" src={url(bookPath(book.id) + '/pages/1/image?dpi=72')}/></div>
      <h2>{book.title}</h2></Link><p>{book.author || 'Autor sin registrar'}</p><footer><span>{book.pages} páginas</span><Link to={'/exportaciones?book=' + book.id}>Exportaciones</Link></footer></article>)}</div></>;
}
export function ImportBook() {
  const picker = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File>();
  const [drag, setDrag] = useState(false);
  const query = useQueryClient();
  const navigate = useNavigate();
  const upload = useMutation({ mutationFn: (form: FormData) => api<Book>('/books', form), onSuccess: book => {
    query.invalidateQueries({ queryKey: ['books'] }); navigate('/editor/' + book.id);
  } });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) return;
    const form = new FormData(event.currentTarget);
    form.set('file', file);
    upload.mutate(form);
  }
  return <><Heading title="Digitalizar libro" subtitle="Importa el escaneo original para iniciar su preservación."/><form className="section import-form" onSubmit={submit}>
    <button type="button" className={'dropzone ' + (drag ? 'dragging' : '')} onClick={() => picker.current?.click()} onDragOver={event => { event.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
      onDrop={event => { event.preventDefault(); setDrag(false); setFile(event.dataTransfer.files[0]); }}>
      <Upload size={28}/><strong>{file?.name || 'Arrastra un PDF o selecciona un archivo'}</strong>
      <span>{file ? (file.size / (1024 * 1024)).toFixed(2) + ' MB' : 'Archivo PDF'}</span>
    </button>
    <input ref={picker} type="file" accept="application/pdf,.pdf" hidden onChange={event => setFile(event.target.files?.[0])}/>
    <div className="form-grid"><label className="field">Título<input name="title" maxLength={300} placeholder="Opcional"/></label><label className="field">Autor<input name="author" maxLength={300} placeholder="Opcional"/></label></div>
    <ErrorNote error={upload.error}/><div><button className="primary" disabled={upload.isPending || !file}>{upload.isPending ? 'Importando…' : 'Importar PDF'}</button></div>
  </form></>;
}
function JobRow({ job }: { job: Job }) {
  const cache = useQueryClient();
  const [expanded, setExpanded] = useState(false);
  const logs = useQuery({ queryKey: ['logs', job.id], queryFn: () => api<{ id: number; message: string }[]>('/jobs/' + job.id + '/logs'), enabled: expanded, refetchInterval: 2000 });
  const action = useMutation({ mutationFn: (name: string) => api('/jobs/' + job.id + '/' + name, {}),
    onSuccess: () => cache.invalidateQueries({ queryKey: ['jobs'] }) });
  return <div className="job-row"><div className="list-row"><span><strong>{types[job.kind] || job.kind} {job.params.engine || job.params.format}</strong><small>{job.id.slice(0,8)} · {job.error || jobNames[job.state]}</small></span><progress className="push" value={job.progress} max={job.total} aria-label="Progreso"/><span>{job.progress}/{job.total}</span>
    <button onClick={() => setExpanded(!expanded)} aria-expanded={expanded}>Registros</button>
    {['queued','running'].includes(job.state) && <button disabled={action.isPending} onClick={() => action.mutate('cancel')}>Cancelar</button>}
    {['failed','cancelled'].includes(job.state) && <button disabled={action.isPending} onClick={() => action.mutate('retry')}>Reintentar</button>}</div>
    <ErrorNote error={action.error || logs.error}/>{expanded && <ol className="logs">{logs.data?.map(log => <li key={log.id}>{log.message}</li>)}</ol>}</div>;
}
export function Jobs() {
  const jobs = useQuery({ queryKey: ['jobs'], queryFn: () => api<Job[]>('/jobs'), refetchInterval: 1600 });
  return <><Heading title="Trabajos" subtitle="Progreso y registros de procesamiento"/><ErrorNote error={jobs.error}/><section className="section">{jobs.data?.map(job => <JobRow key={job.id} job={job}/>)}{jobs.isSuccess && !jobs.data.length && <Empty title="No hay trabajos registrados"/>}</section></>;
}
export function Models() {
  const engines = useEngines();
  return <><Heading title="Modelos" subtitle="Disponibilidad de motores locales"/><ErrorNote error={engines.error}/><section className="section">
    {engines.data?.map(model => <div className="list-row" key={model.engine}><span className={'status-dot ' + (model.state === 'ready' ? 'on' : '')}/><span><strong>{model.engine}</strong><small>{model.model || 'Perfil opcional'}</small></span><span className="push">{model.version || 'Sin conexión'}</span><small>{model.languages?.join(', ')}</small></div>)}
  </section></>;
}
export function Reviews() {
  const choice = useBookChoice();
  return <><Heading title="Revisiones"/><BookSelect {...choice}/>{choice.id && <ReviewQueue key={choice.id} id={choice.id}/>}</>;
}
function ReviewQueue({ id }: { id: string }) {
  const path = bookPath(id);
  const cache = useQueryClient();
  const [state, setState] = useState('');
  const reviews = useQuery({ queryKey: ['reviews',id,state], queryFn: () => api<Review[]>(path + '/reviews' + (state ? '?state=' + state : '')) });
  const change = useMutation({ mutationFn: ({ review, state, proposed }: { review: string; state: string; proposed?: string }) => api(path + '/reviews/' + review + '/decision', { state, proposed }), onSuccess: () => cache.invalidateQueries({ queryKey: ['reviews',id] }) });
  const add = useMutation({ mutationFn: (form: FormData) => api(path + '/reviews', { page: Number(form.get('page')), kind: 'transcription', severity: form.get('severity'), recognized: form.get('recognized'), proposed: form.get('proposed'), reason: form.get('reason') }), onSuccess: () => cache.invalidateQueries({ queryKey: ['reviews',id] }) });
  return <><details className="section inset"><summary>Registrar incidencia</summary><form className="form-grid" onSubmit={event => { event.preventDefault(); add.mutate(new FormData(event.currentTarget)); }}>
    <label className="field">Página<input type="number" min="1" name="page" defaultValue="1" required/></label>
    <label className="field">Gravedad<select name="severity" defaultValue="medium"><option value="medium">Media</option><option value="low">Baja</option><option value="high">Alta</option><option value="critical">Crítica</option><option value="informational">Informativa</option></select></label>
    <label className="field">Texto reconocido<input name="recognized"/></label><label className="field">Propuesta<input name="proposed"/></label><label className="field">Justificación<input name="reason" required/></label><button className="primary" disabled={add.isPending}>Registrar incidencia</button>{add.isSuccess && <p role="status">Incidencia registrada.</p>}
  </form></details><ErrorNote error={add.error || reviews.error || change.error}/>
  <div className="toolbar"><label>Estado <select value={state} onChange={event => setState(event.target.value)}><option value="">Todos</option><option value="open">Abiertas</option><option value="proposed">Propuestas</option><option value="accepted">Aceptadas</option><option value="rejected">Rechazadas</option><option value="resolved">Resueltas</option></select></label></div>
  {reviews.data?.length === 0 && <Empty title="No hay incidencias para este filtro"/>}
  {reviews.data?.map(review => <article className="section inset" key={review.id}><h2>Página {review.page} · {review.severity}</h2><small>{review.state} · {review.author}</small><p>{review.reason}</p><p><Link to={'/editor/' + id + '?page=' + review.page}>Ver original</Link></p><p>{review.recognized}</p>
    <form className="toolbar" onSubmit={event => { event.preventDefault(); change.mutate({ review: review.id, state: 'accepted', proposed: String(new FormData(event.currentTarget).get('proposed')) }); }}>
      <label className="field">Propuesta<input name="proposed" defaultValue={review.proposed} readOnly={!['open','proposed'].includes(review.state)}/></label>
      {['open','proposed'].includes(review.state) && <><button className="primary" disabled={change.isPending}>Aceptar propuesta</button><button type="button" disabled={change.isPending} onClick={() => change.mutate({ review: review.id, state: 'rejected' })}>Rechazar</button></>}
    </form><ReviewHistory path={path} review={review.id}/></article>)}</>;
}
function ReviewHistory({ path, review }: { path: string; review: string }) {
  const [open, setOpen] = useState(false);
  const history = useQuery({ queryKey: ['review-history',path,review], queryFn: () => api<{id: number; actor: string; state: string; created: number}[]>(path + '/reviews/' + review + '/history'), enabled: open, refetchInterval: 2500 });
  return <details onToggle={event => setOpen(event.currentTarget.open)}><summary>Historial</summary><ErrorNote error={history.error}/><ul>{history.data?.map(event => <li key={event.id}>{date(event.created)} · {event.actor} · {event.state}</li>)}</ul></details>;
}
type Template = { name: string; font: string; size: string; margin: string; formats: string[] };
const useTemplates = () => useQuery({ queryKey: ['templates'], queryFn: () => api<Record<string, Template>>('/templates') });
export function Templates() {
  const items = useTemplates();
  return <><Heading title="Plantillas editoriales"/><ErrorNote error={items.error}/><div className="book-grid">{Object.entries(items.data || {}).map(([key,item]) => <article className="section inset" key={key}><div className={'type-specimen ' + key}>Un libro</div><h2>{item.name}</h2><p>{item.font} · {item.size}</p><small>Márgenes de {item.margin}</small></article>)}</div></>;
}
export function Exports() {
  const choice = useBookChoice();
  return <><Heading title="Exportaciones"/><BookSelect {...choice}/>{choice.id && <ExportQueue key={choice.id} id={choice.id}/>}</>;
}
function ExportQueue({ id }: { id: string }) {
  const templates = useTemplates();
  const [format, setFormat] = useState('epub');
  const editorial = format === 'pdf' || format === 'epub';
  const path = bookPath(id) + '/exports';
  const cache = useQueryClient();
  const items = useQuery({ queryKey: ['exports',id], queryFn: () => api<Job[]>(path), refetchInterval: 2000 });
  const build = useMutation({ mutationFn: (form: FormData) => api(path, { format: form.get('format'), template: form.get('template'), final: form.has('final') }), onSuccess: () => cache.invalidateQueries({ queryKey: ['exports',id] }) });
  return <><form className="section inset toolbar" onSubmit={event => { event.preventDefault(); build.mutate(new FormData(event.currentTarget)); }}><label className="field">Formato<select name="format" value={format} onChange={event => setFormat(event.target.value)}><option value="epub">EPUB 3</option><option value="pdf">PDF editorial</option><option value="md">Markdown</option><option value="searchable">PDF buscable</option></select></label>
    {editorial && <label className="field">Plantilla<select key={format} name="template">{Object.entries(templates.data || {}).filter(([, item]) => item.formats.includes(format)).map(([key, item]) => <option key={key} value={key}>{item.name}</option>)}</select></label>}{format !== 'searchable' && <label><input name="final" type="checkbox"/> Edición aprobada</label>}<button className="primary" disabled={build.isPending || (editorial && !templates.data)}>Generar exportación</button></form>
    <ErrorNote error={build.error || items.error || templates.error}/><section className="section">{items.data?.map(job => <div className="list-row" key={job.id}><span><strong>{job.params.format?.toUpperCase()}</strong><small>{job.params.final ? 'Edición aprobada' : 'Borrador'} · {jobNames[job.state]} {job.error}</small></span>{job.state === 'completed' && <a className="push" href={url(path + '/' + job.id + '/download')}>Descargar</a>}</div>)}{items.isSuccess && !items.data.length && <Empty title="No hay exportaciones"/>}</section></>;
}
