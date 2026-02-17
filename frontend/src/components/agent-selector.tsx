'use client';

import React from 'react';
import { Bot, Brain, Search, Code, FileText, Sparkles, X } from 'lucide-react';
import { Agent } from '@/types';
import { cn, getAgentColor, getAgentIcon } from '@/lib/utils';

interface AgentSelectorProps {
  agents: Agent[];
  onSelect: (agentId: string) => void;
  onClose: () => void;
}

const agentIcons: Record<string, React.ReactNode> = {
  assistant: <Bot className="h-4 w-4" />,
  researcher: <Search className="h-4 w-4" />,
  coder: <Code className="h-4 w-4" />,
  writer: <FileText className="h-4 w-4" />,
  analyst: <Brain className="h-4 w-4" />,
  default: <Sparkles className="h-4 w-4" />,
};

export function AgentSelector({ agents, onSelect, onClose }: AgentSelectorProps) {
  const [search, setSearch] = React.useState('');
  const [selectedIndex, setSelectedIndex] = React.useState(0);
  const containerRef = React.useRef<HTMLDivElement>(null);
  const inputRef = React.useRef<HTMLInputElement>(null);

  const filteredAgents = agents.filter(
    (agent) =>
      agent.name.toLowerCase().includes(search.toLowerCase()) ||
      agent.description?.toLowerCase().includes(search.toLowerCase())
  );

  React.useEffect(() => {
    inputRef.current?.focus();
  }, []);

  React.useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        onClose();
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [onClose]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        setSelectedIndex((prev) =>
          prev < filteredAgents.length - 1 ? prev + 1 : prev
        );
        break;
      case 'ArrowUp':
        e.preventDefault();
        setSelectedIndex((prev) => (prev > 0 ? prev - 1 : prev));
        break;
      case 'Enter':
        e.preventDefault();
        if (filteredAgents[selectedIndex]) {
          onSelect(filteredAgents[selectedIndex].id);
        }
        break;
      case 'Escape':
        onClose();
        break;
    }
  };

  return (
    <div
      ref={containerRef}
      className="absolute bottom-full left-0 right-0 mb-2 mx-4 bg-popover border rounded-lg shadow-lg overflow-hidden z-50"
      onKeyDown={handleKeyDown}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2 border-b bg-muted/50">
        <span className="text-sm font-medium">Select an Agent</span>
        <Button
          variant="ghost"
          size="icon"
          className="h-6 w-6"
          onClick={onClose}
        >
          <X className="h-4 w-4" />
        </Button>
      </div>

      {/* Search */}
      <div className="p-2 border-b">
        <input
          ref={inputRef}
          type="text"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setSelectedIndex(0);
          }}
          placeholder="Search agents..."
          className="w-full px-3 py-1.5 text-sm bg-background border rounded focus:outline-none focus:ring-2 focus:ring-primary/20"
        />
      </div>

      {/* Agent list */}
      <div className="max-h-64 overflow-y-auto">
        {filteredAgents.length === 0 ? (
          <div className="px-3 py-8 text-center text-muted-foreground text-sm">
            No agents found
          </div>
        ) : (
          filteredAgents.map((agent, index) => (
            <button
              key={agent.id}
              onClick={() => onSelect(agent.id)}
              className={cn(
                'w-full flex items-start gap-3 px-3 py-2 text-left transition-colors',
                'hover:bg-accent',
                index === selectedIndex && 'bg-accent'
              )}
            >
              <div
                className={cn(
                  'flex items-center justify-center h-8 w-8 rounded-full text-white',
                  getAgentColor(agent.agent_type || 'default')
                )}
              >
                {agentIcons[agent.agent_type || 'default'] || agentIcons.default}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-medium text-sm">{agent.name}</span>
                  {agent.is_active && (
                    <span className="text-xs bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400 px-1.5 py-0.5 rounded">
                      Active
                    </span>
                  )}
                </div>
                {agent.description && (
                  <p className="text-xs text-muted-foreground truncate mt-0.5">
                    {agent.description}
                  </p>
                )}
                {agent.capabilities && agent.capabilities.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-1">
                    {agent.capabilities.slice(0, 3).map((cap) => (
                      <span
                        key={cap}
                        className="text-[10px] bg-muted px-1.5 py-0.5 rounded"
                      >
                        {cap}
                      </span>
                    ))}
                    {agent.capabilities.length > 3 && (
                      <span className="text-[10px] text-muted-foreground">
                        +{agent.capabilities.length - 3} more
                      </span>
                    )}
                  </div>
                )}
              </div>
            </button>
          ))
        )}
      </div>

      {/* Footer hint */}
      <div className="px-3 py-1.5 border-t bg-muted/50 text-xs text-muted-foreground flex items-center gap-4">
        <span>
          <kbd className="px-1 py-0.5 bg-background rounded">↑↓</kbd> Navigate
        </span>
        <span>
          <kbd className="px-1 py-0.5 bg-background rounded">Enter</kbd> Select
        </span>
        <span>
          <kbd className="px-1 py-0.5 bg-background rounded">Esc</kbd> Cancel
        </span>
      </div>
    </div>
  );
}

// Simple button component for this file
function Button({
  children,
  className,
  variant = 'default',
  size = 'default',
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'default' | 'ghost';
  size?: 'default' | 'icon';
}) {
  return (
    <button
      className={cn(
        'inline-flex items-center justify-center rounded transition-colors',
        variant === 'ghost' && 'hover:bg-accent',
        size === 'icon' && 'h-8 w-8',
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}
