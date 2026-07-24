import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../lib/api-client';
import type { Alert, AlertDashboardSummary, AlertListResponse } from '../types';

const ALERTS_KEY = ['alerts'] as const;

export function useAlerts(params: {
  pool_id?: string;
  status?: string;
  level?: string;
  page?: number;
  size?: number;
}) {
  const searchParams = new URLSearchParams();
  if (params.pool_id) searchParams.set('pool_id', params.pool_id);
  if (params.status) searchParams.set('status', params.status);
  if (params.level) searchParams.set('level', params.level);
  if (params.page) searchParams.set('page', String(params.page));
  if (params.size) searchParams.set('size', String(params.size));
  const qs = searchParams.toString();

  return useQuery<AlertListResponse>({
    queryKey: [...ALERTS_KEY, params],
    queryFn: () => apiClient.get<AlertListResponse>(`/alerts${qs ? `?${qs}` : ''}`),
  });
}

export function useAlert(id: string) {
  return useQuery<Alert>({
    queryKey: [...ALERTS_KEY, id],
    queryFn: () => apiClient.get<Alert>(`/alerts/${id}`),
    enabled: !!id,
  });
}

export function useAcknowledgeAlert() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, acked_by }: { id: string; acked_by: string }) =>
      apiClient.post<Alert>(`/alerts/${id}/ack`, { acked_by }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ALERTS_KEY }),
  });
}

export function useRecoverAlert() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiClient.post<Alert>(`/alerts/${id}/recover`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ALERTS_KEY }),
  });
}

export function useAlertDashboardSummary() {
  return useQuery<AlertDashboardSummary>({
    queryKey: [...ALERTS_KEY, 'summary'],
    queryFn: () => apiClient.get<AlertDashboardSummary>('/alerts/summary'),
    refetchInterval: 15_000,
  });
}
