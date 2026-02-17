import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(date: string | Date): string {
  const d = new Date(date);
  const now = new Date();
  const diff = now.getTime() - d.getTime();
  
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);
  
  if (minutes < 1) return 'just now';
  if (minutes < 60) return `${minutes}m ago`;
  if (hours < 24) return `${hours}h ago`;
  if (days < 7) return `${days}d ago`;
  
  return d.toLocaleDateString();
}

export function formatTime(date: string | Date): string {
  return new Date(date).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function truncate(str: string, length: number): string {
  if (str.length <= length) return str;
  return str.slice(0, length) + '...';
}

export function getInitials(name: string): string {
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);
}

export function getAgentColor(agentType: string): string {
  const colors: Record<string, string> = {
    assistant: 'bg-blue-500',
    engineer: 'bg-green-500',
    analyzer: 'bg-purple-500',
    researcher: 'bg-orange-500',
  };
  return colors[agentType] || 'bg-gray-500';
}

export function getAgentIcon(agentType: string): string {
  const icons: Record<string, string> = {
    assistant: '🤖',
    engineer: '👨‍💻',
    analyzer: '🔍',
    researcher: '📚',
  };
  return icons[agentType] || '🤖';
}
