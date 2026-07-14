"use client";

import { useState } from 'react';
import { useDocuments } from '@/hooks/use-documents';
import { useWorkspaceContext } from '@/contexts/workspace-context';
import { DocumentUpload } from '@/components/document-upload';
import { DocumentList } from '@/components/document-list';
import { Button } from '@/components/ui/button';
import { Card, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export default function DocumentsPage() {
  const [showUpload, setShowUpload] = useState(false);
  const { currentWorkspaceId, currentWorkspace } = useWorkspaceContext();
  const { documents, deleteDocument, isLoading } = useDocuments(currentWorkspaceId);

  const handleUploadComplete = () => {
    setShowUpload(false);
    // Documents will auto-refresh via React Query
  };

  const stats = {
    total: documents.length,
    processing: documents.filter((d) => d.processing_status === 'processing').length,
    ready: documents.filter((d) => d.processing_status === 'completed' || d.processing_status === 'ready').length,
  };

  if (!currentWorkspaceId) {
    return (
      <div className="flex items-center justify-center h-full">
        <Card className="max-w-md">
          <CardHeader>
            <CardTitle>No Workspace Selected</CardTitle>
            <CardDescription>
              Please select or create a workspace to manage documents.
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Documents</h1>
          <p className="text-slate-600 mt-1">
            {currentWorkspace?.name || 'Manage your document library'}
          </p>
        </div>
        <Button onClick={() => setShowUpload(!showUpload)}>
          {showUpload ? 'Close Upload' : 'Upload Documents'}
        </Button>
      </div>

      {showUpload && (
        <DocumentUpload workspaceId={currentWorkspaceId} onUploadComplete={handleUploadComplete} />
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <p className="text-sm font-medium text-slate-600">Total Documents</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{stats.total}</p>
        </div>
        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <p className="text-sm font-medium text-slate-600">Processing</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{stats.processing}</p>
        </div>
        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <p className="text-sm font-medium text-slate-600">Ready</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{stats.ready}</p>
        </div>
      </div>

      <DocumentList
        documents={documents}
        isLoading={isLoading}
        onDelete={deleteDocument}
      />
    </div>
  );
}
