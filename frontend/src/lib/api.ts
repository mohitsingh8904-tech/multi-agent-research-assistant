// Use same-origin /api requests so Next.js can proxy them through the rewrite
// configured in next.config.ts. This avoids browser CORS failures in production.
const API_BASE = '';

export interface ResearchProject {
  id: string;
  title: string;
  query: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  depth: string;
  source_types: string;
  is_demo: boolean;
  total_sources: number;
  verified_claims: number;
  duration_seconds?: number;
  error_message?: string;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

export interface AgentStatus {
  name: string;
  status: 'WAITING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'SKIPPED' | 'RETRYING';
  message?: string;
  sources_found: number;
  claims_found: number;
  duration_seconds?: number;
  error?: string;
}

export interface Source {
  id?: string;
  source_type: 'WEB' | 'ACADEMIC' | 'NEWS';
  title: string;
  url?: string;
  domain?: string;
  snippet?: string;
  authors: string[];
  publication_year?: number;
  publication_date?: string;
  doi?: string;
  citation_count?: number;
  relevance_score?: number;
  credibility_score?: number;
  is_demo: boolean;
}

export interface ClaimEvidence { id: string; title: string; url?: string; source_type: string; snippet?: string; doi?: string; supports_claim: boolean; }

export interface Claim {
  id?: string;
  text: string;
  verification_status: 'SUPPORTED' | 'PARTIALLY_SUPPORTED' | 'CONTRADICTED' | 'UNVERIFIED';
  confidence: number;
  reasoning?: string;
  is_conflicting: boolean;
  evidence_sources?: ClaimEvidence[];
}

export interface ResearchDetail extends ResearchProject {
  research_plan?: string;
  agent_statuses: AgentStatus[];
  sources: Source[];
  claims: Claim[];
  conflicts: any[];
  report_markdown?: string;
  synthesis?: string;
}

export interface Report {
  id?: string;
  project_id: string;
  title: string;
  executive_summary?: string;
  methodology?: string;
  key_findings?: string;
  conclusion?: string;
  full_markdown?: string;
  pdf_path?: string;
  docx_path?: string;
  created_at?: string;
}

class ApiClient {
  private token: string | null = null;

  setToken(token: string | null) {
    this.token = token;
    if (token) {
      localStorage.setItem('auth_token', token);
    } else {
      localStorage.removeItem('auth_token');
    }
  }

  getToken(): string | null {
    if (this.token) return this.token;
    if (typeof window !== 'undefined') {
      return localStorage.getItem('auth_token');
    }
    return null;
  }

  private async request<T>(path: string, options?: RequestInit): Promise<T> {
    const token = this.getToken();
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options?.headers || {}),
    };

    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    if (response.status === 401) {
      this.setToken(null);
      throw new Error('Authentication required. Please log in.');
    }

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
      throw new Error(errorData.detail || `HTTP ${response.status}`);
    }

    if (response.status === 204) return undefined as unknown as T;
    return response.json();
  }

  // Auth
  async login(username: string, password: string): Promise<{ access_token: string }> {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    const response = await fetch(`${API_BASE}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData,
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Login failed' }));
      throw new Error(err.detail || 'Login failed');
    }
    const data = await response.json();
    this.setToken(data.access_token);
    return data;
  }

  async register(email: string, username: string, password: string, fullName?: string) {
    return this.request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, username, password, full_name: fullName }),
    });
  }

  async getMe() {
    return this.request('/api/auth/me');
  }

  // Research
  async createResearch(query: string, depth: string, sourceTypes: string[]): Promise<ResearchProject> {
    return this.request('/api/research', {
      method: 'POST',
      body: JSON.stringify({ query, depth, source_types: sourceTypes }),
    });
  }

  async listResearch(): Promise<ResearchProject[]> {
    return this.request('/api/research');
  }

  async getResearch(id: string): Promise<ResearchDetail> {
    return this.request(`/api/research/${id}`);
  }

  async cancelResearch(id: string) {
    return this.request(`/api/research/${id}/cancel`, { method: 'POST' });
  }

  async deleteResearch(id: string) {
    return this.request(`/api/research/${id}`, { method: 'DELETE' });
  }

  // Reports
  async getReport(projectId: string): Promise<Report> {
    return this.request(`/api/research/${projectId}/report`);
  }

  getPdfUrl(projectId: string): string {
    const token = this.getToken();
    return `${API_BASE}/api/research/${projectId}/report/pdf?token=${token}`;
  }

  getDocxUrl(projectId: string): string {
    const token = this.getToken();
    return `${API_BASE}/api/research/${projectId}/report/docx?token=${token}`;
  }

  async downloadPdf(projectId: string) {
    const token = this.getToken();
    const response = await fetch(`${API_BASE}/api/research/${projectId}/report/pdf`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: '' }));
      throw new Error(errorData.detail || `PDF download failed (HTTP ${response.status})`);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `research_report_${projectId.slice(0, 8)}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  }

  async downloadDocx(projectId: string) {
    const token = this.getToken();
    const response = await fetch(`${API_BASE}/api/research/${projectId}/report/docx`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: '' }));
      throw new Error(errorData.detail || `DOCX download failed (HTTP ${response.status})`);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `research_report_${projectId.slice(0, 8)}.docx`;
    a.click();
    URL.revokeObjectURL(url);
  }

  // Health
  async health() {
    return this.request('/api/health');
  }
}

export const apiClient = new ApiClient();
