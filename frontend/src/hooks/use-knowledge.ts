import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient, getAccessToken } from '../lib/api-client';
import type {
  AgentDecision,
  AgentStats,
  CrawlPresetSite,
  CrawlRequest,
  CrawlTask,
  KnowledgeDoc,
  KnowledgeStats,
  QualityAuditItem,
} from '../types';

const KB_KEY = ['knowledge'] as const;
const CRAWL_KEY = ['crawl-tasks'] as const;
const STATS_KEY = ['knowledge-stats'] as const;
const AGENT_STATS_KEY = ['agent-stats'] as const;

export function useKnowledgeDocs() {
  return useQuery<KnowledgeDoc[]>({
    queryKey: KB_KEY,
    queryFn: () => apiClient.get<KnowledgeDoc[]>('/knowledge/'),
    refetchInterval: 5000,
  });
}

export function useUploadDoc() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append('file', file);
      return fetch('/api/knowledge/upload', {
        method: 'POST',
        headers: { Authorization: `Bearer ${getAccessToken() ?? ''}` },
        body: form,
      }).then(async (r) => {
        if (!r.ok) throw new Error((await r.json()).detail);
        return r.json() as Promise<KnowledgeDoc>;
      });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: KB_KEY }),
  });
}

export function useDeleteDoc() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiClient.delete(`/knowledge/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: KB_KEY }),
  });
}

// ── M6 爬取任务 ──

export function useCrawlTasks() {
  return useQuery<CrawlTask[]>({
    queryKey: CRAWL_KEY,
    queryFn: () => apiClient.get<CrawlTask[]>('/knowledge/crawl'),
    refetchInterval: (query) => {
      const tasks = query.state.data;
      if (
        tasks &&
        tasks.some((t) => t.status === 'pending' || t.status === 'running' || t.status === 'paused')
      ) {
        return 3000;
      }
      return false;
    },
  });
}

export function useCrawlPresets() {
  return useQuery<CrawlPresetSite[]>({
    queryKey: ['crawl-presets'],
    queryFn: () => apiClient.get<CrawlPresetSite[]>('/knowledge/presets'),
    staleTime: Infinity,
  });
}

export function useStartCrawl() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: CrawlRequest) => apiClient.post<CrawlTask>('/knowledge/crawl', body),
    onSuccess: () => qc.invalidateQueries({ queryKey: CRAWL_KEY }),
  });
}

export function useRerunCrawl() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (taskId: string) =>
      apiClient.post<CrawlTask>(`/knowledge/crawl/${taskId}/rerun`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: CRAWL_KEY }),
  });
}

export function usePauseCrawl() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (taskId: string) => apiClient.post(`/knowledge/crawl/${taskId}/pause`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: CRAWL_KEY }),
  });
}

export function useResumeCrawl() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (taskId: string) => apiClient.post(`/knowledge/crawl/${taskId}/resume`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: CRAWL_KEY }),
  });
}

export function useStopCrawl() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (taskId: string) => apiClient.post(`/knowledge/crawl/${taskId}/stop`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: CRAWL_KEY }),
  });
}

// ── M6 文档审计 ──

export function useAuditDocs() {
  return useQuery<QualityAuditItem[]>({
    queryKey: ['audit-docs'],
    queryFn: () => apiClient.get<QualityAuditItem[]>('/knowledge/audit'),
  });
}

export function useBatchDelete() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (docIds: string[]) =>
      apiClient.post<{ deleted: number }>('/knowledge/batch-delete', docIds),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: KB_KEY });
      qc.invalidateQueries({ queryKey: ['audit-docs'] });
      qc.invalidateQueries({ queryKey: STATS_KEY });
    },
  });
}

// ── M6 知识统计 ──

export function useKnowledgeStats() {
  return useQuery<KnowledgeStats>({
    queryKey: STATS_KEY,
    queryFn: () => apiClient.get<KnowledgeStats>('/knowledge/stats'),
    refetchInterval: 10000,
  });
}

// ── M6 Agent 统计 ──

export function useAgentStats() {
  return useQuery<AgentStats>({
    queryKey: AGENT_STATS_KEY,
    queryFn: () => apiClient.get<AgentStats>('/knowledge/agent/stats'),
  });
}

export function useAgentDecisions(taskId?: string | null, point?: string | null) {
  const params = new URLSearchParams();
  if (taskId) params.set('task_id', taskId);
  if (point) params.set('point', point);
  const qs = params.toString();
  return useQuery<AgentDecision[]>({
    queryKey: ['agent-decisions', { taskId, point }],
    queryFn: () =>
      apiClient.get<AgentDecision[]>(`/knowledge/agent/decisions${qs ? `?${qs}` : ''}`),
    refetchInterval: 10000,
  });
}

// ── 单 URL 抓取 ──

export function useFetchUrl() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { url: string; title?: string }) =>
      apiClient.post<KnowledgeDoc>('/knowledge/fetch-url', payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: KB_KEY });
      qc.invalidateQueries({ queryKey: STATS_KEY });
    },
  });
}
