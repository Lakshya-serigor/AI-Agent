'use client';

import React from 'react';
import { Send, Paperclip, Smile, AtSign, Hash, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { AgentSelector } from '@/components/agent-selector';
import { Agent } from '@/types';
import { cn } from '@/lib/utils';

interface MessageInputProps {
  onSend: (content: string, agentId?: string) => void;
  agents: Agent[];
  isLoading?: boolean;
  placeholder?: string;
  disabled?: boolean;
  replyTo?: { id: string; content: string; senderName: string } | null;
  onCancelReply?: () => void;
}

export function MessageInput({
  onSend,
  agents,
  isLoading = false,
  placeholder = 'Type a message...',
  disabled = false,
  replyTo,
  onCancelReply,
}: MessageInputProps) {
  const [content, setContent] = React.useState('');
  const [selectedAgent, setSelectedAgent] = React.useState<string | null>(null);
  const [showAgentSelector, setShowAgentSelector] = React.useState(false);
  const textareaRef = React.useRef<HTMLTextAreaElement>(null);

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!content.trim() || isLoading) return;

    onSend(content.trim(), selectedAgent || undefined);
    setContent('');
    setSelectedAgent(null);
    textareaRef.current?.focus();
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }

    // Show agent selector with @ mention
    if (e.key === '@') {
      setShowAgentSelector(true);
    }
  };

  const handleAgentSelect = (agentId: string) => {
    setSelectedAgent(agentId);
    setShowAgentSelector(false);
    textareaRef.current?.focus();
  };

  const handleContentChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setContent(e.target.value);
    
    // Auto-resize textarea
    const textarea = e.target;
    textarea.style.height = 'auto';
    textarea.style.height = `${Math.min(textarea.scrollHeight, 200)}px`;
  };

  const selectedAgentData = agents.find((a) => a.id === selectedAgent);

  return (
    <div className="border-t bg-background">
      {/* Reply indicator */}
      {replyTo && (
        <div className="flex items-center gap-2 px-4 py-2 bg-muted/50 border-b">
          <div className="flex-1 text-sm">
            <span className="text-muted-foreground">Replying to </span>
            <span className="font-medium">{replyTo.senderName}</span>
            <span className="text-muted-foreground">: </span>
            <span className="text-muted-foreground truncate">
              {replyTo.content.slice(0, 50)}
              {replyTo.content.length > 50 ? '...' : ''}
            </span>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={onCancelReply}
            className="h-6 px-2"
          >
            Cancel
          </Button>
        </div>
      )}

      {/* Selected agent indicator */}
      {selectedAgentData && (
        <div className="flex items-center gap-2 px-4 py-2 bg-primary/5 border-b">
          <AtSign className="h-4 w-4 text-primary" />
          <span className="text-sm">
            Sending to <strong>{selectedAgentData.name}</strong> agent
          </span>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setSelectedAgent(null)}
            className="h-6 px-2 ml-auto"
          >
            Remove
          </Button>
        </div>
      )}

      {/* Agent selector dropdown */}
      {showAgentSelector && (
        <div className="relative">
          <AgentSelector
            agents={agents}
            onSelect={handleAgentSelect}
            onClose={() => setShowAgentSelector(false)}
          />
        </div>
      )}

      {/* Input area */}
      <form onSubmit={handleSubmit} className="p-4">
        <div className="flex items-end gap-2">
          <div className="flex-1 relative">
            <Textarea
              ref={textareaRef}
              value={content}
              onChange={handleContentChange}
              onKeyDown={handleKeyDown}
              placeholder={placeholder}
              disabled={disabled || isLoading}
              className={cn(
                'min-h-[44px] max-h-[200px] resize-none pr-24',
                'focus:ring-2 focus:ring-primary/20'
              )}
              rows={1}
            />
            
            {/* Input actions */}
            <div className="absolute right-2 bottom-2 flex items-center gap-1">
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="h-7 w-7"
                title="Add emoji"
              >
                <Smile className="h-4 w-4 text-muted-foreground" />
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="h-7 w-7"
                onClick={() => setShowAgentSelector(!showAgentSelector)}
                title="Mention agent"
              >
                <AtSign className="h-4 w-4 text-muted-foreground" />
              </Button>
            </div>
          </div>

          <Button
            type="submit"
            disabled={!content.trim() || disabled || isLoading}
            className="h-[44px] px-4"
          >
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </div>

        {/* Helper text */}
        <div className="flex items-center justify-between mt-2 text-xs text-muted-foreground">
          <div className="flex items-center gap-3">
            <span>
              Press <kbd className="px-1 py-0.5 bg-muted rounded">Enter</kbd> to send
            </span>
            <span>
              <kbd className="px-1 py-0.5 bg-muted rounded">Shift + Enter</kbd> for new line
            </span>
          </div>
          <div className="flex items-center gap-3">
            <span>
              <kbd className="px-1 py-0.5 bg-muted rounded">@</kbd> to mention an agent
            </span>
          </div>
        </div>
      </form>
    </div>
  );
}
