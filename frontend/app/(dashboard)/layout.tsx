"use client";

import { useAuth } from '@/hooks/use-auth';
import { WorkspaceProvider, useWorkspaceContext } from '@/contexts/workspace-context';
import { WorkspaceSelector } from '@/components/workspace-selector';
import { ErrorBoundary } from '@/components/error-boundary';
import { useRouter, usePathname } from 'next/navigation';
import { useEffect } from 'react';
import Link from 'next/link';

function DashboardContent({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading, user, logout } = useAuth();
  const { workspaces, currentWorkspaceId, setCurrentWorkspaceId, createWorkspace } = useWorkspaceContext();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push('/login');
    }
  }, [isLoading, isAuthenticated, router]);

  const handleCreateWorkspace = async (name: string) => {
    await createWorkspace({ name });
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto"></div>
          <p className="mt-4 text-slate-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return null; // Will redirect via useEffect
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Top Navigation */}
      <nav className="bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center space-x-8">
              <Link href="/dashboard" className="text-xl font-bold text-slate-900 hover:text-purple-600">
                🔐 Private RAG
              </Link>

              <WorkspaceSelector
                workspaces={workspaces}
                currentWorkspaceId={currentWorkspaceId}
                onSelectWorkspace={setCurrentWorkspaceId}
                onCreateWorkspace={handleCreateWorkspace}
              />
            </div>

            <div className="flex items-center space-x-6">
              <Link
                href="/dashboard"
                className={`text-sm font-medium ${
                  pathname === '/dashboard' ? 'text-purple-600' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Dashboard
              </Link>
              <Link
                href="/dashboard/documents"
                className={`text-sm font-medium ${
                  pathname === '/dashboard/documents' ? 'text-purple-600' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Documents
              </Link>
              <Link
                href="/dashboard/chat"
                className={`text-sm font-medium ${
                  pathname === '/dashboard/chat' ? 'text-purple-600' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Chat
              </Link>

              <div className="border-l border-slate-300 h-6"></div>

              <span className="text-sm text-slate-600">
                {user?.first_name} {user?.last_name}
              </span>
              <button
                onClick={logout}
                className="text-sm text-purple-600 hover:text-purple-700 font-medium"
              >
                Sign out
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>
    </div>
  );
}

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <ErrorBoundary>
      <WorkspaceProvider>
        <DashboardContent>{children}</DashboardContent>
      </WorkspaceProvider>
    </ErrorBoundary>
  );
}
