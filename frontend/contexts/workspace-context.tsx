"use client";

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { useWorkspaces } from '@/hooks/use-workspaces';
import { Workspace } from '@/types';

interface WorkspaceContextType {
  currentWorkspace: Workspace | null;
  currentWorkspaceId: string | null;
  workspaces: Workspace[];
  setCurrentWorkspaceId: (id: string) => void;
  isLoading: boolean;
  createWorkspace: (data: { name: string; description?: string }) => Promise<Workspace>;
}

const WorkspaceContext = createContext<WorkspaceContextType | undefined>(undefined);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const { workspaces, createWorkspace: createWorkspaceMutation, isLoading } = useWorkspaces();
  const [currentWorkspaceId, setCurrentWorkspaceId] = useState<string | null>(null);

  // Auto-select first workspace on load
  useEffect(() => {
    if (workspaces.length > 0 && !currentWorkspaceId) {
      setCurrentWorkspaceId(workspaces[0].id);
    }
  }, [workspaces, currentWorkspaceId]);

  // Persist workspace selection to localStorage
  useEffect(() => {
    if (currentWorkspaceId) {
      localStorage.setItem('currentWorkspaceId', currentWorkspaceId);
    }
  }, [currentWorkspaceId]);

  // Restore workspace selection from localStorage
  useEffect(() => {
    const savedWorkspaceId = localStorage.getItem('currentWorkspaceId');
    if (savedWorkspaceId && workspaces.some(w => w.id === savedWorkspaceId)) {
      setCurrentWorkspaceId(savedWorkspaceId);
    }
  }, [workspaces]);

  const currentWorkspace = workspaces.find(w => w.id === currentWorkspaceId) || null;

  const handleCreateWorkspace = async (data: { name: string; description?: string }) => {
    const workspace = await createWorkspaceMutation(data);
    setCurrentWorkspaceId(workspace.id);
    return workspace;
  };

  return (
    <WorkspaceContext.Provider
      value={{
        currentWorkspace,
        currentWorkspaceId,
        workspaces,
        setCurrentWorkspaceId,
        isLoading,
        createWorkspace: handleCreateWorkspace,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspaceContext() {
  const context = useContext(WorkspaceContext);
  if (context === undefined) {
    throw new Error('useWorkspaceContext must be used within a WorkspaceProvider');
  }
  return context;
}
