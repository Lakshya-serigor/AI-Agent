'use client';

import React from 'react';
import { ScrollArea } from '@/components/ui/scroll-area';
import { MessageItem, TypingIndicator, StreamingMessage } from '@/components/message-item';
import { Message } from '@/types';
import { useStore } from '@/lib/store';

interface MessageListProps {
  messages: Message[];
  currentUserId?: string;
  onEditMessage?: (message: Message) => void;
  onDeleteMessage?: (message: Message) => void;
  onReplyMessage?: (message: Message) => void;
}

export function MessageList({
  messages,
  currentUserId,
  onEditMessage,
  onDeleteMessage,
  onReplyMessage,
}: MessageListProps) {
  const scrollRef = React.useRef<HTMLDivElement>(null);
  const { streaming } = useStore();

  // Auto-scroll to bottom on new messages
  React.useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, streaming.content]);

  if (messages.length === 0 && !streaming.isStreaming) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center text-muted-foreground">
          <div className="text-6xl mb-4">💬</div>
          <h3 className="text-lg font-medium mb-2">No messages yet</h3>
          <p className="text-sm">
            Start the conversation by typing a message below.
          </p>
        </div>
      </div>
    );
  }

  return (
    <ScrollArea className="flex-1" ref={scrollRef}>
      <div className="max-w-4xl mx-auto py-4">
        {messages.map((message, index) => (
          <MessageItem
            key={message.id}
            message={message}
            isCurrentUser={message.sender_id === currentUserId}
            onEdit={onEditMessage}
            onDelete={onDeleteMessage}
            onReply={onReplyMessage}
          />
        ))}

        {/* Streaming response */}
        {streaming.isStreaming && streaming.content && (
          <StreamingMessage
            content={streaming.content}
            agentName={streaming.agentId}
          />
        )}

        {/* Typing indicator when waiting for response */}
        {streaming.isStreaming && !streaming.content && (
          <TypingIndicator agentName={streaming.agentId} />
        )}
      </div>
    </ScrollArea>
  );
}
