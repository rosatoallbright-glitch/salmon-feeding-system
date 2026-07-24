import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../lib/api-client';
import type { EnvPoint } from '../types';

export function useCurrentEnv(poolId: string, enabled = true) {
  return useQuery<EnvPoint>({
    queryKey: ['environment', 'current', poolId],
    queryFn: () => apiClient.get<EnvPoint>(`/environment/current?pool_id=${poolId}`),
    enabled: !!poolId && enabled,
    refetchInterval: 30_000,
  });
}

export function useEnvHistory(poolId: string, hours = 24, enabled = true) {
  return useQuery<EnvPoint[]>({
    queryKey: ['environment', 'history', poolId, hours],
    queryFn: () =>
      apiClient.get<EnvPoint[]>(`/environment/history?pool_id=${poolId}&hours=${hours}`),
    enabled: !!poolId && enabled,
  });
}
