'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { Sidebar } from '@/components/sidebar';
import { CreateThreadDialog } from '@/components/create-thread-dialog';
import { useStore } from '@/lib/store';
import { api } from '@/lib/api';
import { useToast } from '@/components/ui/toast';
import { Bot, MessageSquare, Users, Sparkles, ArrowRight } from 'lucide-react';
import { Button } from '@/components/ui/button';

export default function ThreadsPage() {
  const router = useRouter();
  const { toast } = useToast();
  const {
    user,
    threads,
    setThreads,
    agents,
    setAgents,
    isAuthenticated,
    isLoading: authLoading,
    checkAuth,
  } = useStore();

  const [isLoading, setIsLoading] = React.useState(true);

  // Check auth on mount
  React.useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  // Redirect if not authenticated
  React.useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push('/login');
    }
  }, [authLoading, isAuthenticated, router]);

  // Load threads and agents
  React.useEffect(() => {
    if (isAuthenticated) {
      loadData();
    }
  }, [isAuthenticated]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [threadsData, agentsData] = await Promise.all([
        api.getThreads(),
        api.getAgents(),
      ]);
      setThreads(threadsData);
      setAgents(agentsData);
    } catch (error) {
      console.error('Failed to load data:', error);
      toast({
        title: 'Error',
        description: 'Failed to load threads',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateThread = async (data: {
    title: string;
    description?: string;
    is_private?: boolean;
  }) => {
    try {
      const thread = await api.createThread(data.title, data.description || '');
      setThreads([thread, ...threads]);
      toast({
        title: 'Thread created',
        description: `"${thread.title}" is ready`,
      });
      router.push(`/threads/${thread.id}`);
    } catch (error) {
      console.error('Failed to create thread:', error);
      toast({
        title: 'Error',
        description: 'Failed to create thread',
        variant: 'destructive',
      });
    }
  };

  const handleSelectThread = (threadId: string) => {
    router.push(`/threads/${threadId}`);
  };

  if (authLoading || !isAuthenticated) {
    return null;
  }

  return (
    <div className="flex h-screen bg-background">
      {/* Sidebar */}
      <Sidebar
        threads={threads}
        selectedThreadId={undefined}
        onSelectThread={handleSelectThread}
        onCreateThread={handleCreateThread}
        user={user}
      />

      {/* Main content - Welcome screen */}
      <main className="flex-1 flex items-center justify-center">
        <div className="max-w-2xl text-center px-8">
          <div className="inline-flex items-center justify-center h-20 w-20 rounded-full bg-primary/10 mb-6">
            <Bot className="h-10 w-10 text-primary" />
          </div>
          
          <h1 className="text-3xl font-bold mb-4">
            Welcome to Shared Thread Platform
          </h1>
          
          <p className="text-lg text-muted-foreground mb-8">
            Collaborate with your team and AI agents in real-time. Create threads, share knowledge, and get intelligent assistance.
          </p>

          {/* Features */}
          <div className="grid grid-cols-3 gap-6 mb-8">
            <div className="p-4 rounded-lg bg-muted/50">
              <MessageSquare className="h-8 w-8 text-primary mx-auto mb-3" />
              <h3 className="font-medium mb-1">Threaded Discussions</h3>
              <p className="text-sm text-muted-foreground">
                Organize conversations into threads for better context
              </p>
            </div>
            <div className="p-4 rounded-lg bg-muted/50">
              <Users className="h-8 w-8 text-primary mx-auto mb-3" />
              <h3 className="font-medium mb-1">Team Collaboration</h3>
              <p className="text-sm text-muted-foreground">
                Work together with your team in shared threads
              </p>
            </div>
            <div className="p-4 rounded-lg bg-muted/50">
              <Sparkles className="h-8 w-8 text-primary mx-auto mb-3" />
              <h3 className="font-medium mb-1">AI Agents</h3>
              <p className="text-sm text-muted-foreground">
                Get help from specialized AI agents for any task
              </p>
            </div>
          </div>

          {/* CTA */}
          <CreateThreadDialog
            onCreateThread={handleCreateThread}
            trigger={
              <Button size="lg" className="gap-2">
                Create your first thread
                <ArrowRight className="h-4 w-4" />
              </Button>
            }
          />

          {threads.length > 0 && (
            <p className="text-sm text-muted-foreground mt-4">
              Or select an existing thread from the sidebar
            </p>
          )}
        </div>
      </main>
    </div>
  );
}
