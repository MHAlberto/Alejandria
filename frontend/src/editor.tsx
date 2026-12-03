import { markdown } from '@codemirror/lang-markdown';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import CodeMirror from '@uiw/react-codemirror';
import { BookOpen, ChevronLeft, ChevronRight, Crosshair, Eye, ScanText } from 'lucide-react';
import { useRef, useState, type PointerEvent } from 'react';
import ReactMarkdown from 'react-markdown';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { api, bookPath, date, jobNames, url, type Book, type Chapter, type Engine, type Job, type Manuscript, type OCR, type Revision } from './api';
import { BookSelect, Empty, ErrorNote, Heading, useBookChoice } from './common';

type Region = [number, number, number, number];
const extensions = [markdown()];
type Props = { book: Book; lab: boolean };

export function EditorRoute({ dark, lab = false }: { dark: boolean; lab?: boolean }) {
  const route = useParams();
  const choice = useBookChoice();
  const id = route.id || choice.id;
  const book = useQuery({ queryKey: ['book',id], queryFn: () => api<Book>(bookPath(id)), enabled: !!id });
  return <>{lab && <><Heading title="Herramientas OCR" subtitle="Prueba motores y compara resultados para una misma página"/><BookSelect {...choice}/></>}
    <ErrorNote error={book.error}/>{id && book.isLoading && <p role="status">Cargando documento…</p>}{book.data
    ? <Workspace key={id + String(lab)} book={book.data} lab={lab} dark={dark}/>
    : !id && !choice.books.isLoading && <Empty title="Selecciona un libro de la biblioteca"><Link to="/biblioteca">Abrir biblioteca</Link></Empty>}</>;
}

function Workspace({ book, lab, dark }: Props & { dark: boolean }) {
  const path = bookPath(book.id);
  const cache = useQueryClient();
  const [search, setSearch] = useSearchParams();
  const number = Number(search.get('page') || 1);
  const page = Number.isInteger(number) ? Math.min(book.pages, Math.max(1, number)) : 1;
  const [run, setRun] = useState('');
  const [other, setOther] = useState('');
  const [region, setRegion] = useState<Region>();
  const [selecting, setSelecting] = useState(false);
  const [processed, setProcessed] = useState(false);
  const [boxes, setBoxes] = useState(false);
  const [zoom, setZoom] = useState(100);
  const [split, setSplit] = useState(50);
  const [selection, setSelection] = useState<Chapter>();
  const [last, setLast] = useState<number>();
  const [first, setFirst] = useState<number>();
  const [tab, setTab] = useState<'markdown' | 'preview' | 'previous'>('markdown');
  const [previous, setPrevious] = useState('');
  const [draft, setDraft] = useState<{ text: string; base: string | null }>();
  const chapters = useQuery({ queryKey: ['chapters',book.id], queryFn: () => api<Chapter[]>(path + '/chapters') });
  const jobs = useQuery({ queryKey: ['jobs',book.id], queryFn: () => api<Job[]>('/jobs?book_id=' + book.id), refetchInterval: 1300 });
  const engines = useQuery({ queryKey: ['engines'], queryFn: () => api<Engine[]>('/engines') });
  const manuscript = useQuery({ queryKey: ['manuscript',book.id], queryFn: () => api<Manuscript>(path + '/manuscript') });
  const versions = useQuery({ queryKey: ['revisions',book.id], queryFn: () => api<Revision[]>(path + '/revisions'), enabled: !lab });
  const historical = useQuery({ queryKey: ['historical',book.id,previous], queryFn: () => api<Manuscript>(path + '/manuscript?revision=' + previous), enabled: !!previous && tab === 'previous' });
  const current = jobs.data?.find(item => item.id === run);
  const evidence = jobs.data?.filter(item => ['ocr','preprocess'].includes(item.kind) && item.state === 'completed'
    && page >= (item.params.first || 1) && page <= (item.params.last || 1)) || [];
  const selected = current?.state === 'completed' && evidence.some(item => item.id === current.id) ? current : (run ? undefined : evidence[0]);
  const result = useQuery({ queryKey: ['ocr',book.id,selected?.id,page], queryFn: () => api<OCR>(path + '/ocr/' + selected?.id + '/' + page), enabled: !!selected });
  const comparison = useQuery({ queryKey: ['compare',book.id,selected?.id,other,page], queryFn: () => api<{ similarity: number; disagreements: { operation: string; left: string; right: string }[] }>(path + '/compare?first=' + selected?.id + '&second=' + other + '&page=' + page), enabled: !!selected && selected.kind === 'ocr' && !!other && other !== selected.id });
  const refresh = () => {
    cache.invalidateQueries({ queryKey: ['manuscript',book.id] });
    cache.invalidateQueries({ queryKey: ['revisions',book.id] });
  };
  const submission = useMutation({ mutationFn: ({ endpoint, form }: { endpoint: string; form: FormData }) => api<Job>(path + '/' + endpoint, {
    first: region ? page : first || page, last: region ? page : last || page,
    chapter: region ? null : selection?.id, engine: form.get('engine'), lang: form.get('lang'),
    dpi: Number(form.get('dpi')), psm: Number(form.get('psm')), rotation: Number(form.get('rotation')),
    contrast: form.has('contrast'), denoise: form.has('denoise'), region: region || null,
  }), onSuccess: job => { setRun(job.id); cache.invalidateQueries({ queryKey: ['jobs',book.id] }); } });
  const addChapter = useMutation({ mutationFn: (body: object) => api<Chapter>(path + '/chapters', body),
    onSuccess: () => cache.invalidateQueries({ queryKey: ['chapters',book.id] }) });
  const approveChapter = useMutation({ mutationFn: (id: string) => api(path + '/chapters/' + id + '/approve', {}),
    onSuccess: () => cache.invalidateQueries({ queryKey: ['chapters',book.id] }) });
  const save = useMutation({ mutationFn: () => api<Manuscript>(path + '/manuscript',
    { markdown: draft?.text, expected: draft?.base }, 'PUT'), onSuccess: data => { cache.setQueryData(['manuscript',book.id], data); setDraft(undefined); refresh(); } });
  const reconstruct = useMutation({ mutationFn: (id: string) => api<Manuscript>(path + '/manuscript/reconstruct',
    { expected: manuscript.data?.id ?? null, run: id, chapter: selection?.id }), onSuccess: data => { cache.setQueryData(['manuscript',book.id], data); refresh(); } });
  const approve = useMutation({ mutationFn: (reviewer: string) => api(path + '/approvals', { revision: manuscript.data?.id, reviewer }) });
  const figure = useMutation({ mutationFn: (area: Region) => api<{ path: string }>(path + '/figures', { page, region: area }),
    onSuccess: data => setDraft(prior => ({ text: (prior?.text ?? manuscript.data?.markdown ?? '').trimEnd() +
      '\n\n![](' + data.path + ')\n', base: prior ? prior.base : manuscript.data?.id ?? null })) });
  function navigatePage(next: number) {
    setRun(''); setOther(''); setRegion(undefined); setFirst(undefined); setLast(undefined);
    setSearch(prior => { prior.set('page', String(next)); return prior; });
  }
  const originalImage = url(path + '/pages/' + page + '/image');
  const image = (processed || boxes) && selected ? url(path + '/ocr/' + selected.id + '/' + page + '/image') : originalImage;
  const text = draft?.text ?? manuscript.data?.markdown ?? '';
  return <>{!lab && <Heading title={book.title} subtitle={book.author || 'Editor documental'}>
      <div className="toolbar"><Link className="button" to={'/revisiones?book=' + book.id}>Revisiones</Link><a className="button" href={url(path + '/source')} target="_blank" rel="noreferrer"><BookOpen size={16}/> PDF original</a></div>
    </Heading>}
    <ErrorNote error={chapters.error || jobs.error || engines.error || manuscript.error || versions.error || submission.error || addChapter.error || approveChapter.error || save.error || reconstruct.error || approve.error || figure.error}/>
    <div className="document-workspace">
      {!lab && <aside className="chapter-panel section"><h2>Capítulos</h2>
        <button className={'chapter ' + (!selection ? 'active' : '')} onClick={() => setSelection(undefined)}>Todo el libro</button>
        {chapters.data?.map(chapter => <div className="chapter-item" key={chapter.id}><button className={'chapter ' + (selection?.id === chapter.id ? 'active' : '')} onClick={() => { setSelection(chapter); navigatePage(chapter.first); }}>{chapter.title}<small>{chapter.first}–{chapter.last}</small></button>{!chapter.approved && <button className="quiet" disabled={approveChapter.isPending} onClick={() => approveChapter.mutate(chapter.id)}>Aprobar estructura</button>}</div>)}
        <details className="chapter-add"><summary>Agregar capítulo</summary><form className="fields" onSubmit={event => {
          event.preventDefault(); const data = new FormData(event.currentTarget);
          addChapter.mutate({ title: data.get('title'), first: Number(data.get('first')), last: Number(data.get('last')) });
        }}><label className="field">Título<input name="title" required maxLength={200}/></label><label className="field">Primera página<input name="first" type="number" min={1} max={book.pages} defaultValue={1} required/></label><label className="field">Última página<input name="last" type="number" min={1} max={book.pages} defaultValue={book.pages} required/></label><button disabled={addChapter.isPending}>Guardar capítulo</button></form></details>
        <h2>Procedencia</h2>{manuscript.data?.origin.length ? manuscript.data.origin.map(item => <button className="chapter" key={item.anchor} onClick={() => { navigatePage(item.page); setRun(item.run); setBoxes(true); }}>Página {item.page}<small>{item.run.slice(0,8)}</small></button>) : <p className="small">La procedencia se agrega al generar Markdown.</p>}
      </aside>}
      <div className="editor-split" style={{gridTemplateColumns: lab ? undefined : 'minmax(0,' + split + 'fr) minmax(0,' + (100 - split) + 'fr)'}}>
        <section className="section scan-panel"><div className="panel-head"><h2>Escaneo</h2><div className="toolbar"><button aria-label="Página anterior" disabled={page <= 1} onClick={() => navigatePage(page - 1)}><ChevronLeft size={16}/></button><label className="pagination">Página <input type="number" min="1" max={book.pages} value={page} onChange={event => { if (event.target.value) navigatePage(Number(event.target.value)); }}/><span> / {book.pages}</span></label><button aria-label="Página siguiente" disabled={page >= book.pages} onClick={() => navigatePage(page + 1)}><ChevronRight size={16}/></button></div></div>
          <div className="toolbar scan-tools"><label>Zoom <select value={zoom} onChange={event => setZoom(Number(event.target.value))}><option value={75}>75%</option><option value={100}>100%</option><option value={125}>125%</option><option value={150}>150%</option></select></label><button type="button" aria-pressed={selecting} onClick={() => { setSelecting(!selecting); setProcessed(false); setBoxes(false); }}><Crosshair size={15}/> Región</button>{region && <button onClick={() => setRegion(undefined)}>Quitar región</button>}{selected && <><label><input type="checkbox" checked={processed} onChange={event => setProcessed(event.target.checked)}/> Procesada</label>{selected.kind === 'ocr' && <label><input type="checkbox" checked={boxes} onChange={event => setBoxes(event.target.checked)}/> Coordenadas</label>}</>}</div>
          <Scan image={image} page={page} zoom={zoom} selecting={selecting && image === originalImage} region={image === originalImage ? region : undefined} onRegion={setRegion} record={boxes ? result.data : undefined}/>
          {!lab && region && <div className="inset"><button disabled={!manuscript.isSuccess || figure.isPending} onClick={() => figure.mutate(region)}>Insertar figura en Markdown</button></div>}
        </section>
        <section className="section text-panel"><div className="panel-head"><h2>{lab ? 'Resultados OCR' : 'Manuscrito'}</h2>{!lab && <button className="primary" disabled={!draft || save.isPending} onClick={() => save.mutate()}>Guardar revisión</button>}</div>
          {!lab && <><div className="toolbar editor-tabs"><button aria-pressed={tab === 'markdown'} onClick={() => setTab('markdown')}>Markdown</button><button aria-pressed={tab === 'preview'} onClick={() => setTab('preview')}><Eye size={15}/> Vista previa</button><button aria-pressed={tab === 'previous'} onClick={() => setTab('previous')}>Historial</button><label className="split-size">Paneles <input aria-label="Ancho del escaneo" type="range" min={30} max={70} value={split} onChange={event => setSplit(Number(event.target.value))}/></label></div>
          {tab === 'markdown' && <CodeMirror aria-label="Editar Markdown" value={text} height="24rem" theme={dark ? 'dark' : 'light'} extensions={extensions} editable={manuscript.isSuccess && !save.isPending && !reconstruct.isPending} onChange={value => setDraft(prior => ({ text: value, base: prior ? prior.base : manuscript.data?.id ?? null }))}/>}
          {tab === 'preview' && <div className="markdown-view"><ReactMarkdown skipHtml components={{ img: ({ src, alt }) => {
            const imageId = /^assets\/figures\/([a-f0-9]{32})\.png$/.exec(src || '')?.[1];
            return imageId ? <img src={url(path + '/figures/' + imageId)} alt={alt || 'Figura del escaneo'}/> : <span>{alt}</span>;
          } }}>{text}</ReactMarkdown></div>}
          {tab === 'previous' && <div className="inset"><label className="field">Revisión<select value={previous} onChange={event => setPrevious(event.target.value)}><option value="">Elige una revisión</option>{versions.data?.map(version => <option value={version.id} key={version.id}>{date(version.created)} · {version.id.slice(0,8)}</option>)}</select></label><ErrorNote error={historical.error}/>{historical.data && <div className="compare-text"><pre>{historical.data.markdown}</pre><pre>{text}</pre></div>}</div>}
          <form className="toolbar inset" onSubmit={event => { event.preventDefault(); approve.mutate(String(new FormData(event.currentTarget).get('reviewer'))); }}><label className="field">Revisor<input name="reviewer" required maxLength={100}/></label><button disabled={!manuscript.data?.id || !!draft || approve.isPending}>Aprobar revisión</button>{approve.isSuccess && <small>Revisión aprobada</small>}</form></>}
          <form className="ocr-controls inset" onSubmit={event => { event.preventDefault(); const form = new FormData(event.currentTarget); const button = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement; submission.mutate({ endpoint: button?.value || 'ocr', form }); }}>
            {!lab && <h3>Reconocimiento de texto</h3>}
            <div className="ocr-fields"><label className="field">Motor<select name="engine"><option value="tesseract">Tesseract</option>{engines.data?.filter(engine => engine.engine !== 'tesseract' && engine.state === 'ready').map(engine => <option key={engine.engine}>{engine.engine}</option>)}</select></label>
            <label className="field">Idioma<select name="lang"><option value="spa">Español</option><option value="eng">Inglés</option><option value="fra">Francés</option><option value="deu">Alemán</option><option value="ita">Italiano</option><option value="por">Portugués</option></select></label>
            <label className="field">Desde<input type="number" min={1} max={book.pages} value={selection?.first ?? first ?? page} disabled={!!selection || !!region} onChange={event => setFirst(event.target.valueAsNumber || undefined)}/></label>
            <label className="field">Hasta<input type="number" min={1} max={book.pages} value={selection?.last ?? last ?? page} disabled={!!selection || !!region} onChange={event => setLast(event.target.valueAsNumber || undefined)}/></label>
            <label className="field">Resolución (ppp)<input name="dpi" type="number" min="72" max="400" defaultValue="250" required/></label>
            <label className="field">Segmentación<select name="psm"><option value="3">Automática</option><option value="6">Bloque uniforme</option><option value="7">Una línea</option><option value="11">Texto disperso</option></select></label>
            <label className="field">Giro<select name="rotation"><option value="0">0°</option><option value="90">90°</option><option value="180">180°</option><option value="270">270°</option></select></label></div>
            <div className="toolbar"><label><input type="checkbox" name="contrast" defaultChecked/> Contraste</label><label><input type="checkbox" name="denoise"/> Reducir ruido</label></div>
            <div className="toolbar"><button className="primary" type="submit" value="ocr" disabled={submission.isPending}><ScanText size={16}/> Ejecutar OCR</button><button type="submit" value="preprocess" disabled={submission.isPending}>Preprocesar</button></div>
          </form>
          {current && <div className="notice" role="status">{jobNames[current.state]} · {current.progress}/{current.total}{current.error && ' · ' + current.error}</div>}
          {evidence.length > 0 && <div className="inset result"><label className="field">Resultado disponible<select value={selected?.id || ''} onChange={event => { setRun(event.target.value); setOther(''); }}><option value="">Seleccionar</option>{evidence.map(item => <option key={item.id} value={item.id}>{item.params.engine} · {item.kind} · {item.id.slice(0,8)}</option>)}</select></label>
          <ErrorNote error={result.error || comparison.error}/>
          {result.data?.text !== undefined && <><div className="section-head"><h3>Texto reconocido</h3><small>{result.data.duration?.toFixed(2)} s</small></div><pre>{result.data.text || 'Página sin texto reconocido'}</pre>
            {!lab && <button className="primary" disabled={!!draft || reconstruct.isPending || !manuscript.isSuccess} onClick={() => selected && reconstruct.mutate(selected.id)}>Generar Markdown</button>}
            <details><summary>Resultado crudo ({result.data.raw_format})</summary><pre>{result.data.raw}</pre></details>
            {evidence.filter(item => item.kind === 'ocr' && item.id !== selected?.id).length > 0 && <label className="field">Comparar con<select value={other} onChange={event => setOther(event.target.value)}><option value="">Seleccionar ejecución</option>{evidence.filter(item => item.kind === 'ocr' && item.id !== selected?.id).map(item => <option key={item.id} value={item.id}>{item.params.engine} · {item.id.slice(0,8)}</option>)}</select></label>}
            {comparison.data && <><p>Similitud: {(comparison.data.similarity * 100).toFixed(1)}%</p><ul>{comparison.data.disagreements.slice(0,100).map((item,index) => <li key={index}><del>{item.left}</del> → <ins>{item.right}</ins></li>)}</ul></>}
          </>}</div>}
        </section>
      </div>
    </div></>;
}

function Scan({ image, page, zoom, selecting, region, onRegion, record }: {
  image: string; page: number; zoom: number; selecting: boolean; region?: Region;
  onRegion: (region: Region | undefined) => void; record?: OCR;
}) {
  const start = useRef<[number, number] | null>(null);
  const [failed, setFailed] = useState('');
  function position(event: PointerEvent<HTMLDivElement>): [number, number] {
    const bounds = event.currentTarget.getBoundingClientRect();
    return [Math.max(0, Math.min(1, (event.clientX - bounds.left) / bounds.width)),
      Math.max(0, Math.min(1, (event.clientY - bounds.top) / bounds.height))];
  }
  function move(event: PointerEvent<HTMLDivElement>) {
    if (!start.current) return;
    const [x, y] = position(event);
    const [a, b] = start.current;
    const width = Math.abs(a - x), height = Math.abs(b - y);
    if (width > 0.003 && height > 0.003) onRegion([Math.min(x,a), Math.min(y,b), width, height]);
  }
  return <div className="scan-stage">{failed === image && <ErrorNote error="No se pudo cargar la imagen de la página."/>}
    <div className={'scan-sheet ' + (selecting ? 'selecting' : '')} style={{width: zoom + '%'}}
      onPointerDown={event => { if (selecting) { start.current = position(event); event.currentTarget.setPointerCapture(event.pointerId); onRegion(undefined); } }}
      onPointerMove={move} onPointerUp={event => { move(event); start.current = null; }} onPointerCancel={() => { start.current = null; }}>
      <img draggable={false} src={image} alt={'Escaneo de la página ' + page} onError={() => setFailed(image)}/>
      {region && <span className="selection" style={{left: region[0]*100+'%', top: region[1]*100+'%', width: region[2]*100+'%', height: region[3]*100+'%'}}/>}
      {record?.words?.map((word,index) => <span className={'word-box ' + (word.confidence < 55 ? 'low' : '')} key={index} title={word.text + ' ' + word.confidence.toFixed(0) + '%'} style={{
        left: word.bbox[0]/record.width*100+'%', top: word.bbox[1]/record.height*100+'%', width: word.bbox[2]/record.width*100+'%', height: word.bbox[3]/record.height*100+'%',
      }}/>)}
    </div></div>;
}
