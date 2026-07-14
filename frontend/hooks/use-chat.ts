"use client";

import { useState, useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { Conversation, Message, QueryRequest } from '@/types';

export function useConversations(workspaceId: string | null) {
  const { data: conversations, isLoading } = useQuery<Conversation[]>({
    queryKey: ['conversations', workspaceId],
    queryFn: async () => {
      if (!workspaceId) return [];
      const response = await api.getConversations(workspaceId);
      return response.data;
    },
    enabled: !!workspaceId,
  });

  return {
    conversations: conversations || [],
    isLoading,
  };
}

export function useConversation(conversationId: string | null) {
  const { data: conversation, isLoading } = useQuery<Conversation & { messages: Message[] }>({
    queryKey: ['conversation', conversationId],
    queryFn: async () => {
      if (!conversationId) throw new Error('No conversation ID');
      return await api.getConversation(conversationId);
    },
    enabled: !!conversationId,
  });

  return {
    conversation,
    messages: conversation?.messages || [],
    isLoading,
  };
}

export function useChat(workspaceId: string | null, conversationId: string | null) {
  const queryClient = useQueryClient();
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingMessage, setStreamingMessage] = useState('');

  // Send query
  const sendQuery = useMutation({
    mutationFn: async (request: QueryRequest) => {
      return await api.query(request);
    },
    onSuccess: () => {
      if (conversationId) {
        queryClient.invalidateQueries({ queryKey: ['conversation', conversationId] });
      }
      queryClient.invalidateQueries({ queryKey: ['conversations', workspaceId] });
    },
  });

  // Send query with streaming (simplified - would need WebSocket/SSE in production)
  const sendQueryStream = useCallback(
    async (query: string) => {
      if (!workspaceId) return;

      setIsStreaming(true);
      setStreamingMessage('');

      try {
        const response = await api.query({
          query,
          workspace_id: workspaceId,
          conversation_id: conversationId || undefined,
          stream: false, // TODO: Implement streaming
        });

        // Simulate streaming effect
        const answer = response.answer;
        const words = answer.split(' ');
        for (let i = 0; i < words.length; i++) {
          setStreamingMessage((prev) => prev + (i > 0 ? ' ' : '') + words[i]);
          await new Promise((resolve) => setTimeout(resolve, 30));
        }

        return response;
      } finally {
        setIsStreaming(false);
      }
    },
    [workspaceId, conversationId]
  );

  return {
    sendQuery: sendQuery.mutateAsync,
    sendQueryStream,
    isStreaming,
    streamingMessage,
    isSending: sendQuery.isPending,
  };
}
