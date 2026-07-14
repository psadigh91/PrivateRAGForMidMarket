"use client";

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { Workspace, WorkspaceCreate } from '@/types';

export function useWorkspaces() {
  const queryClient = useQueryClient();

  // Fetch all workspaces
  const { data: workspaces, isLoading, error } = useQuery<Workspace[]>({
    queryKey: ['workspaces'],
    queryFn: async () => {
      const response = await api.getWorkspaces();
      return response.data;
    },
  });

  // Create workspace
  const createWorkspace = useMutation({
    mutationFn: async (data: WorkspaceCreate) => {
      return await api.createWorkspace(data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces'] });
    },
  });

  // Delete workspace
  const deleteWorkspace = useMutation({
    mutationFn: async (workspaceId: string) => {
      return await api.deleteWorkspace(workspaceId);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces'] });
    },
  });

  return {
    workspaces: workspaces || [],
    isLoading,
    error,
    createWorkspace: createWorkspace.mutateAsync,
    deleteWorkspace: deleteWorkspace.mutateAsync,
    isCreating: createWorkspace.isPending,
    isDeleting: deleteWorkspace.isPending,
  };
}

export function useWorkspace(workspaceId: string | null) {
  return useQuery<Workspace>({
    queryKey: ['workspace', workspaceId],
    queryFn: async () => {
      if (!workspaceId) throw new Error('No workspace ID');
      return await api.getWorkspace(workspaceId);
    },
    enabled: !!workspaceId,
  });
}
