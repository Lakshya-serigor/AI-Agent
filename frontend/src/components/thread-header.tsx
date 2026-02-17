'use client';

import React from 'react';
import {
  Settings,
  Users,
  MoreVertical,
  Search,
  Bell,
  Pin,
  Archive,
  Trash2,
  Edit2,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Thread, ThreadMember } from '@/types';
import { cn, getInitials, formatDate } from '@/lib/utils';

interface ThreadHeaderProps {
  thread: Thread;
  members: ThreadMember[];
  onUpdateThread?: (updates: Partial<Thread>) => void;
  onAddMember?: (email: string) => void;
  onRemoveMember?: (userId: string) => void;
  onDeleteThread?: () => void;
  onArchiveThread?: () => void;
  onTogglePin?: () => void;
}

export function ThreadHeader({
  thread,
  members,
  onUpdateThread,
  onAddMember,
  onRemoveMember,
  onDeleteThread,
  onArchiveThread,
  onTogglePin,
}: ThreadHeaderProps) {
  const [showMembers, setShowMembers] = React.useState(false);
  const [showSettings, setShowSettings] = React.useState(false);
  const [showMenu, setShowMenu] = React.useState(false);
  const [editingTitle, setEditingTitle] = React.useState(false);
  const [title, setTitle] = React.useState(thread.title);
  const [newMemberEmail, setNewMemberEmail] = React.useState('');

  const handleTitleSave = () => {
    if (title.trim() && title !== thread.title) {
      onUpdateThread?.({ title: title.trim() });
    }
    setEditingTitle(false);
  };

  const handleAddMember = (e: React.FormEvent) => {
    e.preventDefault();
    if (newMemberEmail.trim()) {
      onAddMember?.(newMemberEmail.trim());
      setNewMemberEmail('');
    }
  };

  return (
    <div className="flex items-center justify-between px-4 py-3 border-b bg-background">
      {/* Left: Thread info */}
      <div className="flex items-center gap-3 min-w-0">
        {editingTitle ? (
          <div className="flex items-center gap-2">
            <Input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              onBlur={handleTitleSave}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleTitleSave();
                if (e.key === 'Escape') {
                  setTitle(thread.title);
                  setEditingTitle(false);
                }
              }}
              className="h-8 w-64"
              autoFocus
            />
          </div>
        ) : (
          <div className="flex items-center gap-2 min-w-0">
            <h1 className="font-semibold truncate">{thread.title}</h1>
            {thread.is_pinned && (
              <Pin className="h-3.5 w-3.5 text-primary flex-shrink-0" />
            )}
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6 flex-shrink-0"
              onClick={() => setEditingTitle(true)}
            >
              <Edit2 className="h-3 w-3" />
            </Button>
          </div>
        )}

        {/* Member avatars */}
        <div className="flex items-center -space-x-2">
          {members.slice(0, 4).map((member) => (
            <Avatar key={member.user_id} className="h-7 w-7 border-2 border-background">
              <AvatarImage src={member.avatar} />
              <AvatarFallback className="text-xs">
                {getInitials(member.username || 'U')}
              </AvatarFallback>
            </Avatar>
          ))}
          {members.length > 4 && (
            <div className="h-7 w-7 rounded-full bg-muted flex items-center justify-center text-xs font-medium border-2 border-background">
              +{members.length - 4}
            </div>
          )}
        </div>
      </div>

      {/* Right: Actions */}
      <div className="flex items-center gap-1">
        {/* Members dialog */}
        <Dialog open={showMembers} onOpenChange={setShowMembers}>
          <DialogTrigger asChild>
            <Button variant="ghost" size="icon" className="h-8 w-8" title="Members">
              <Users className="h-4 w-4" />
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-md">
            <DialogHeader>
              <DialogTitle>Thread Members</DialogTitle>
              <DialogDescription>
                {members.length} member{members.length !== 1 ? 's' : ''} in this thread
              </DialogDescription>
            </DialogHeader>

            {/* Add member form */}
            <form onSubmit={handleAddMember} className="flex gap-2">
              <Input
                placeholder="Enter email to invite..."
                value={newMemberEmail}
                onChange={(e) => setNewMemberEmail(e.target.value)}
                className="flex-1"
              />
              <Button type="submit" disabled={!newMemberEmail.trim()}>
                Add
              </Button>
            </form>

            {/* Member list */}
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {members.map((member) => (
                <div
                  key={member.user_id}
                  className="flex items-center justify-between p-2 rounded hover:bg-muted"
                >
                  <div className="flex items-center gap-3">
                    <Avatar className="h-8 w-8">
                      <AvatarImage src={member.avatar} />
                      <AvatarFallback>
                        {getInitials(member.username || 'U')}
                      </AvatarFallback>
                    </Avatar>
                    <div>
                      <div className="text-sm font-medium">{member.username}</div>
                      <div className="text-xs text-muted-foreground capitalize">
                        {member.role}
                      </div>
                    </div>
                  </div>
                  {member.role !== 'owner' && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => onRemoveMember?.(member.user_id)}
                      className="text-destructive hover:text-destructive"
                    >
                      Remove
                    </Button>
                  )}
                </div>
              ))}
            </div>
          </DialogContent>
        </Dialog>

        {/* Search in thread */}
        <Button variant="ghost" size="icon" className="h-8 w-8" title="Search in thread">
          <Search className="h-4 w-4" />
        </Button>

        {/* Notifications */}
        <Button variant="ghost" size="icon" className="h-8 w-8" title="Notifications">
          <Bell className="h-4 w-4" />
        </Button>

        {/* More menu */}
        <div className="relative">
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            onClick={() => setShowMenu(!showMenu)}
          >
            <MoreVertical className="h-4 w-4" />
          </Button>

          {showMenu && (
            <div className="absolute right-0 top-full mt-1 w-48 bg-popover border rounded-lg shadow-lg z-50">
              <div className="py-1">
                <button
                  className="w-full flex items-center gap-2 px-3 py-2 text-sm hover:bg-accent"
                  onClick={() => {
                    onTogglePin?.();
                    setShowMenu(false);
                  }}
                >
                  <Pin className="h-4 w-4" />
                  {thread.is_pinned ? 'Unpin thread' : 'Pin thread'}
                </button>
                <button
                  className="w-full flex items-center gap-2 px-3 py-2 text-sm hover:bg-accent"
                  onClick={() => {
                    onArchiveThread?.();
                    setShowMenu(false);
                  }}
                >
                  <Archive className="h-4 w-4" />
                  Archive thread
                </button>
                <div className="border-t my-1" />
                <button
                  className="w-full flex items-center gap-2 px-3 py-2 text-sm text-destructive hover:bg-accent"
                  onClick={() => {
                    onDeleteThread?.();
                    setShowMenu(false);
                  }}
                >
                  <Trash2 className="h-4 w-4" />
                  Delete thread
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
