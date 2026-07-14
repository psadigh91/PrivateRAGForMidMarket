"use client";

import { useState } from 'react';
import { useChat, useConversation } from '@/hooks/use-chat';
import { useChatStreaming } from '@/hooks/use-chat-streaming';
import { useWorkspaceContext } from '@/contexts/workspace-context';
import { ChatInterface } from '@/components/chat-interface';
import { Card, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export default function ChatPage() {
  const { currentWorkspaceId, currentWorkspace } = useWorkspaceContext();
  const [conversationId] = useState<string | null>(null);
  const { conversation, messages: existingMessages } = useConversation(conversationId);
  const { sendQueryStream, isStreaming, streamingMessage } = useChat(currentWorkspaceId, conversationId);
  const { sendQueryWithStreaming, isStreaming: isStreamingSSE, currentMessage } = useChatStreaming();
  const [messages, setMessages] = useState<any[]>([]);

  const handleSendMessage = async (message: string) => {
    if (!currentWorkspaceId) return;

    // Add user message
    const userMessage = { id: Date.now().toString(), role: 'user', content: message };
    setMessages((prev) => [...prev, userMessage]);

    // Try SSE streaming first, fall back to simulated streaming
    try {
      await sendQueryWithStreaming(message, currentWorkspaceId, (answer, sources) => {
        const assistantMessage = {
          id: (Date.now() + 1).toString(),
          role: 'assistant',
          content: answer,
        };
        setMessages((prev) => [...prev, assistantMessage]);
        return { answer, sources };
      });
    } catch (error) {
      console.error('SSE streaming failed, falling back:', error);
      // Fallback to simulated streaming
      const response = await sendQueryStream(message);
      if (response) {
        const assistantMessage = {
          id: (Date.now() + 1).toString(),
          role: 'assistant',
          content: response.answer,
        };
        setMessages((prev) => [...prev, assistantMessage]);
        return response;
      }
    }
  };

  if (!currentWorkspaceId) {
    return (
      <div className="flex items-center justify-center h-full">
        <Card className="max-w-md">
          <CardHeader>
            <CardTitle>No Workspace Selected</CardTitle>
            <CardDescription>
              Please select or create a workspace to start chatting.
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  const activeStreamingMessage = isStreamingSSE ? currentMessage : (isStreaming ? streamingMessage : '');
  const allMessages = conversationId ? existingMessages : messages;

  return (
    <div className="h-[calc(100vh-8rem)]">
      <div className="bg-white rounded-lg shadow-sm border border-slate-200 h-full flex flex-col">
        {/* Header */}
        <div className="border-b border-slate-200 p-4">
          <h1 className="text-xl font-bold text-slate-900">
            {conversation?.title || 'New Conversation'}
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            {currentWorkspace?.name || 'Ask questions about your documents'}
          </p>
        </div>

        {/* Chat Interface */}
        <div className="flex-1 overflow-hidden">
          <ChatInterface
            messages={allMessages}
            onSendMessage={handleSendMessage}
            isLoading={isStreaming || isStreamingSSE}
            streamingMessage={activeStreamingMessage}
          />
        </div>
      </div>
    </div>
  );
}
