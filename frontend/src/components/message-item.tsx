'use client';

import React from 'react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/cjs/styles/prism';
import { Copy, Check, MoreVertical, Edit2, Trash2, Reply } from 'lucide-react';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import { Message } from '@/types';
import { cn, formatTime, getInitials, getAgentColor, getAgentIcon } from '@/lib/utils';

interface MessageItemProps {
  message: Message;
  isCurrentUser: boolean;
  onEdit?: (message: Message) => void;
  onDelete?: (message: Message) => void;
  onReply?: (message: Message) => void;
}

export function MessageItem({
  message,
  isCurrentUser,
  onEdit,
  onDelete,
  onReply,
}: MessageItemProps) {
  const [copied, setCopied] = React.useState(false);
  const [showActions, setShowActions] = React.useState(false);

  const isAgent = message.sender_type === 'agent';
  const isSystem = message.sender_type === 'system';

  const handleCopy = async () => {
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (isSystem) {
    return (
      <div className="flex justify-center my-4">
        <div className="bg-muted text-muted-foreground text-xs px-3 py-1.5 rounded-full">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div
      className={cn(
        'group flex gap-3 py-4 px-4 message-enter',
        'hover:bg-muted/50 rounded-lg transition-colors'
      )}
      onMouseEnter={() => setShowActions(true)}
      onMouseLeave={() => setShowActions(false)}
    >
      {/* Avatar */}
      <Avatar className="h-8 w-8 mt-1">
        {isAgent ? (
          <AvatarFallback className={cn(getAgentColor(message.sender_name || 'assistant'))}>
            <span className="text-sm">{getAgentIcon(message.sender_name || 'assistant')}</span>
          </AvatarFallback>
        ) : (
          <>
            <AvatarImage src={message.sender_avatar} />
            <AvatarFallback>
              {getInitials(message.sender_name || 'User')}
            </AvatarFallback>
          </>
        )}
      </Avatar>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <span className="font-semibold text-sm">
            {isAgent
              ? `${message.sender_name || 'Assistant'} Agent`
              : message.sender_name || 'User'}
          </span>
          {isAgent && (
            <span className="text-xs bg-primary/10 text-primary px-1.5 py-0.5 rounded">
              AI
            </span>
          )}
          <span className="text-xs text-muted-foreground">
            {formatTime(message.created_at)}
          </span>
          {message.is_edited && (
            <span className="text-xs text-muted-foreground">(edited)</span>
          )}
        </div>

        {/* Message Content */}
        <div className="prose prose-sm dark:prose-invert max-w-none">
          <ReactMarkdown
            components={{
              code({ node, inline, className, children, ...props }: any) {
                const match = /language-(\w+)/.exec(className || '');
                const code = String(children).replace(/\n$/, '');

                if (!inline && match) {
                  return (
                    <div className="relative group/code my-2">
                      <div className="absolute right-2 top-2 opacity-0 group-hover/code:opacity-100 transition-opacity">
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-7 w-7 bg-background/80"
                          onClick={() => navigator.clipboard.writeText(code)}
                        >
                          <Copy className="h-3 w-3" />
                        </Button>
                      </div>
                      <SyntaxHighlighter
                        style={oneDark}
                        language={match[1]}
                        PreTag="div"
                        className="rounded-md !my-0"
                        {...props}
                      >
                        {code}
                      </SyntaxHighlighter>
                    </div>
                  );
                }
                return (
                  <code className="bg-muted px-1.5 py-0.5 rounded text-sm" {...props}>
                    {children}
                  </code>
                );
              },
              p({ children }) {
                return <p className="mb-2 last:mb-0">{children}</p>;
              },
              ul({ children }) {
                return <ul className="list-disc pl-4 mb-2">{children}</ul>;
              },
              ol({ children }) {
                return <ol className="list-decimal pl-4 mb-2">{children}</ol>;
              },
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>

        {/* Artifacts */}
        {message.artifacts && message.artifacts.length > 0 && (
          <div className="mt-3 space-y-2">
            {message.artifacts.map((artifact) => (
              <div
                key={artifact.id}
                className="border rounded-lg overflow-hidden"
              >
                <div className="bg-muted px-3 py-2 text-xs font-medium flex items-center justify-between">
                  <span>
                    {artifact.title || `${artifact.artifact_type} artifact`}
                    {artifact.language && (
                      <span className="text-muted-foreground ml-2">
                        ({artifact.language})
                      </span>
                    )}
                  </span>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 px-2"
                    onClick={() => navigator.clipboard.writeText(artifact.content)}
                  >
                    <Copy className="h-3 w-3 mr-1" />
                    Copy
                  </Button>
                </div>
                <SyntaxHighlighter
                  style={oneDark}
                  language={artifact.language || 'text'}
                  className="!my-0 text-sm"
                >
                  {artifact.content}
                </SyntaxHighlighter>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Actions */}
      {showActions && !isSystem && (
        <div className="flex items-start gap-1">
          <Button
            variant="ghost"
            size="icon"
            className="h-7 w-7"
            onClick={handleCopy}
            title="Copy message"
          >
            {copied ? (
              <Check className="h-3.5 w-3.5 text-green-500" />
            ) : (
              <Copy className="h-3.5 w-3.5" />
            )}
          </Button>
          {onReply && (
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7"
              onClick={() => onReply(message)}
              title="Reply"
            >
              <Reply className="h-3.5 w-3.5" />
            </Button>
          )}
          {isCurrentUser && (
            <>
              {onEdit && (
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-7 w-7"
                  onClick={() => onEdit(message)}
                  title="Edit"
                >
                  <Edit2 className="h-3.5 w-3.5" />
                </Button>
              )}
              {onDelete && (
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-7 w-7 text-destructive"
                  onClick={() => onDelete(message)}
                  title="Delete"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}

export function TypingIndicator({ agentName }: { agentName?: string }) {
  return (
    <div className="flex gap-3 py-4 px-4">
      <Avatar className="h-8 w-8">
        <AvatarFallback className={getAgentColor(agentName || 'assistant')}>
          <span className="text-sm">{getAgentIcon(agentName || 'assistant')}</span>
        </AvatarFallback>
      </Avatar>
      <div className="flex items-center gap-1 px-3 py-2 bg-muted rounded-lg">
        <div className="w-2 h-2 bg-muted-foreground rounded-full typing-dot" />
        <div className="w-2 h-2 bg-muted-foreground rounded-full typing-dot" />
        <div className="w-2 h-2 bg-muted-foreground rounded-full typing-dot" />
      </div>
    </div>
  );
}

export function StreamingMessage({ content, agentName }: { content: string; agentName?: string }) {
  return (
    <div className="flex gap-3 py-4 px-4 bg-muted/30 rounded-lg">
      <Avatar className="h-8 w-8 mt-1">
        <AvatarFallback className={getAgentColor(agentName || 'assistant')}>
          <span className="text-sm">{getAgentIcon(agentName || 'assistant')}</span>
        </AvatarFallback>
      </Avatar>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <span className="font-semibold text-sm">
            {agentName || 'Assistant'} Agent
          </span>
          <span className="text-xs bg-primary/10 text-primary px-1.5 py-0.5 rounded">
            AI
          </span>
          <span className="text-xs text-muted-foreground animate-pulse">
            Generating...
          </span>
        </div>
        <div className="prose prose-sm dark:prose-invert max-w-none">
          <ReactMarkdown>{content || '...'}</ReactMarkdown>
        </div>
      </div>
    </div>
  );
}
