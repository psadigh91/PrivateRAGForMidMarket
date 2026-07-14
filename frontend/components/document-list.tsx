"use client";

import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { formatBytes, formatRelativeTime } from '@/lib/utils';
import type { Document } from '@/types';

interface DocumentListProps {
  documents: Document[];
  isLoading?: boolean;
  onDelete?: (documentId: string) => void;
}

export function DocumentList({ documents, isLoading, onDelete }: DocumentListProps) {
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleDelete = async (documentId: string) => {
    if (!onDelete) return;
    if (!confirm('Are you sure you want to delete this document?')) return;

    setDeletingId(documentId);
    try {
      await onDelete(documentId);
    } finally {
      setDeletingId(null);
    }
  };

  const getFileIcon = (mimeType: string) => {
    if (mimeType.includes('pdf')) return '📄';
    if (mimeType.includes('word') || mimeType.includes('document')) return '📝';
    if (mimeType.includes('spreadsheet') || mimeType.includes('excel')) return '📊';
    if (mimeType.includes('text')) return '📃';
    return '📁';
  };

  const getStatusBadge = (status: string) => {
    const badges = {
      pending: { bg: 'bg-yellow-100', text: 'text-yellow-800', label: 'Pending' },
      processing: { bg: 'bg-blue-100', text: 'text-blue-800', label: 'Processing' },
      completed: { bg: 'bg-green-100', text: 'text-green-800', label: 'Ready' },
      failed: { bg: 'bg-red-100', text: 'text-red-800', label: 'Failed' },
    };

    const badge = badges[status as keyof typeof badges] || badges.pending;

    return (
      <span className={`px-2 py-1 text-xs font-medium rounded-full ${badge.bg} ${badge.text}`}>
        {badge.label}
      </span>
    );
  };

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {[1, 2, 3].map((i) => (
          <Card key={i} className="animate-pulse">
            <CardHeader>
              <div className="h-4 bg-slate-200 rounded w-3/4"></div>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                <div className="h-3 bg-slate-200 rounded"></div>
                <div className="h-3 bg-slate-200 rounded w-2/3"></div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <Card className="p-12 text-center">
        <div className="flex flex-col items-center space-y-4">
          <svg
            className="w-16 h-16 text-slate-300"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
            />
          </svg>
          <div>
            <p className="text-lg font-medium text-slate-900">No documents yet</p>
            <p className="text-sm text-slate-500 mt-1">Upload your first document to get started</p>
          </div>
        </div>
      </Card>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {documents.map((doc) => (
        <Card key={doc.id} className="hover:shadow-md transition-shadow">
          <CardHeader>
            <div className="flex items-start justify-between">
              <div className="flex items-start space-x-3 flex-1 min-w-0">
                <span className="text-3xl">{getFileIcon(doc.mime_type)}</span>
                <div className="flex-1 min-w-0">
                  <CardTitle className="text-base truncate" title={doc.original_filename}>
                    {doc.original_filename}
                  </CardTitle>
                  <div className="mt-1">{getStatusBadge(doc.processing_status)}</div>
                </div>
              </div>
            </div>
          </CardHeader>

          <CardContent>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between text-slate-600">
                <span>Size:</span>
                <span className="font-medium">{formatBytes(doc.size_bytes)}</span>
              </div>

              {doc.chunk_count > 0 && (
                <div className="flex justify-between text-slate-600">
                  <span>Chunks:</span>
                  <span className="font-medium">{doc.chunk_count}</span>
                </div>
              )}

              <div className="flex justify-between text-slate-600">
                <span>Uploaded:</span>
                <span className="font-medium">{formatRelativeTime(doc.created_at)}</span>
              </div>

              {doc.processing_status === 'failed' && doc.error_message && (
                <div className="mt-2 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-700">
                  {doc.error_message}
                </div>
              )}
            </div>

            <div className="mt-4 flex space-x-2">
              <Button
                variant="outline"
                size="sm"
                className="flex-1"
                onClick={() => {
                  // TODO: Implement download
                  console.log('Download', doc.id);
                }}
              >
                Download
              </Button>
              <Button
                variant="destructive"
                size="sm"
                onClick={() => handleDelete(doc.id)}
                disabled={deletingId === doc.id}
              >
                {deletingId === doc.id ? 'Deleting...' : 'Delete'}
              </Button>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
