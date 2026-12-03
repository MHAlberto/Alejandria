import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Archive, BookOpen, BookOpenText, Bot, Boxes, ClipboardCheck, FileOutput, LayoutDashboard, ListTodo, Moon, PanelLeft, ScanText, Settings, Sun, Upload, Wallpaper } from 'lucide-react';
import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Link, NavLink, Route, Routes } from 'react-router-dom';
import { Heading } from './common';
import { EditorRoute } from './editor';
import { Exports, Home, ImportBook, Jobs, Library, Models, Reviews, Templates } from './pages';
import './style.css';

const sections = [
  { title: 'Biblioteca', items: [
    { path: '/', text: 'Inicio', Icon: LayoutDashboard },
    { path: '/biblioteca', text: 'Biblioteca', Icon: BookOpen },
    { path: '/digitalizar', text: 'Digitalizar libro', Icon: Upload },
  ] },
  { title: 'Edición', items: [
    { path: '/editor', text: 'Editor documental', Icon: BookOpenText },
    { path: '/ocr', text: 'Herramientas OCR', Icon: ScanText },
    { path: '/revisiones', text: 'Revisiones', Icon: ClipboardCheck },
    { path: '/plantillas', text: 'Plantillas', Icon: Wallpaper },
    { path: '/exportaciones', text: 'Exportaciones', Icon: FileOutput },
  ] },
  { title: 'Sistema', items: [
    { path: '/modelos', text: 'Modelos', Icon: Boxes },
    { path: '/trabajos', text: 'Trabajos', Icon: ListTodo },
    { path: '/agentes', text: 'Agentes y skills', Icon: Bot },
    { path: '/configuracion', text: 'Configuración', Icon: Settings },
  ] },
];
const client = new QueryClient({ defaultOptions: { queries: { staleTime: 1000, retry: 1 } } });

function Studio() {
  const [theme, setTheme] = useState(() => localStorage.getItem('studio-theme') || 'light');
  const [sidebar, setSidebar] = useState(true);
  const dark = theme === 'dark';
  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem('studio-theme',theme); }, [theme]);
  const swapTheme = () => setTheme(dark ? 'light' : 'dark');
  return <div className={'studio ' + (sidebar ? '' : 'collapsed')}>
    <a className="skip" href="#contenido">Saltar al contenido</a>
    <aside className="sidebar" aria-label="Barra lateral">
      <Link className="brand" to="/" aria-label="Inicio de Alejandría Studio">
        <div className="brand-mark"><Archive size={20} strokeWidth={1.65}/></div>
        <span>Alejandría <small>Studio</small></span>
      </Link>
      <nav aria-label="Navegación principal">{sections.map(section => <div className="nav-group" key={section.title}>
        <p>{section.title}</p>{section.items.map(({path,text,Icon}) => <NavLink end={path === '/'} key={path} to={path} title={text}><Icon size={17} strokeWidth={1.7}/><span>{text}</span></NavLink>)}
      </div>)}</nav>
    </aside>
    <div className="main"><header className="top"><button className="icon" onClick={() => setSidebar(!sidebar)} aria-label={sidebar ? 'Contraer menú' : 'Expandir menú'}><PanelLeft size={18}/></button><span>Biblioteca local</span><button className="icon theme" onClick={swapTheme} aria-label={dark ? 'Activar modo claro' : 'Activar modo oscuro'}>{dark ? <Sun size={18}/> : <Moon size={18}/>}</button></header>
    <main id="contenido"><Routes>
      <Route path="/" element={<Home/>}/><Route path="/biblioteca" element={<Library/>}/><Route path="/digitalizar" element={<ImportBook/>}/>
      <Route path="/editor/:id?" element={<EditorRoute dark={dark}/>}/><Route path="/ocr" element={<EditorRoute dark={dark} lab/>}/>
      <Route path="/revisiones" element={<Reviews/>}/><Route path="/plantillas" element={<Templates/>}/><Route path="/exportaciones" element={<Exports/>}/>
      <Route path="/modelos" element={<Models/>}/><Route path="/trabajos" element={<Jobs/>}/>
      <Route path="/agentes" element={<><Heading title="Agentes y skills"/><section className="section inset"><h2>Servidor MCP local</h2><p>Conecta un agente mediante transporte stdio con Docker Compose.</p><pre>docker compose exec -T api python -m alejandria.mcp</pre><p>La skill <code>digitize-book</code> usa la cola real de OCR y deja las decisiones editoriales para revisión.</p></section></>}/>
      <Route path="/configuracion" element={<><Heading title="Configuración"/><section className="section inset"><h2>Apariencia</h2><label className="field">Tema<select value={theme} onChange={event => setTheme(event.target.value)}><option value="light">Claro</option><option value="dark">Oscuro</option></select></label></section></>}/>
      <Route path="*" element={<><Heading title="Página no encontrada"/><Link to="/">Volver al inicio</Link></>}/>
    </Routes></main></div>
  </div>;
}

createRoot(document.getElementById('root')!).render(<QueryClientProvider client={client}><BrowserRouter><Studio/></BrowserRouter></QueryClientProvider>);
