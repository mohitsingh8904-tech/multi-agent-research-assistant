'use client';

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { apiClient, ResearchDetail, AgentStatus, Source, Claim } from '@/lib/api';
import Link from 'next/link';

/* ── Constants ─────────────────────────────────────────────── */
const AGENT_META: Record<string, { label: string; emoji: string; desc: string }> = {
  orchestrator:      { label: 'Orchestrator',      emoji: '🧠', desc: 'Plans and coordinates all agents' },
  web_research:      { label: 'Web Research',       emoji: '🌐', desc: 'Searches live web sources' },
  academic_research: { label: 'Academic Research',  emoji: '📚', desc: 'Queries scholarly databases' },
  news_research:     { label: 'News Research',      emoji: '📰', desc: 'Retrieves current news' },
  rag_retrieval:     { label: 'RAG Retrieval',      emoji: '🔍', desc: 'Semantic vector search' },
  fact_checker:      { label: 'Fact Checker',       emoji: '✅', desc: 'Evidence-based verification' },
  synthesizer:       { label: 'Synthesizer',        emoji: '⚗️', desc: 'Merges and detects conflicts' },
  report_writer:     { label: 'Report Writer',      emoji: '📝', desc: 'Generates final report' },
};
const AGENT_ORDER = Object.keys(AGENT_META);

type TabType = 'workflow' | 'sources' | 'claims' | 'report';

/* ── Main Component ─────────────────────────────────────────── */
export default function ResearchPage() {
  const params = useParams();
  const router = useRouter();
  const projectId = params.id as string;
  const [research, setResearch] = useState<ResearchDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState<TabType>('workflow');
  const [downloading, setDownloading] = useState<'pdf' | 'docx' | null>(null);
  const [mounted, setMounted] = useState(false);
  const pollingRef = useRef<NodeJS.Timeout | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const elapsedRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => { setMounted(true); }, []);

  const fetchResearch = useCallback(async () => {
    try {
      const data = await apiClient.getResearch(projectId);
      setResearch(data);
      if (data.status === 'RUNNING' || data.status === 'PENDING') {
        pollingRef.current = setTimeout(fetchResearch, 3000);
      } else {
        if (elapsedRef.current) clearInterval(elapsedRef.current);
      }
    } catch (err: any) {
      if (err.message?.includes('Authentication')) { router.push('/login'); return; }
      setError(err.message || 'Failed to load research');
    } finally {
      setLoading(false);
    }
  }, [projectId, router]);

  useEffect(() => {
    const token = apiClient.getToken();
    if (!token) { router.push('/login'); return; }
    fetchResearch();
    return () => {
      if (pollingRef.current) clearTimeout(pollingRef.current);
      if (elapsedRef.current) clearInterval(elapsedRef.current);
    };
  }, [fetchResearch, router]);

  useEffect(() => {
    if (research?.status === 'RUNNING' || research?.status === 'PENDING') {
      elapsedRef.current = setInterval(() => setElapsed(e => e + 1), 1000);
    } else {
      if (elapsedRef.current) clearInterval(elapsedRef.current);
    }
    return () => { if (elapsedRef.current) clearInterval(elapsedRef.current); };
  }, [research?.status]);

  const handleDownload = async (type: 'pdf' | 'docx') => {
    setDownloading(type);
    try {
      if (type === 'pdf') await apiClient.downloadPdf(projectId);
      else await apiClient.downloadDocx(projectId);
    } catch (err: any) {
      alert(`Download failed: ${err.message}`);
    } finally {
      setDownloading(null);
    }
  };

  const getAgentMap = (): Record<string, AgentStatus> => {
    if (!research?.agent_statuses) return {};
    return Object.fromEntries(research.agent_statuses.map(a => [a.name, a]));
  };

  /* ── Loading ── */
  if (loading) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: '#060b18' }}>
      <div className="text-center">
        <div style={{ position: 'relative', width: 56, height: 56, margin: '0 auto 16px' }}>
          <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', border: '2px solid rgba(59,130,246,0.2)' }} />
          <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', border: '2px solid transparent', borderTopColor: '#3b82f6', animation: 'spin 1s linear infinite' }} />
        </div>
        <p style={{ color: '#94a3b8', fontSize: 14 }}>Loading research...</p>
      </div>
    </div>
  );

  if (error) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: '#060b18' }}>
      <div style={{ textAlign: 'center', background: 'rgba(13,21,38,0.72)', border: '1px solid rgba(99,130,190,0.12)', borderRadius: 16, padding: '40px 48px', maxWidth: 400 }}>
        <div style={{ fontSize: 48, marginBottom: 16 }}>⚠️</div>
        <p style={{ color: '#fca5a5', marginBottom: 20, fontSize: 14 }}>{error}</p>
        <Link href="/dashboard" style={{ color: '#60a5fa', fontSize: 14, textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          ← Back to Dashboard
        </Link>
      </div>
    </div>
  );

  if (!research) return null;

  const agents = getAgentMap();
  const isRunning = research.status === 'RUNNING' || research.status === 'PENDING';
  const visibleAgentStatuses = (research.agent_statuses || []).filter(a => a.name !== 'data_analysis');
  const settledCount = visibleAgentStatuses.filter(a => ['COMPLETED','FAILED','SKIPPED'].includes(a.status)).length;
  const totalCount = visibleAgentStatuses.length || 8;
  const progress = Math.round((settledCount / totalCount) * 100);
  const visibleClaims = (research.claims || []).filter(c => !isPlaceholderClaim(c.text));

  const tabs: { key: TabType; label: string; emoji: string; count?: number }[] = [
    { key: 'workflow', label: 'Workflow',  emoji: '🔄' },
    { key: 'sources',  label: 'Sources',   emoji: '📄', count: research.sources?.length },
    { key: 'claims',   label: 'Claims',    emoji: '🔍', count: visibleClaims.length },
    { key: 'report',   label: 'Report',    emoji: '📑' },
  ];

  return (
    <div style={{ minHeight: '100vh', background: '#060b18', color: '#e2e8f0' }}>
      {/* ── Header ── */}
      <header style={{ position: 'sticky', top: 0, zIndex: 50, background: 'rgba(13,21,38,0.85)', backdropFilter: 'blur(20px)', borderBottom: '1px solid rgba(99,130,190,0.12)' }}>
        <div style={{ maxWidth: 1280, margin: '0 auto', padding: '12px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 16 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
            <Link href="/dashboard" style={{ color: '#94a3b8', padding: '6px 8px', borderRadius: 10, display: 'flex', textDecoration: 'none', flexShrink: 0 }}>
              <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" /></svg>
            </Link>
            <div style={{ minWidth: 0 }}>
              <h1 style={{ color: '#f1f5f9', fontWeight: 700, fontSize: 14, margin: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{research.title}</h1>
              <p style={{ color: '#64748b', fontSize: 11, margin: '2px 0 0', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{research.query}</p>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexShrink: 0 }}>
            {isRunning && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <SpinIcon />
                <span style={{ color: '#60a5fa', fontSize: 13, fontWeight: 500 }}>Researching…</span>
                {elapsed > 0 && <span style={{ color: '#64748b', fontSize: 11 }}>{elapsed}s</span>}
              </div>
            )}
            {research.status === 'COMPLETED' && (
              <div style={{ display: 'flex', gap: 8 }}>
                <DownloadBtn label="PDF" icon="📄" onClick={() => handleDownload('pdf')} loading={downloading === 'pdf'} color="red" />
                <DownloadBtn label="DOCX" icon="📝" onClick={() => handleDownload('docx')} loading={downloading === 'docx'} color="blue" />
              </div>
            )}
          </div>
        </div>
        {/* Progress bar */}
        {isRunning && (
          <div style={{ height: 2, background: '#1e293b' }}>
            <div style={{ height: '100%', background: 'linear-gradient(90deg,#2563eb,#7c3aed)', width: `${Math.max(progress, 4)}%`, transition: 'width 0.5s ease' }} />
          </div>
        )}
      </header>

      <div style={{ maxWidth: 1280, margin: '0 auto', padding: '24px 24px 60px' }}>
        {/* Demo banner */}
        {research.is_demo && (
          <div style={{ background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.2)', borderRadius: 12, padding: '12px 16px', marginBottom: 20, display: 'flex', alignItems: 'center', gap: 10 }}>
            <span>⚡</span>
            <p style={{ color: '#fbbf24', fontSize: 13, fontWeight: 500, margin: 0 }}>Demo Mode — Results are simulated for demonstration purposes.</p>
          </div>
        )}

        {/* Stats */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12, marginBottom: 20 }}>
          {[
            { label: 'Status', value: research.status, icon: '📋' },
            { label: 'Sources Found', value: String(research.total_sources), icon: '📄' },
            { label: 'Claims Verified', value: String(research.verified_claims), icon: '🔍' },
            { label: 'Duration', value: research.duration_seconds ? `${research.duration_seconds.toFixed(1)}s` : (isRunning ? `${elapsed}s` : '—'), icon: '⏱' },
          ].map((s, i) => (
            <div key={i} style={{ background: 'rgba(13,21,38,0.72)', border: '1px solid rgba(99,130,190,0.12)', borderRadius: 14, padding: '16px 18px' }}>
              <p style={{ color: '#64748b', fontSize: 11, fontWeight: 600, margin: '0 0 8px' }}>{s.icon} {s.label}</p>
              <p style={{ color: s.label === 'Status' ? statusColor(research.status) : '#f1f5f9', fontSize: 20, fontWeight: 700, margin: 0 }}>{s.value}</p>
            </div>
          ))}
        </div>

        {/* Tabs */}
        <div style={{ display: 'flex', gap: 4, background: 'rgba(13,21,38,0.72)', border: '1px solid rgba(99,130,190,0.12)', borderRadius: 14, padding: 4, marginBottom: 20, overflowX: 'auto' }}>
          {tabs.map(tab => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              style={{
                flex: 1, minWidth: 90, border: 'none', cursor: 'pointer', borderRadius: 10, padding: '10px 14px',
                background: activeTab === tab.key ? '#2563eb' : 'transparent',
                color: activeTab === tab.key ? '#fff' : '#94a3b8',
                fontWeight: 600, fontSize: 13,
                boxShadow: activeTab === tab.key ? '0 4px 12px rgba(37,99,235,0.3)' : 'none',
                transition: 'all 0.2s',
              }}
            >
              {tab.emoji} {tab.label} {tab.count !== undefined && tab.count > 0 ? `(${tab.count})` : ''}
            </button>
          ))}
        </div>

        {/* ── WORKFLOW TAB ── */}
        {activeTab === 'workflow' && (
          <div style={{ opacity: mounted ? 1 : 0, transition: 'opacity 0.3s' }}>
            {research.research_plan && (
              <div style={{ background: 'rgba(13,21,38,0.72)', border: '1px solid rgba(99,130,190,0.12)', borderRadius: 14, padding: '18px 20px', marginBottom: 16 }}>
                <h3 style={{ color: '#f1f5f9', fontWeight: 600, fontSize: 13, margin: '0 0 10px', display: 'flex', alignItems: 'center', gap: 8 }}>📋 Research Plan</h3>
                <pre style={{ color: '#64748b', fontSize: 11, fontFamily: 'monospace', whiteSpace: 'pre-wrap', margin: 0 }}>{research.research_plan}</pre>
              </div>
            )}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {AGENT_ORDER.map((name, idx) => {
                const agent = agents[name];
                if (!agent) return null;
                const meta = AGENT_META[name];
                const st = agent.status;
                const ringColor = st === 'RUNNING' ? '#3b82f6' : st === 'COMPLETED' ? '#10b981' : st === 'FAILED' ? '#ef4444' : st === 'RETRYING' ? '#f59e0b' : '#334155';
                const bgColor = st === 'RUNNING' ? 'rgba(59,130,246,0.07)' : st === 'COMPLETED' ? 'rgba(16,185,129,0.07)' : st === 'FAILED' ? 'rgba(239,68,68,0.07)' : 'rgba(15,23,42,0.5)';
                return (
                  <div key={name} style={{ border: `1px solid ${ringColor}55`, background: bgColor, borderRadius: 14, padding: '14px 16px', display: 'flex', alignItems: 'center', gap: 14, transition: 'all 0.4s' }}>
                    <div style={{ width: 36, height: 36, borderRadius: 10, background: st === 'COMPLETED' ? 'rgba(16,185,129,0.15)' : st === 'RUNNING' ? 'rgba(59,130,246,0.15)' : 'rgba(30,41,59,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                      {st === 'RUNNING' ? <SpinIcon size={14} color="#60a5fa" /> : st === 'COMPLETED' ? <span style={{ color: '#34d399', fontWeight: 700 }}>✓</span> : st === 'FAILED' ? <span style={{ color: '#f87171' }}>✗</span> : <span style={{ color: '#475569', fontSize: 12 }}>{idx + 1}</span>}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 2 }}>
                        <span>{meta.emoji}</span>
                        <span style={{ color: '#f1f5f9', fontWeight: 600, fontSize: 13 }}>{meta.label}</span>
                        <StatusBadge status={st} />
                      </div>
                      <p style={{ color: '#64748b', fontSize: 11, margin: 0 }}>{agent.message || meta.desc}</p>
                      {agent.error && <p style={{ color: '#f87171', fontSize: 11, margin: '4px 0 0' }}>⚠ {agent.error}</p>}
                    </div>
                    <div style={{ textAlign: 'right', fontSize: 11, color: '#64748b', flexShrink: 0 }}>
                      {agent.duration_seconds != null && agent.duration_seconds > 0 && <div>{agent.duration_seconds.toFixed(1)}s</div>}
                      {agent.sources_found > 0 && <div>📄 {agent.sources_found}</div>}
                      {agent.claims_found > 0 && <div>🔍 {agent.claims_found}</div>}
                    </div>
                  </div>
                );
              })}
            </div>
            {research.synthesis && research.status === 'COMPLETED' && (
              <div style={{ background: 'rgba(37,99,235,0.07)', border: '1px solid rgba(37,99,235,0.2)', borderRadius: 14, padding: '18px 20px', marginTop: 16 }}>
                <h3 style={{ color: '#f1f5f9', fontWeight: 600, fontSize: 13, margin: '0 0 10px' }}>⚗️ Synthesis</h3>
                <p style={{ color: '#94a3b8', fontSize: 13, lineHeight: 1.75, margin: 0 }}>{research.synthesis}</p>
              </div>
            )}
          </div>
        )}

        {/* ── SOURCES TAB ── */}
        {activeTab === 'sources' && (
          <div style={{ opacity: mounted ? 1 : 0, transition: 'opacity 0.3s' }}>
            {research.sources.length === 0 ? (
              <EmptyState icon="📄" msg="No sources collected yet" sub={isRunning ? 'Agents are searching…' : 'Complete a research project to see sources'} />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {research.sources.map((s, i) => <SourceCard key={i} source={s} />)}
                <p style={{ color: '#475569', fontSize: 11, textAlign: 'center', marginTop: 4 }}>*Credibility scores are heuristic estimates, not scientifically validated.</p>
              </div>
            )}
          </div>
        )}

        {/* ── CLAIMS TAB ── */}
        {activeTab === 'claims' && (
          <div style={{ opacity: mounted ? 1 : 0, transition: 'opacity 0.3s' }}>
            {visibleClaims.length === 0 ? (
              <EmptyState icon="🔍" msg="No claims verified yet" sub={isRunning ? 'Fact-checker is working…' : 'Complete a research project to see claims'} />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {visibleClaims.map((c, i) => <ClaimCard key={i} claim={c} />)}
              </div>
            )}
          </div>
        )}

        {/* ── REPORT TAB ── */}
        {activeTab === 'report' && (
          <div style={{ opacity: mounted ? 1 : 0, transition: 'opacity 0.3s' }}>
            {!research.report_markdown ? (
              <EmptyState icon={isRunning ? '⏳' : '📑'} msg={isRunning ? 'Report being generated…' : 'No report available'} sub="Complete a research project to generate a report" />
            ) : (
              <div style={{ background: 'rgba(13,21,38,0.72)', border: '1px solid rgba(99,130,190,0.12)', borderRadius: 16, padding: '32px 36px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 24, paddingBottom: 20, borderBottom: '1px solid rgba(30,41,59,0.8)' }}>
                  <div>
                    <h2 style={{ color: '#f1f5f9', fontWeight: 700, fontSize: 20, margin: 0 }}>{research.title}</h2>
                    <p style={{ color: '#64748b', fontSize: 13, margin: '4px 0 0' }}>Research Report</p>
                  </div>
                  <div style={{ display: 'flex', gap: 8 }}>
                    <DownloadBtn label="PDF" icon="📄" onClick={() => handleDownload('pdf')} loading={downloading === 'pdf'} color="red" />
                    <DownloadBtn label="DOCX" icon="📝" onClick={() => handleDownload('docx')} loading={downloading === 'docx'} color="blue" />
                  </div>
                </div>
                <MarkdownRenderer content={research.report_markdown} />
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

/* ── Helpers ────────────────────────────────────────────────── */
function statusColor(s: string) {
  return s === 'COMPLETED' ? '#34d399' : s === 'RUNNING' ? '#60a5fa' : s === 'FAILED' ? '#f87171' : s === 'CANCELLED' ? '#fbbf24' : '#94a3b8';
}

function SpinIcon({ size = 16, color = '#60a5fa' }: { size?: number; color?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" style={{ animation: 'spin 1s linear infinite' }}>
      <circle cx="12" cy="12" r="10" stroke={color} strokeWidth="4" opacity="0.25" />
      <path fill={color} opacity="0.75" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
    </svg>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { bg: string; color: string }> = {
    RUNNING:   { bg: 'rgba(59,130,246,0.15)', color: '#60a5fa' },
    COMPLETED: { bg: 'rgba(16,185,129,0.15)', color: '#34d399' },
    FAILED:    { bg: 'rgba(239,68,68,0.15)', color: '#f87171' },
    RETRYING:  { bg: 'rgba(245,158,11,0.15)', color: '#fbbf24' },
    SKIPPED:   { bg: 'rgba(30,41,59,0.5)', color: '#64748b' },
    WAITING:   { bg: 'rgba(30,41,59,0.5)', color: '#64748b' },
  };
  const cfg = map[status] || map.WAITING;
  return (
    <span style={{ background: cfg.bg, color: cfg.color, border: `1px solid ${cfg.color}44`, borderRadius: 20, padding: '2px 8px', fontSize: 10, fontWeight: 700, letterSpacing: '0.03em' }}>
      {status}
    </span>
  );
}

function DownloadBtn({ label, icon, onClick, loading, color }: { label: string; icon: string; onClick: () => void; loading: boolean; color: string }) {
  const isBlue = color === 'blue';
  return (
    <button onClick={onClick} disabled={loading}
      style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '7px 14px', background: isBlue ? 'rgba(37,99,235,0.15)' : 'rgba(220,38,38,0.15)', color: isBlue ? '#93c5fd' : '#fca5a5', border: `1px solid ${isBlue ? 'rgba(37,99,235,0.3)' : 'rgba(220,38,38,0.3)'}`, borderRadius: 10, fontSize: 12, fontWeight: 600, cursor: loading ? 'wait' : 'pointer', opacity: loading ? 0.6 : 1, transition: 'all 0.2s' }}>
      {loading ? <SpinIcon size={12} color={isBlue ? '#93c5fd' : '#fca5a5'} /> : icon} {label}
    </button>
  );
}

function SourceCard({ source }: { source: Source }) {
  const cfgMap: Record<string, { bg: string; color: string }> = {
    WEB:      { bg: 'rgba(37,99,235,0.1)', color: '#93c5fd' },
    ACADEMIC: { bg: 'rgba(139,92,246,0.1)', color: '#c4b5fd' },
    NEWS:     { bg: 'rgba(245,158,11,0.1)', color: '#fcd34d' },
  };
  const cfg = cfgMap[source.source_type] || cfgMap.WEB;
  return (
    <div style={{ background: 'rgba(13,21,38,0.72)', border: '1px solid rgba(99,130,190,0.12)', borderRadius: 14, padding: '16px 18px', display: 'flex', gap: 12, transition: 'transform 0.2s' }}>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 8 }}>
          <span style={{ background: cfg.bg, color: cfg.color, border: `1px solid ${cfg.color}44`, borderRadius: 20, padding: '2px 8px', fontSize: 10, fontWeight: 700 }}>{source.source_type}</span>
          {source.is_demo && <span style={{ background: 'rgba(245,158,11,0.1)', color: '#fbbf24', border: '1px solid rgba(245,158,11,0.25)', borderRadius: 20, padding: '2px 8px', fontSize: 10, fontWeight: 700 }}>DEMO</span>}
          {source.publication_year && <span style={{ background: 'rgba(30,41,59,0.6)', color: '#94a3b8', borderRadius: 20, padding: '2px 8px', fontSize: 10 }}>{source.publication_year}</span>}
          {source.citation_count != null && <span style={{ background: 'rgba(30,41,59,0.6)', color: '#94a3b8', borderRadius: 20, padding: '2px 8px', fontSize: 10 }}>📊 {source.citation_count} citations</span>}
        </div>
        <h4 style={{ color: '#f1f5f9', fontWeight: 600, fontSize: 13, margin: '0 0 4px', lineHeight: 1.4 }}>{source.title}</h4>
        {source.authors?.length > 0 && <p style={{ color: '#64748b', fontSize: 11, margin: '0 0 6px' }}>{source.authors.slice(0, 3).join(', ')}{source.authors.length > 3 ? ` +${source.authors.length - 3}` : ''}</p>}
        {source.snippet && <p style={{ color: '#64748b', fontSize: 12, margin: '0 0 8px', overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>{source.snippet}</p>}
        {(source.relevance_score || source.credibility_score) && (
          <div style={{ display: 'flex', gap: 16, marginTop: 8 }}>
            {source.relevance_score && <MiniBar label="Relevance" value={source.relevance_score} color="#3b82f6" />}
            {source.credibility_score && <MiniBar label="Credibility*" value={source.credibility_score} color="#8b5cf6" />}
          </div>
        )}
      </div>
      {source.url && (
        <a href={source.url} target="_blank" rel="noopener noreferrer" style={{ color: '#64748b', flexShrink: 0, padding: '6px', borderRadius: 8, textDecoration: 'none', display: 'flex', alignItems: 'flex-start' }}>
          <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" /></svg>
        </a>
      )}
    </div>
  );
}

function isPlaceholderClaim(text: string): boolean {
  const normalized = text.toLowerCase().replace(/[^a-z0-9 ]/g, '').trim();
  return ['the specific claim', 'specific claim', 'the claim', 'claim text', 'insert claim', 'the actual claim', 'a factual claim'].includes(normalized);
}

function ClaimCard({ claim }: { claim: Claim }) {
  const cfgMap: Record<string, { icon: string; color: string; bg: string; border: string }> = {
    SUPPORTED:           { icon: '✅', color: '#34d399', bg: 'rgba(16,185,129,0.07)', border: 'rgba(16,185,129,0.25)' },
    PARTIALLY_SUPPORTED: { icon: '⚠️', color: '#fbbf24', bg: 'rgba(245,158,11,0.07)', border: 'rgba(245,158,11,0.25)' },
    CONTRADICTED:        { icon: '❌', color: '#f87171', bg: 'rgba(239,68,68,0.07)', border: 'rgba(239,68,68,0.25)' },
    UNVERIFIED:          { icon: '❓', color: '#94a3b8', bg: 'rgba(30,41,59,0.4)', border: 'rgba(71,85,105,0.4)' },
  };
  const cfg = cfgMap[claim.verification_status] || cfgMap.UNVERIFIED;
  const pct = Math.round(claim.confidence * 100);
  const barColor = pct > 70 ? '#10b981' : pct > 40 ? '#f59e0b' : '#ef4444';
  return (
    <div style={{ background: cfg.bg, border: `1px solid ${cfg.border}`, borderRadius: 14, padding: '16px 18px' }}>
      <div style={{ display: 'flex', gap: 12 }}>
        <span style={{ fontSize: 20, flexShrink: 0 }}>{cfg.icon}</span>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 8 }}>
            <span style={{ color: cfg.color, fontWeight: 600, fontSize: 12 }}>{claim.verification_status.replace(/_/g, ' ')}</span>
            <span style={{ color: '#64748b', fontSize: 11 }}>Confidence: {pct}%</span>
            {claim.is_conflicting && <span style={{ background: 'rgba(249,115,22,0.15)', color: '#fb923c', border: '1px solid rgba(249,115,22,0.25)', borderRadius: 20, padding: '2px 8px', fontSize: 10, fontWeight: 700 }}>⚔️ Conflicting</span>}
          </div>
          <p style={{ color: '#f1f5f9', fontSize: 13, fontWeight: 500, lineHeight: 1.6, margin: '0 0 6px' }}>"{claim.text}"</p>
          {claim.reasoning && <p style={{ color: '#64748b', fontSize: 11, fontStyle: 'italic', margin: '0 0 8px' }}>{claim.reasoning}</p>}
          <div style={{ height: 4, background: 'rgba(30,41,59,0.6)', borderRadius: 4, overflow: 'hidden' }}>
            <div style={{ height: '100%', background: barColor, borderRadius: 4, width: `${pct}%`, transition: 'width 0.5s ease' }} />
          </div>
        </div>
      </div>
    </div>
  );
}

function MiniBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
      <span style={{ color: '#64748b', fontSize: 10 }}>{label}</span>
      <div style={{ width: 60, height: 4, background: 'rgba(30,41,59,0.6)', borderRadius: 4, overflow: 'hidden' }}>
        <div style={{ height: '100%', background: color, borderRadius: 4, width: `${value * 100}%` }} />
      </div>
      <span style={{ color: '#64748b', fontSize: 10 }}>{(value * 100).toFixed(0)}%</span>
    </div>
  );
}

function EmptyState({ icon, msg, sub }: { icon: string; msg: string; sub: string }) {
  return (
    <div style={{ background: 'rgba(13,21,38,0.72)', border: '1px solid rgba(99,130,190,0.12)', borderRadius: 16, padding: '64px 24px', textAlign: 'center' }}>
      <div style={{ fontSize: 48, marginBottom: 12 }}>{icon}</div>
      <p style={{ color: '#cbd5e1', fontWeight: 600, fontSize: 15, margin: '0 0 6px' }}>{msg}</p>
      <p style={{ color: '#64748b', fontSize: 13, margin: 0 }}>{sub}</p>
    </div>
  );
}

function MarkdownRenderer({ content }: { content: string }) {
  const lines = content.split('\n');
  return (
    <div>
      {lines.map((line, i) => {
        if (line.startsWith('# '))   return <h1 key={i} style={{ fontSize: 24, fontWeight: 700, color: '#f1f5f9', margin: '24px 0 12px', letterSpacing: '-0.5px' }}>{line.slice(2)}</h1>;
        if (line.startsWith('## '))  return <h2 key={i} style={{ fontSize: 18, fontWeight: 600, color: '#93c5fd', margin: '20px 0 8px', borderBottom: '1px solid rgba(37,99,235,0.25)', paddingBottom: 6 }}>{line.slice(3)}</h2>;
        if (line.startsWith('### ')) return <h3 key={i} style={{ fontSize: 15, fontWeight: 600, color: '#cbd5e1', margin: '16px 0 6px' }}>{line.slice(4)}</h3>;
        if (line.startsWith('---'))  return <hr key={i} style={{ border: 'none', borderTop: '1px solid rgba(30,41,59,0.8)', margin: '16px 0' }} />;
        if (line.startsWith('> '))   return <blockquote key={i} style={{ borderLeft: '3px solid #2563eb', paddingLeft: 14, color: '#94a3b8', fontStyle: 'italic', margin: '12px 0' }}>{line.slice(2)}</blockquote>;
        if (line.startsWith('- ') || line.startsWith('* ')) return <p key={i} style={{ color: '#94a3b8', fontSize: 13, margin: '4px 0', paddingLeft: 16, lineHeight: 1.7 }}>• {renderInline(line.slice(2))}</p>;
        if (line.match(/^\d+\. /))   return <p key={i} style={{ color: '#94a3b8', fontSize: 13, margin: '4px 0', paddingLeft: 16, lineHeight: 1.7 }}>{renderInline(line)}</p>;
        if (line.startsWith('|'))    return <code key={i} style={{ display: 'block', background: 'rgba(30,41,59,0.6)', color: '#94a3b8', fontSize: 11, fontFamily: 'monospace', padding: '3px 10px', margin: '2px 0', borderRadius: 4 }}>{line}</code>;
        if (!line.trim())            return <div key={i} style={{ height: 8 }} />;
        return <p key={i} style={{ color: '#94a3b8', fontSize: 13, lineHeight: 1.75, margin: '6px 0' }}>{renderInline(line)}</p>;
      })}
    </div>
  );
}

function renderInline(text: string): React.ReactNode {
  const parts = text.split(/\*\*(.*?)\*\*/g);
  return parts.map((part, i) =>
    i % 2 === 1 ? <strong key={i} style={{ color: '#e2e8f0', fontWeight: 600 }}>{part}</strong> : part
  );
}
