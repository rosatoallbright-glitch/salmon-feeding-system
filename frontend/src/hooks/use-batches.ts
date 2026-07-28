import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../lib/api-client';
import type { Batch, BatchCreate, BatchHarvest, BatchSummary } from '../types';

const BATCHES_KEY = ['batches'] as const;

export function useBatches(pool_id?: string, status?: string) {
  const params = new URLSearchParams();
  if (pool_id) params.set('pool_id', pool_id);
  if (status) params.set('status', status);
  const qs = params.toString();
  return useQuery<Batch[]>({
    queryKey: [...BATCHES_KEY, { pool_id, status }],
    queryFn: () => apiClient.get<Batch[]>(`/batches/${qs ? `?${qs}` : ''}`),
  });
}

export function useBatchSummary(batch_id: string) {
  return useQuery<BatchSummary>({
    queryKey: [...BATCHES_KEY, 'summary', batch_id],
    queryFn: () => apiClient.get<BatchSummary>(`/batches/${batch_id}/summary`),
    enabled: !!batch_id,
  });
}

export function useCreateBatch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: BatchCreate) => apiClient.post<Batch>('/batches/', data),
    onSuccess: () => qc.invalidateQueries({ queryKey: BATCHES_KEY }),
  });
}

export function useHarvestBatch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: BatchHarvest }) =>
      apiClient.post(`/batches/${id}/harvest`, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: BATCHES_KEY }),
  });
}
