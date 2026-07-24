import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../lib/api-client';
import type {
  FeedingInput,
  FeedingRecord,
  FeedingRecordCreate,
  FeedingResult,
  GrowthRecord,
} from '../types';

const RECORDS_KEY = ['feeding', 'records'] as const;
const GROWTH_KEY = ['growth', 'records'] as const;

export function useFeedingCalculate() {
  return useMutation({
    mutationFn: (input: FeedingInput) => apiClient.post<FeedingResult>('/feeding/calculate', input),
  });
}

export function useFeedingRecords(poolId?: string, from?: string, to?: string) {
  const params = new URLSearchParams();
  if (poolId) params.set('pool_id', poolId);
  if (from) params.set('from', from);
  if (to) params.set('to', to);
  const qs = params.toString();
  return useQuery<FeedingRecord[]>({
    queryKey: [...RECORDS_KEY, poolId, from, to],
    queryFn: () => apiClient.get<FeedingRecord[]>(`/feeding/records${qs ? `?${qs}` : ''}`),
    enabled: !!poolId,
  });
}

export function useCreateFeedingRecord() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: FeedingRecordCreate) =>
      apiClient.post<FeedingRecord>('/feeding/records', data),
    onSuccess: (_data, vars) => {
      qc.invalidateQueries({ queryKey: RECORDS_KEY });
      qc.invalidateQueries({ queryKey: ['pools'] });
      qc.invalidateQueries({ queryKey: ['growth', 'records', vars.pool_id] });
    },
  });
}

export function useGrowthRecords(poolId: string) {
  return useQuery<GrowthRecord[]>({
    queryKey: [...GROWTH_KEY, poolId],
    queryFn: () => apiClient.get<GrowthRecord[]>(`/growth/records?pool_id=${poolId}`),
    enabled: !!poolId,
  });
}

export function useCreateGrowthRecord() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      pool_id: string;
      record_date: string;
      avg_weight: number;
      sample_count?: number;
    }) => apiClient.post<GrowthRecord>('/growth/records', data),
    onSuccess: (_data, vars) => {
      qc.invalidateQueries({ queryKey: GROWTH_KEY });
      qc.invalidateQueries({ queryKey: ['pools'] });
      qc.invalidateQueries({ queryKey: ['pools', vars.pool_id] });
    },
  });
}
