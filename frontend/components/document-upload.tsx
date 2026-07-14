"use client";

import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Button } from './ui/button';
import { Card } from './ui/card';
import { useDocuments } from '@/hooks/use-documents';
import { useToast } from '@/hooks/use-toast';
import { api } from '@/lib/api';

interface DocumentUploadProps {
  workspaceId: string;
  onUploadComplete?: () => void;
}

export function DocumentUpload({ workspaceId, onUploadComplete }: DocumentUploadProps) {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<Record<string, number>>({});
  const { toast } = useToast();

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      setUploading(true);
      setUploadProgress({});

      try {
        for (const file of acceptedFiles) {
          // Validate file type
          const allowedTypes = [
            'application/pdf',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'text/plain',
            'text/markdown',
            'text/csv',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
          ];

          if (!allowedTypes.includes(file.type) && !file.name.match(/\.(pdf|docx|txt|md|csv|xlsx)$/i)) {
            toast({
              title: 'Invalid file type',
              description: `${file.name} is not a supported file type.`,
              variant: 'destructive',
            });
            continue;
          }

          // Validate file size (100MB max)
          if (file.size > 100 * 1024 * 1024) {
            toast({
              title: 'File too large',
              description: `${file.name} exceeds the 100MB limit.`,
              variant: 'destructive',
            });
            continue;
          }

          setUploadProgress((prev) => ({ ...prev, [file.name]: 0 }));

          try {
            // Step 1: Get presigned URL from backend
            const uploadResponse = await api.uploadDocument(
              workspaceId,
              file.name,
              file.type,
              file.size
            );

            setUploadProgress((prev) => ({ ...prev, [file.name]: 30 }));

            // Step 2: Upload file to S3 (or backend depending on setup)
            if (uploadResponse.upload_url) {
              // Upload to S3 via presigned URL
              await fetch(uploadResponse.upload_url, {
                method: 'PUT',
                body: file,
                headers: {
                  'Content-Type': file.type,
                },
              });
            } else {
              // Direct upload to backend (fallback)
              const formData = new FormData();
              formData.append('file', file);

              await api.client.post(
                `/documents/${uploadResponse.document_id}/upload`,
                formData,
                {
                  headers: {
                    'Content-Type': 'multipart/form-data',
                  },
                }
              );
            }

            setUploadProgress((prev) => ({ ...prev, [file.name]: 100 }));

            toast({
              title: 'Upload successful',
              description: `${file.name} is now processing.`,
              variant: 'success',
            });
          } catch (fileError: any) {
            console.error(`Upload failed for ${file.name}:`, fileError);
            toast({
              title: 'Upload failed',
              description: `Failed to upload ${file.name}: ${fileError.message}`,
              variant: 'destructive',
            });
            setUploadProgress((prev) => {
              const newProgress = { ...prev };
              delete newProgress[file.name];
              return newProgress;
            });
          }
        }

        onUploadComplete?.();
      } finally {
        setUploading(false);
        setTimeout(() => setUploadProgress({}), 3000); // Clear progress after 3s
      }
    },
    [workspaceId, onUploadComplete, toast]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt'],
      'text/markdown': ['.md'],
      'text/csv': ['.csv'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
    },
    maxSize: 100 * 1024 * 1024, // 100MB
    multiple: true,
  });

  return (
    <div className="space-y-4">
      <Card
        {...getRootProps()}
        className={`border-2 border-dashed p-8 text-center cursor-pointer transition-colors ${
          isDragActive
            ? 'border-purple-500 bg-purple-50'
            : 'border-slate-300 hover:border-purple-400 hover:bg-slate-50'
        }`}
      >
        <input {...getInputProps()} />

        <div className="flex flex-col items-center space-y-4">
          <svg
            className="w-16 h-16 text-slate-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
            />
          </svg>

          {isDragActive ? (
            <p className="text-lg font-medium text-purple-600">Drop files here...</p>
          ) : (
            <>
              <div>
                <p className="text-lg font-medium text-slate-900">
                  Drag & drop files here, or click to select
                </p>
                <p className="text-sm text-slate-500 mt-1">
                  Supports PDF, DOCX, TXT, MD, CSV, XLSX (max 100MB each)
                </p>
              </div>
              <Button type="button" disabled={uploading}>
                {uploading ? 'Uploading...' : 'Select Files'}
              </Button>
            </>
          )}
        </div>
      </Card>

      {Object.keys(uploadProgress).length > 0 && (
        <div className="space-y-3">
          <p className="text-sm font-medium text-slate-700">Upload progress:</p>
          {Object.entries(uploadProgress).map(([filename, progress]) => (
            <div key={filename} className="space-y-1">
              <div className="flex justify-between text-sm">
                <span className="text-slate-600 truncate">{filename}</span>
                <span className="text-slate-500">{progress}%</span>
              </div>
              <div className="w-full bg-slate-200 rounded-full h-2">
                <div
                  className="bg-purple-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
