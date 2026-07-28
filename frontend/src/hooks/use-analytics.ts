import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../lib/api-client';
import type { EfficiencyResult, FcrResult, FcrTrend, GrowthResult } from '../types';

const ANALYTICS_KEY = ['analytics'] as const;

export function useFcr(params: { pool_id: string; start_date: string; end_date: string }) {
  const qs = `pool_id=${params.pool_id}&start_date=${params.start_date}&end_date=${params.end_date}`;
  return useQuery<FcrResult>({
    queryKey: [...ANALYTICS_KEY, 'fcr', params],
    queryFn: () => apiClient.get<FcrResult>(`/analytics/fcr?${qs}`),
    enabled: !!params.pool_id,
  });
}

export function useFcrTrend(pool_id: string, weeks = 12) {
  return useQuery<FcrTrend>({
    queryKey: [...ANALYTICS_KEY, 'fcr-trend', pool_id, weeks],
    queryFn: () =>
      apiClient.get<FcrTrend>(`/analytics/fcr-trend?pool_id=${pool_id}&weeks=${weeks}`),
    enabled: !!pool_id,
  });
}

export function useGrowth(pool_id: string) {
  return useQuery<GrowthResult>({
    queryKey: [...ANALYTICS_KEY, 'growth', pool_id],
    queryFn: () => apiClient.get<GrowthResult>(`/analytics/growth?pool_id=${pool_id}`),
    enabled: !!pool_id,
  });
}

export function useEfficiency(pool_id: string, hours = 168) {
  return useQuery<EfficiencyResult>({
    queryKey: [...ANALYTICS_KEY, 'efficiency', pool_id, hours],
    queryFn: () =>
      apiClient.get<EfficiencyResult>(`/analytics/efficiency?pool_id=${pool_id}&hours=${hours}`),
    enabled: !!pool_id,
  });
}
