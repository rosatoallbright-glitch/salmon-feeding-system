import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../lib/api-client';
import type { Pool } from '../types';

const POOLS_KEY = ['pools'] as const;

export function usePools() {
  return useQuery<Pool[]>({
    queryKey: POOLS_KEY,
    queryFn: () => apiClient.get<Pool[]>('/pools'),
  });
}

export function usePool(poolId: string) {
  return useQuery<Pool>({
    queryKey: [...POOLS_KEY, poolId],
    queryFn: () => apiClient.get<Pool>(`/pools/${poolId}`),
    enabled: !!poolId,
  });
}

export function useCreatePool() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Omit<Pool, 'id' | 'created_at'>) => apiClient.post<Pool>('/pools', data),
    onSuccess: () => qc.invalidateQueries({ queryKey: POOLS_KEY }),
  });
}

export function useUpdatePool() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: Partial<Pool> & { id: string }) =>
      apiClient.put<Pool>(`/pools/${id}`, data),
    onSuccess: (_data, vars) => {
      qc.invalidateQueries({ queryKey: POOLS_KEY });
      qc.invalidateQueries({ queryKey: [...POOLS_KEY, vars.id] });
    },
  });
}

export function useDeletePool() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => apiClient.delete<void>(`/pools/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: POOLS_KEY }),
  });
}
