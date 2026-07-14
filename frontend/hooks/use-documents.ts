"use client";

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { Document } from '@/types';

export function useDocuments(workspaceId: string | null) {
  const queryClient = useQueryClient();

  // Fetch documents for workspace
  const { data: documents, isLoading, error } = useQuery<Document[]>({
    queryKey: ['documents', workspaceId],
    queryFn: async () => {
      if (!workspaceId) return [];
      const response = await api.getDocuments(workspaceId);
      return response.data;
    },
    enabled: !!workspaceId,
  });

  // Upload document
  const uploadDocument = useMutation({
    mutationFn: async ({
      workspaceId,
      file,
    }: {
      workspaceId: string;
      file: File;
    }) => {
      // Step 1: Get upload URL
      const uploadResponse = await api.createDocumentUpload({
        workspace_id: workspaceId,
        filename: file.name,
        mime_type: file.type,
        size_bytes: file.size,
      });

      // Step 2: Upload file to S3 (or local storage in dev)
      // For now, we'll simulate this - in production, upload to presigned URL
      // await fetch(uploadResponse.upload_url, {
      //   method: 'PUT',
      //   body: file,
      //   headers: { 'Content-Type': file.type },
      // });

      return uploadResponse;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['documents', variables.workspaceId] });
    },
  });

  // Delete document
  const deleteDocument = useMutation({
    mutationFn: async (documentId: string) => {
      return await api.deleteDocument(documentId);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', workspaceId] });
    },
  });

  return {
    documents: documents || [],
    isLoading,
    error,
    uploadDocument: uploadDocument.mutateAsync,
    deleteDocument: deleteDocument.mutateAsync,
    isUploading: uploadDocument.isPending,
    isDeleting: deleteDocument.isPending,
  };
}

export function useDocument(documentId: string | null) {
  return useQuery<Document>({
    queryKey: ['document', documentId],
    queryFn: async () => {
      if (!documentId) throw new Error('No document ID');
      return await api.getDocument(documentId);
    },
    enabled: !!documentId,
  });
}
