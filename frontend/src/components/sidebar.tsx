'use client';

import React, { useState } from 'react';
import {
  MessageSquare,
  Plus,
  Search,
  Settings,
  Menu,
  X,
  LogOut,
  Bot,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { useStore } from '@/lib/store';
import { Thread } from '@/types';
import { cn, formatDate, truncate, getInitials } from '@/lib/utils';

interface SidebarProps {
  onNewThread: () => void;
  onSelectThread: (thread: Thread) => void;
}

export function Sidebar({ onNewThread, onSelectThread }: SidebarProps) {
  const { threads, currentThread, user, isSidebarOpen, toggleSidebar } = useStore();
  const [searchQuery, setSearchQuery] = useState('');

  const filteredThreads = threads.filter((thread) =>
    thread.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <>
      {/* Mobile toggle button */}
      <Button
        variant="ghost"
        size="icon"
        className="fixed top-4 left-4 z-50 lg:hidden"
        onClick={toggleSidebar}
      >
        {isSidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
      </Button>

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 w-80 bg-card border-r transform transition-transform duration-200 ease-in-out lg:translate-x-0 lg:static',
          isSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="p-4 border-b">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
                <Bot className="w-6 h-6 text-primary-foreground" />
              </div>
              <div>
                <h1 className="font-semibold">Thread Platform</h1>
                <p className="text-xs text-muted-foreground">AI-Powered Collaboration</p>
              </div>
            </div>

            <Button className="w-full" onClick={onNewThread}>
              <Plus className="w-4 h-4 mr-2" />
              New Thread
            </Button>
          </div>

          {/* Search */}
          <div className="p-4 border-b">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                placeholder="Search threads..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-9"
              />
            </div>
          </div>

          {/* Thread List */}
          <ScrollArea className="flex-1">
            <div className="p-2">
              {filteredThreads.length === 0 ? (
                <div className="p-4 text-center text-muted-foreground">
                  <MessageSquare className="w-12 h-12 mx-auto mb-2 opacity-50" />
                  <p className="text-sm">No threads found</p>
                  <p className="text-xs mt-1">Create a new thread to get started</p>
                </div>
              ) : (
                filteredThreads.map((thread) => (
                  <ThreadItem
                    key={thread.id}
                    thread={thread}
                    isActive={currentThread?.id === thread.id}
                    onClick={() => onSelectThread(thread)}
                  />
                ))
              )}
            </div>
          </ScrollArea>

          {/* User Section */}
          <div className="p-4 border-t">
            <div className="flex items-center gap-3">
              <Avatar className="h-9 w-9">
                <AvatarFallback>
                  {user ? getInitials(user.display_name) : 'U'}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">
                  {user?.display_name || 'User'}
                </p>
                <p className="text-xs text-muted-foreground truncate">
                  {user?.email || 'user@example.com'}
                </p>
              </div>
              <Button variant="ghost" size="icon" title="Settings">
                <Settings className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </div>
      </aside>

      {/* Backdrop for mobile */}
      {isSidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-30 lg:hidden"
          onClick={toggleSidebar}
        />
      )}
    </>
  );
}

interface ThreadItemProps {
  thread: Thread;
  isActive: boolean;
  onClick: () => void;
}

function ThreadItem({ thread, isActive, onClick }: ThreadItemProps) {
  return (
    <button
      onClick={onClick}
      className={cn(
        'w-full p-3 rounded-lg text-left transition-colors',
        'hover:bg-accent',
        isActive && 'bg-accent'
      )}
    >
      <div className="flex items-start gap-3">
        <div
          className={cn(
            'w-8 h-8 rounded-lg flex items-center justify-center text-sm',
            isActive ? 'bg-primary text-primary-foreground' : 'bg-muted'
          )}
        >
          <MessageSquare className="w-4 h-4" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="font-medium text-sm truncate">{thread.title}</p>
          <p className="text-xs text-muted-foreground mt-0.5">
            {thread.description ? truncate(thread.description, 40) : 'No description'}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {formatDate(thread.updated_at)}
          </p>
        </div>
      </div>
    </button>
  );
}
