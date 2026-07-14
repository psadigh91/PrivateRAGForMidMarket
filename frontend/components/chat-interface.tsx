"use client";

import { useState, useRef, useEffect } from 'react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Card } from './ui/card';
import type { Message, MessageSource } from '@/types';

interface ChatInterfaceProps {
  messages: Message[];
  onSendMessage: (message: string) => Promise<any>;
  isLoading?: boolean;
  streamingMessage?: string;
}

export function ChatInterface({
  messages,
  onSendMessage,
  isLoading,
  streamingMessage,
}: ChatInterfaceProps) {
  const [input, setInput] = useState('');
  const [sources, setSources] = useState<MessageSource[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingMessage]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const messageText = input;
    setInput('');

    try {
      const response = await onSendMessage(messageText);
      if (response?.sources) {
        setSources(response.sources);
      }
    } catch (error) {
      console.error('Failed to send message:', error);
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && !streamingMessage && (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <svg
              className="w-16 h-16 text-slate-300 mb-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
              />
            </svg>
            <p className="text-lg font-medium text-slate-900">Start a conversation</p>
            <p className="text-sm text-slate-500 mt-1">
              Ask questions about your documents
            </p>
          </div>
        )}

        {messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}

        {streamingMessage && (
          <div className="flex justify-start">
            <Card className="max-w-[80%] p-4 bg-white">
              <div className="flex items-start space-x-3">
                <div className="bg-purple-100 rounded-full p-2">
                  <svg
                    className="w-5 h-5 text-purple-600"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                    />
                  </svg>
                </div>
                <div className="flex-1">
                  <p className="text-sm font-medium text-slate-900 mb-1">Assistant</p>
                  <div className="text-sm text-slate-700 whitespace-pre-wrap">
                    {streamingMessage}
                    <span className="inline-block w-2 h-4 ml-1 bg-purple-600 animate-pulse"></span>
                  </div>
                </div>
              </div>
            </Card>
          </div>
        )}

        {isLoading && !streamingMessage && (
          <div className="flex justify-start">
            <Card className="p-4 bg-white">
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-purple-600 rounded-full animate-bounce"></div>
                <div className="w-2 h-2 bg-purple-600 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                <div className="w-2 h-2 bg-purple-600 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
              </div>
            </Card>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Sources */}
      {sources.length > 0 && (
        <div className="border-t border-slate-200 p-4 bg-slate-50">
          <p className="text-sm font-medium text-slate-700 mb-2">Sources:</p>
          <div className="space-y-2">
            {sources.map((source, index) => (
              <Card key={index} className="p-3 bg-white">
                <div className="text-xs text-slate-600">
                  <span className="font-medium">Document {index + 1}</span>
                  {source.page_number && ` • Page ${source.page_number}`}
                  {source.score && ` • Score: ${(source.score * 100).toFixed(1)}%`}
                </div>
                <p className="text-sm text-slate-700 mt-1 line-clamp-2">{source.text}</p>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="border-t border-slate-200 p-4 bg-white">
        <form onSubmit={handleSubmit} className="flex space-x-2">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about your documents..."
            disabled={isLoading}
            className="flex-1"
          />
          <Button type="submit" disabled={isLoading || !input.trim()}>
            {isLoading ? 'Sending...' : 'Send'}
          </Button>
        </form>
      </div>
    </div>
  );
}

function ChatMessage({ message }: { message: Message }) {
  const isUser = message.role === 'user';

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <Card className={`max-w-[80%] p-4 ${isUser ? 'bg-purple-600 text-white' : 'bg-white'}`}>
        <div className="flex items-start space-x-3">
          {!isUser && (
            <div className="bg-purple-100 rounded-full p-2">
              <svg
                className="w-5 h-5 text-purple-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                />
              </svg>
            </div>
          )}
          <div className="flex-1">
            <p className={`text-sm font-medium mb-1 ${isUser ? 'text-white' : 'text-slate-900'}`}>
              {isUser ? 'You' : 'Assistant'}
            </p>
            <div className={`text-sm whitespace-pre-wrap ${isUser ? 'text-white' : 'text-slate-700'}`}>
              {message.content}
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}
