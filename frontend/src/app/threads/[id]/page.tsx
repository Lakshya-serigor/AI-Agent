'use client';

import React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Sidebar } from '@/components/sidebar';
import { ThreadHeader } from '@/components/thread-header';
import { MessageList } from '@/components/message-list';
import { MessageInput } from '@/components/message-input';
import { useStore } from '@/lib/store';
import { api } from '@/lib/api';
import { useToast } from '@/components/ui/toast';
import { Message, Thread, ThreadMember } from '@/types';
import { Loader2 } from 'lucide-react';

export default function ThreadPage() {
  const params = useParams();
  const router = useRouter();
  const { toast } = useToast();
  const threadId = params.id as string;

  const {
    user,
    threads,
    setThreads,
    messages,
    setMessages,
    addMessage,
    agents,
    setAgents,
    streaming,
    setStreaming,
    isAuthenticated,
    isLoading: authLoading,
    checkAuth,
  } = useStore();

  const [currentThread, setCurrentThread] = React.useState<Thread | null>(null);
  const [members, setMembers] = React.useState<ThreadMember[]>([]);
  const [isLoading, setIsLoading] = React.useState(true);
  const [isSending, setIsSending] = React.useState(false);
  const [replyTo, setReplyTo] = React.useState<{
    id: string;
    content: string;
    senderName: string;
  } | null>(null);

  // Check auth
  React.useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  // Redirect if not auth
  React.useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push('/login');
    }
  }, [authLoading, isAuthenticated, router]);

  // Load thread data
  React.useEffect(() => {
    if (isAuthenticated && threadId) {
      loadThreadData();
    }
  }, [isAuthenticated, threadId]);

  const loadThreadData = async () => {
    setIsLoading(true);
    try {
      const [threadData, messagesData, membersData, threadsData, agentsData] =
        await Promise.all([
          api.getThread(threadId),
          api.getMessages(threadId),
          api.getThreadMembers(threadId),
          threads.length === 0 ? api.getThreads() : Promise.resolve(threads),
          agents.length === 0 ? api.getAgents() : Promise.resolve(agents),
        ]);

      setCurrentThread(threadData);
      setMessages(messagesData);
      setMembers(membersData);
      
      if (threads.length === 0) {
        setThreads(threadsData);
      }
      if (agents.length === 0) {
        setAgents(agentsData);
      }
    } catch (error) {
      console.error('Failed to load thread:', error);
      toast({
        title: 'Error',
        description: 'Failed to load thread',
        variant: 'destructive',
      });
      router.push('/threads');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = async (content: string, agentId?: string) => {
    if (!currentThread || !user) return;

    setIsSending(true);

    try {
      // Create the user message first
      const userMessage = await api.createMessage(threadId, content);
      addMessage(userMessage);

      // If an agent is selected, invoke it
      if (agentId) {
        setStreaming({
          isStreaming: true,
          threadId,
          agentId,
          content: '',
        });

        try {
          // Use streaming endpoint
          await api.streamAgent(
            agentId,
            content,
            threadId,
            (chunk) => {
              setStreaming({
                isStreaming: true,
                threadId,
                agentId,
                content: streaming.content + chunk,
              });
            }
          );

          // Reload messages to get the agent's response
          const updatedMessages = await api.getMessages(threadId);
          setMessages(updatedMessages);
        } catch (error) {
          console.error('Agent streaming error:', error);
          toast({
            title: 'Agent Error',
            description: 'Failed to get agent response',
            variant: 'destructive',
          });
        } finally {
          setStreaming({
            isStreaming: false,
            threadId: null,
            agentId: null,
            content: '',
          });
        }
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      toast({
        title: 'Error',
        description: 'Failed to send message',
        variant: 'destructive',
      });
    } finally {
      setIsSending(false);
    }
  };

  const handleEditMessage = async (message: Message) => {
    // TODO: Implement edit message dialog
    console.log('Edit message:', message);
  };

  const handleDeleteMessage = async (message: Message) => {
    try {
      await api.deleteMessage(threadId, message.id);
      setMessages(messages.filter((m) => m.id !== message.id));
      toast({
        title: 'Message deleted',
      });
    } catch (error) {
      console.error('Failed to delete message:', error);
      toast({
        title: 'Error',
        description: 'Failed to delete message',
        variant: 'destructive',
      });
    }
  };

  const handleReplyMessage = (message: Message) => {
    setReplyTo({
      id: message.id,
      content: message.content,
      senderName: message.sender_name || 'User',
    });
  };

  const handleCreateThread = async (data: { title: string; description?: string }) => {
    try {
      const thread = await api.createThread(data.title, data.description || '');
      setThreads([thread, ...threads]);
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

  const handleUpdateThread = async (updates: Partial<Thread>) => {
    if (!currentThread) return;
    try {
      const updated = await api.updateThread(threadId, updates);
      setCurrentThread(updated);
      setThreads(threads.map((t) => (t.id === threadId ? updated : t)));
    } catch (error) {
      console.error('Failed to update thread:', error);
      toast({
        title: 'Error',
        description: 'Failed to update thread',
        variant: 'destructive',
      });
    }
  };

  const handleDeleteThread = async () => {
    try {
      await api.deleteThread(threadId);
      setThreads(threads.filter((t) => t.id !== threadId));
      router.push('/threads');
      toast({
        title: 'Thread deleted',
      });
    } catch (error) {
      console.error('Failed to delete thread:', error);
      toast({
        title: 'Error',
        description: 'Failed to delete thread',
        variant: 'destructive',
      });
    }
  };

  if (authLoading || !isAuthenticated) {
    return null;
  }

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!currentThread) {
    return null;
  }

  return (
    <div className="flex h-screen bg-background">
      {/* Sidebar */}
      <Sidebar
        threads={threads}
        selectedThreadId={threadId}
        onSelectThread={(id) => router.push(`/threads/${id}`)}
        onCreateThread={handleCreateThread}
        user={user}
      />

      {/* Main content */}
      <main className="flex-1 flex flex-col">
        {/* Thread header */}
        <ThreadHeader
          thread={currentThread}
          members={members}
          onUpdateThread={handleUpdateThread}
          onDeleteThread={handleDeleteThread}
          onTogglePin={() =>
            handleUpdateThread({ is_pinned: !currentThread.is_pinned })
          }
        />

        {/* Messages */}
        <MessageList
          messages={messages}
          currentUserId={user?.id}
          onEditMessage={handleEditMessage}
          onDeleteMessage={handleDeleteMessage}
          onReplyMessage={handleReplyMessage}
        />

        {/* Input */}
        <MessageInput
          onSend={handleSendMessage}
          agents={agents}
          isLoading={isSending || streaming.isStreaming}
          replyTo={replyTo}
          onCancelReply={() => setReplyTo(null)}
        />
      </main>
    </div>
  );
}
