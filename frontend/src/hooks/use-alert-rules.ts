import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../lib/api-client';
import type { AlertRule, AlertRuleCreate, AlertRuleUpdate } from '../types';

const RULES_KEY = ['alert-rules'] as const;

export function useAlertRules() {
  return useQuery<AlertRule[]>({
    queryKey: RULES_KEY,
    queryFn: () => apiClient.get<AlertRule[]>('/alert-rules'),
  });
}

export function useCreateAlertRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: AlertRuleCreate) => apiClient.post<AlertRule>('/alert-rules', data),
    onSuccess: () => qc.invalidateQueries({ queryKey: RULES_KEY }),
  });
}

export function useUpdateAlertRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: AlertRuleUpdate & { id: string }) =>
      apiClient.put<AlertRule>(`/alert-rules/${id}`, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: RULES_KEY }),
  });
}

export function useToggleAlertRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, enabled }: { id: string; enabled: boolean }) =>
      apiClient.post<AlertRule>(`/alert-rules/${id}/toggle?enabled=${enabled}`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: RULES_KEY }),
  });
}
