"use client";

import { useState } from 'react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import type { Workspace } from '@/types';

interface WorkspaceSelectorProps {
  workspaces: Workspace[];
  currentWorkspaceId: string | null;
  onSelectWorkspace: (workspaceId: string) => void;
  onCreateWorkspace?: (name: string) => Promise<void>;
}

export function WorkspaceSelector({
  workspaces,
  currentWorkspaceId,
  onSelectWorkspace,
  onCreateWorkspace,
}: WorkspaceSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [isCreating, setIsCreating] = useState(false);
  const [newWorkspaceName, setNewWorkspaceName] = useState('');

  const currentWorkspace = workspaces.find((w) => w.id === currentWorkspaceId);

  const handleCreate = async () => {
    if (!newWorkspaceName.trim() || !onCreateWorkspace) return;

    try {
      await onCreateWorkspace(newWorkspaceName);
      setNewWorkspaceName('');
      setIsCreating(false);
    } catch (error) {
      console.error('Failed to create workspace:', error);
    }
  };

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center space-x-2 px-4 py-2 rounded-md hover:bg-slate-100 transition-colors"
      >
        <svg
          className="w-5 h-5 text-slate-600"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
          />
        </svg>
        <span className="font-medium text-slate-900">
          {currentWorkspace?.name || 'Select Workspace'}
        </span>
        <svg
          className={`w-4 h-4 text-slate-600 transition-transform ${isOpen ? 'rotate-180' : ''}`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {isOpen && (
        <>
          <div
            className="fixed inset-0 z-10"
            onClick={() => {
              setIsOpen(false);
              setIsCreating(false);
            }}
          />
          <div className="absolute top-full left-0 mt-2 w-72 bg-white rounded-lg shadow-lg border border-slate-200 z-20">
            <div className="p-2">
              <p className="px-3 py-2 text-xs font-medium text-slate-500 uppercase">
                Your Workspaces
              </p>
              <div className="space-y-1">
                {workspaces.map((workspace) => (
                  <button
                    key={workspace.id}
                    onClick={() => {
                      onSelectWorkspace(workspace.id);
                      setIsOpen(false);
                    }}
                    className={`w-full text-left px-3 py-2 rounded-md hover:bg-slate-100 transition-colors ${
                      workspace.id === currentWorkspaceId ? 'bg-purple-50 text-purple-700' : ''
                    }`}
                  >
                    <p className="font-medium text-sm">{workspace.name}</p>
                    {workspace.description && (
                      <p className="text-xs text-slate-500 mt-0.5">{workspace.description}</p>
                    )}
                  </button>
                ))}
              </div>

              {isCreating ? (
                <div className="mt-2 p-3 border-t border-slate-200">
                  <Input
                    placeholder="Workspace name"
                    value={newWorkspaceName}
                    onChange={(e) => setNewWorkspaceName(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') handleCreate();
                      if (e.key === 'Escape') setIsCreating(false);
                    }}
                    autoFocus
                    className="mb-2"
                  />
                  <div className="flex space-x-2">
                    <Button size="sm" onClick={handleCreate} className="flex-1">
                      Create
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => setIsCreating(false)}
                      className="flex-1"
                    >
                      Cancel
                    </Button>
                  </div>
                </div>
              ) : (
                <button
                  onClick={() => setIsCreating(true)}
                  className="w-full text-left px-3 py-2 mt-2 border-t border-slate-200 text-sm text-purple-600 hover:bg-slate-50 rounded-md transition-colors flex items-center space-x-2"
                >
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 4v16m8-8H4"
                    />
                  </svg>
                  <span>New Workspace</span>
                </button>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
