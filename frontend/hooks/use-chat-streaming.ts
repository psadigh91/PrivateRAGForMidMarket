"use client";

import { useState, useCallback } from 'react';
import { api } from '@/lib/api';

interface StreamingState {
  isStreaming: boolean;
  currentMessage: string;
  error: string | null;
}

export function useChatStreaming() {
  const [streamingState, setStreamingState] = useState<StreamingState>({
    isStreaming: false,
    currentMessage: '',
    error: null,
  });

  const sendQueryWithStreaming = useCallback(
    async (
      query: string,
      workspaceId: string,
      onComplete: (answer: string, sources: any[]) => void
    ) => {
      setStreamingState({
        isStreaming: true,
        currentMessage: '',
        error: null,
      });

      try {
        const token = localStorage.getItem('token');
        if (!token) {
          throw new Error('Not authenticated');
        }

        const response = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/v1/query/stream`,
          {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify({
              query,
              workspace_id: workspaceId,
              top_k: 5,
              include_sources: true,
            }),
          }
        );

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const reader = response.body?.getReader();
        if (!reader) {
          throw new Error('Response body is not readable');
        }

        const decoder = new TextDecoder();
        let fullMessage = '';
        let sources: any[] = [];

        while (true) {
          const { done, value } = await reader.read();

          if (done) {
            break;
          }

          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split('\n');

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = line.slice(6);

              if (data === '[DONE]') {
                continue;
              }

              try {
                const parsed = JSON.parse(data);

                if (parsed.type === 'token') {
                  fullMessage += parsed.content;
                  setStreamingState((prev) => ({
                    ...prev,
                    currentMessage: fullMessage,
                  }));
                } else if (parsed.type === 'sources') {
                  sources = parsed.sources;
                } else if (parsed.type === 'error') {
                  throw new Error(parsed.message);
                }
              } catch (parseError) {
                console.warn('Failed to parse SSE message:', data);
              }
            }
          }
        }

        setStreamingState({
          isStreaming: false,
          currentMessage: '',
          error: null,
        });

        onComplete(fullMessage, sources);
      } catch (error: any) {
        console.error('Streaming error:', error);
        setStreamingState({
          isStreaming: false,
          currentMessage: '',
          error: error.message || 'Failed to stream response',
        });

        // Fallback to non-streaming API
        try {
          const result = await api.query({
            query,
            workspace_id: workspaceId,
            top_k: 5,
            include_sources: true,
          });

          onComplete(result.answer, result.sources || []);
        } catch (fallbackError: any) {
          console.error('Fallback query failed:', fallbackError);
          throw new Error('Both streaming and fallback queries failed');
        }
      }
    },
    []
  );

  const resetStreaming = useCallback(() => {
    setStreamingState({
      isStreaming: false,
      currentMessage: '',
      error: null,
    });
  }, []);

  return {
    ...streamingState,
    sendQueryWithStreaming,
    resetStreaming,
  };
}
