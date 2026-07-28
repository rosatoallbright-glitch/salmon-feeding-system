import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient, getAccessToken } from '../lib/api-client';
import type { KnowledgeDoc } from '../types';

const KB_KEY = ['knowledge'] as const;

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
