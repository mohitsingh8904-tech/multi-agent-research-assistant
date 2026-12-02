'use client';

import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { apiClient, ResearchDetail, ResearchProject } from '@/lib/api';
import './dashboard.css';

const agentMeta: Record<string, { label: string; icon: string; detail: string }> = {
  orchestrator: { label: 'Orchestrator Agent', icon: '◇', detail: 'Plans the research and selects specialist agents.' },
  web_research: { label: 'Web Research Agent', icon: '◎', detail: 'Searches the configured live web provider.' },
  academic_research: { label: 'Academic Research Agent', icon: '⌂', detail: 'Queries scholarly indexes and paper APIs.' },
  news_research: { label: 'News Research Agent', icon: '▤', detail: 'Searches current news coverage.' },
  rag_retrieval: { label: 'RAG Retrieval Agent', icon: '⌕', detail: 'Indexes and retrieves relevant source passages.' },
  fact_checker: { label: 'Fact-Checking Agent', icon: '⬡', detail: 'Checks claims against collected sources.' },
  synthesizer: { label: 'Synthesizer Agent', icon: '↗', detail: 'Combines findings and flags disagreements.' },
  report_writer: { label: 'Report Writer Agent', icon: '▧', detail: 'Builds a cited report from the run evidence.' },
};

export default function DashboardPage() {
  const router = useRouter();
  const [projects, setProjects] = useState<ResearchProject[]>([]);
  const [detail, setDetail] = useState<ResearchDetail | null>(null);
  const [selectedId, setSelectedId] = useState('');
  const [query, setQuery] = useState('');
  const [depth, setDepth] = useState('STANDARD');
  const [sources, setSources] = useState(['WEB', 'ACADEMIC', 'NEWS']);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState('');
  const [health, setHealth] = useState<any>(null);
  const [dark, setDark] = useState(false);
  const [deletingId, setDeletingId] = useState('');

  const refreshProjects = useCallback(async () => {
    const items = await apiClient.listResearch();
    setProjects(items);
    setSelectedId(current => current && items.some(p => p.id === current) ? current : items[0]?.id || '');
  }, []);

  useEffect(() => {
    if (!apiClient.getToken()) { router.push('/login'); return; }
    Promise.all([refreshProjects(), apiClient.health().then(setHealth).catch(() => setHealth(null))])
      .catch((err: any) => setError(err.message))
      .finally(() => setLoading(false));
  }, [refreshProjects, router]);

  const activeProject = useMemo(() => projects.find(p => p.id === selectedId) || null, [projects, selectedId]);
  const isRunning = activeProject?.status === 'RUNNING' || activeProject?.status === 'PENDING';

  const refreshDetail = useCallback(async (id: string) => {
    try { setDetail(await apiClient.getResearch(id)); }
    catch (err: any) { setError(err.message); }
  }, []);

  useEffect(() => {
    if (!selectedId) { setDetail(null); return; }
    let disposed = false;
    const load = async () => {
      try { const d = await apiClient.getResearch(selectedId); if (!disposed) { setDetail(d); setProjects(items => items.map(p => p.id === selectedId ? { ...p, status: d.status, total_sources: d.total_sources, verified_claims: d.verified_claims, duration_seconds: d.duration_seconds, is_demo: d.is_demo } : p)); } }
      catch (err: any) { if (!disposed) setError(err.message); }
    };
    void load();
    const timer = window.setInterval(() => { if (!disposed) void load(); }, isRunning ? 2500 : 12000);
    return () => { disposed = true; window.clearInterval(timer); };
  }, [selectedId, isRunning]);

  async function startResearch(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (query.trim().length < 5) return;
    setStarting(true); setError('');
    try {
      const project = await apiClient.createResearch(query.trim(), depth, sources.length ? sources : ['ALL']);
      setQuery(''); setProjects(items => [project, ...items]); setSelectedId(project.id);
      router.push('/research/' + project.id);
    } catch (err: any) { setError(err.message); setStarting(false); }
  }

  const agentRuns = (detail?.agent_statuses || []).filter(a => a.name !== 'data_analysis');
  const terminal = agentRuns.filter(a => ['COMPLETED', 'FAILED', 'SKIPPED'].includes(a.status)).length;
  const agentProgress = agentRuns.length ? Math.round(terminal / agentRuns.length * 100) : 0;
  const sourcesFound = detail?.sources?.length || 0;
  const claims = (detail?.claims || []).filter(c => {
    const normalized = c.text.toLowerCase().replace(/[^a-z0-9 ]/g, '').trim();
    return !['the specific claim', 'specific claim', 'the claim', 'claim text', 'insert claim', 'the actual claim', 'a factual claim'].includes(normalized);
  });
  const verified = claims.filter(c => c.verification_status === 'SUPPORTED' || c.verification_status === 'PARTIALLY_SUPPORTED').length;
  const conflicts = claims.filter(c => c.is_conflicting).length + (detail?.conflicts?.length || 0);

  async function deleteProject(project: ResearchProject) {
    if (project.status === 'RUNNING' || project.status === 'PENDING') return;
    if (!window.confirm(`Delete “${project.title || project.query}” and its saved research data?`)) return;
    setDeletingId(project.id); setError('');
    try {
      await apiClient.deleteResearch(project.id);
      if (selectedId === project.id) setDetail(null);
      await refreshProjects();
    } catch (err: unknown) { setError(err instanceof Error ? err.message : 'Could not delete this research.'); }
    finally { setDeletingId(''); }
  }

  return <div className={'research-app ' + (dark ? 'dark-mode' : '')}>
    <aside className="sidebar">
      <a href="/dashboard" className="brand"><span className="brand-mark">◇</span><b>Multi-Agent<br/>Research Assistant</b></a>
      <nav className="side-nav">
        <a className="selected" href="/dashboard"><i>⌂</i>Dashboard</a>
        <a href="#research-question" onClick={e => { e.preventDefault(); document.getElementById('research-question')?.focus(); }}><i>⊞</i>New Research</a>
        <a href="#history"><i>◷</i>Research History</a>
        <a href="#history"><i>▤</i>Reports</a>
        <a href="#evidence"><i>↗</i>Evidence Sources</a>
        <a href="#settings"><i>⚙</i>Settings</a>
      </nav>
      <div className="sidebar-bottom">
        <div className="demo-box live-box"><span>⌁</span><div><b>{health?.demo_mode ? 'Demo mode enabled' : health ? 'Live research mode' : 'Research API unavailable'}</b><small>{health?.demo_mode ? 'Runs use simulated data.' : health ? 'Live provider mode. Sources link to publishers and paper indexes.' : 'Cannot verify provider configuration.'}</small></div></div>
        <div className="profile"><span className="avatar">S</span><div><b>Research Workspace</b><small>{health?.llm_provider ? health.llm_provider + ' · ' + health.search_provider : 'Authenticated session'}</small></div><button aria-label="Log out" onClick={() => { apiClient.setToken(null); router.push('/login'); }}>⇥</button></div>
      </div>
    </aside>

    <main className="dashboard-main">
      <header className="topbar"><div><h1>Multi-Agent Research Assistant</h1><p>Live research runs, verifiable evidence and agent-by-agent progress</p></div><div className="top-actions"><button onClick={() => setDark(!dark)} aria-label="Toggle theme">☼　☾</button><button className="avatar small" aria-label="Sign out" title="Sign out" onClick={() => { apiClient.setToken(null); router.push('/login'); }}>S</button></div></header>
      <div className="dashboard-content">
        <div className="top-grid">
          <form className="research-card" onSubmit={startResearch}>
            <div className="card-heading"><span className="spark">✦</span><div><h2>Start a New Research</h2><p>Search configured web and scholarly providers, inspect evidence and follow every agent stage.</p></div></div>
            <label className="question-input"><span>▤</span><input id="research-question" minLength={5} maxLength={2000} required value={query} onChange={e => setQuery(e.target.value)} placeholder="Ask a focused research question…"/></label>
            <div className="form-controls">
              <label className="depth-control"><b>Research Depth　ⓘ</b><select value={depth} onChange={e => setDepth(e.target.value)}><option value="QUICK">Quick · 5–10 results</option><option value="STANDARD">Standard · balanced</option><option value="DEEP">Deep · expanded</option></select></label>
              <div className="sources-control"><b>Source Types</b><div>{['WEB', 'ACADEMIC', 'NEWS'].map(type => <label key={type}><input type="checkbox" checked={sources.includes(type)} onChange={() => setSources(prev => prev.includes(type) ? prev.filter(x => x !== type) : [...prev, type])}/>{type[0] + type.slice(1).toLowerCase()}</label>)}</div></div>
              <button className="primary-button" disabled={starting || query.trim().length < 5}>{starting ? 'Starting…' : '▷　Start Research'}</button>
            </div>
            {error && <p className="error-message" role="alert">{error}</p>}
          </form>
          <section className="why-card" id="settings"><h2><span>⌁</span>Provider Status</h2>
            <div className="provider-line"><i className={health ? 'online-dot' : 'offline-dot'}/><div><b>Research API</b><small>{health ? 'Responding' : 'Status unavailable'}</small></div></div>
            <div className="provider-line"><i className={health?.llm_provider ? 'online-dot' : 'offline-dot'}/><div><b>Language model</b><small>{health?.llm_provider ? (health.llm_configured ? 'Configured · ' : 'Missing credentials · ') + health.llm_provider : 'Not reported'}</small></div></div>
            <div className="provider-line"><i className={health?.search_provider ? 'online-dot' : 'offline-dot'}/><div><b>Web search</b><small>{health?.search_provider ? (health.search_configured ? 'Configured · ' : 'Missing credentials · ') + health.search_provider : 'Not reported'}</small></div></div>
            <p className="provider-note">Provider configuration is reported by the backend. Individual runs show errors when a configured service is unavailable.</p>
          </section>
        </div>

        <div className="lower-grid">
          <section className="panel workflow">
            <div className="panel-title"><span className="title-icon">♧</span><div><h2>Research Workflow</h2><p>{activeProject ? activeProject.query : 'Choose a project to inspect its agent run.'}</p></div><span className={'running-pill ' + (isRunning ? 'is-running' : '')}>{isRunning ? '● Running' : activeProject?.status || 'No run'}</span></div>
            {agentRuns.length ? <div className="agent-list">{agentRuns.map(run => {const meta = agentMeta[run.name] || {label: run.name, icon: '◇', detail: 'Research stage'};const klass = run.status === 'COMPLETED' ? 'done' : run.status === 'RUNNING' ? 'active' : run.status === 'FAILED' ? 'failed' : 'waiting';return <div className={'agent-row ' + klass} key={run.name}><span className="timeline">{run.status === 'COMPLETED' ? '✓' : run.status === 'RUNNING' ? '•' : run.status === 'FAILED' ? '!' : ''}</span><span className="agent-icon">{meta.icon}</span><div className="agent-copy"><b>{meta.label}</b><small title={run.message || meta.detail}>{run.message || meta.detail}</small></div><span className={'status-pill ' + klass}>{run.status}</span><span className="duration">{run.duration_seconds != null ? run.duration_seconds.toFixed(1) + 's' : ''}</span></div>;})}</div> : <div className="empty-state">{loading ? 'Loading research runs…' : 'Start a research question to see its real agent-by-agent process here.'}</div>}
          </section>

          <div className="right-column">
            <section className="panel progress-panel"><div className="panel-title compact"><span className="title-icon">⌁</span><h2>Run Progress</h2><button className="text-link" onClick={() => activeProject && router.push('/research/' + activeProject.id)} disabled={!activeProject}>Open details ↗</button></div>
              <div className="progress-summary"><div className="progress-ring" style={{background: 'conic-gradient(#6841e8 ' + agentProgress + '%, #dfe2eb ' + agentProgress + '% 100%)'}}><div>{agentRuns.length ? agentProgress + '%' : '—'}</div></div><div className="progress-copy"><b>{activeProject ? activeProject.status : 'No research selected'}</b><span>{agentRuns.length ? terminal + ' of ' + agentRuns.length + ' stages settled' : 'Status appears when a run starts.'}</span><div className="progress-track"><i style={{width: agentRuns.length ? Math.max(agentProgress, 2) + '%' : '0%'}}/></div></div></div>
              <div className="metric-grid">{[['▤', sourcesFound, 'Sources', 'violet'], ['⬡', claims.length, 'Claims', 'green'], ['✓', verified, 'Supported', 'green'], ['△', conflicts, 'Conflicts', 'amber']].map(([icon, value, label, color]) => <div key={label as string}><span className={'metric-icon ' + color}>{icon}</span><b>{value}</b><small>{label}</small></div>)}</div>
            </section>
            <section className="panel activity-panel"><div className="panel-title compact"><span className="title-icon">▣</span><h2>Agent Activity</h2><button className="text-link" onClick={() => activeProject && router.push('/research/' + activeProject.id)} disabled={!activeProject}>View run log ↗</button></div>
              {agentRuns.length ? agentRuns.filter(a => a.status !== 'WAITING').slice().reverse().slice(0, 5).map(run => <div className="activity-row" key={run.name}><i className={run.status === 'FAILED' ? 'activity-failed' : run.status === 'RUNNING' ? 'activity-running' : ''}/><span className="activity-tag">{(agentMeta[run.name]?.label || run.name).replace(' Agent','')}</span><b>{run.message || run.status}</b></div>) : <p className="empty-state compact-empty">No agent events yet.</p>}
            </section>
          </div>
        </div>

        <section className="panel history-panel" id="history"><div className="panel-title compact"><span className="title-icon">◷</span><h2>Research History</h2><button className="text-link" onClick={() => refreshProjects().catch((e: any) => setError(e.message))}>Refresh</button></div>
          {loading ? <p className="empty-state">Loading your research…</p> : projects.length === 0 ? <p className="empty-state">No research yet. Start a question above to create the first live research run.</p> : projects.slice(0, 8).map(project => <div className={'history-row ' + (selectedId === project.id ? 'current' : '')} key={project.id}><span className="history-status">{project.status === 'COMPLETED' ? '✓' : project.status === 'FAILED' ? '!' : '◷'}</span><button type="button" className="history-open" onClick={() => setSelectedId(project.id)}><b>{project.title || project.query}</b><small>{project.status}{project.is_demo ? ' · Historical demo' : ''}</small><span aria-hidden="true">→</span></button><button type="button" className="history-delete" aria-label={'Delete ' + (project.title || project.query)} title={project.status === 'RUNNING' || project.status === 'PENDING' ? 'Cannot delete a running project' : 'Delete research'} disabled={deletingId === project.id || project.status === 'RUNNING' || project.status === 'PENDING'} onClick={() => void deleteProject(project)}>{deletingId === project.id ? '…' : '⌫'}</button></div>)}
        </section>
        <section className="panel evidence-panel" id="evidence"><div className="panel-title compact"><span className="title-icon">↗</span><h2>Latest Evidence</h2><button className="text-link" onClick={() => activeProject && router.push('/research/' + activeProject.id)} disabled={!activeProject}>All evidence ↗</button></div>{detail?.sources?.length ? detail.sources.slice(0, 5).map(source => <a className="evidence-row" key={source.id || source.url || source.title} href={source.url || (source.doi ? "https://doi.org/" + source.doi : undefined)} target="_blank" rel="noopener noreferrer"><span>{source.source_type}</span><b>{source.title}</b><small>{source.domain || source.url || 'Source URL unavailable'}</small><i>↗</i></a>) : <p className="empty-state">Evidence links appear after the research agents collect sources.</p>}</section>
        <section className="evidence-note"><b>Evidence quality</b><span>Each claim’s evidence panel links back to the source excerpt used for its assessment. Verification confidence is an automated estimate; review primary sources before relying on a conclusion.</span></section>
      </div>
    </main>
  </div>;
}
