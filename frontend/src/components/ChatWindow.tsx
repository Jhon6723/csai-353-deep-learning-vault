import { Menu, Paperclip, Send, Settings } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import type { Message } from '../types';
import MessageList from './MessageList';

interface ChatWindowProps {
  title: string;
  status: 'online' | 'typing' | 'offline';
  messages: Message[];
  isTyping: boolean;
  streamingContent: string;
  onSendMessage: (content: string) => void;
  onOpenSettings: () => void;
  onOpenSidebar: () => void;
}

const statusColors: Record<string, string> = {
  online: 'var(--success)',
  typing: 'var(--warning)',
  offline: 'var(--muted-foreground)',
};

const statusLabels: Record<string, string> = {
  online: 'Online',
  typing: 'Typing...',
  offline: 'Offline',
};

export default function ChatWindow({
  title,
  status,
  messages,
  isTyping,
  streamingContent,
  onSendMessage,
  onOpenSettings,
  onOpenSidebar,
}: ChatWindowProps) {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSend = () => {
    if (input.trim()) {
      onSendMessage(input.trim());
      setInput('');
      if (textareaRef.current) textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = textareaRef.current.scrollHeight + 'px';
    }
  }, [input]);

  return (
    <div className="flex-1 flex flex-col h-full" style={{ background: 'var(--background)', minWidth: 0 }}>
      {/* Header */}
      <div
        style={{
          height: 64,
          borderBottom: '1px solid var(--border)',
          padding: '0 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexShrink: 0,
        }}
      >
        <div className="flex items-center gap-3">
          <button
            onClick={onOpenSidebar}
            className="sidebar-toggle"
            style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 6, borderRadius: 6, display: 'none' }}
          >
            <Menu size={20} style={{ color: 'var(--muted-foreground)' }} />
          </button>
          <h2 style={{ fontWeight: 600, color: 'var(--foreground)', fontSize: 15 }}>{title}</h2>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              padding: '4px 12px',
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 6,
            }}
          >
            <span
              style={{
                width: 10,
                height: 10,
                borderRadius: '50%',
                background: statusColors[status],
                display: 'inline-block',
              }}
            />
            <span style={{ fontSize: 12, color: 'var(--foreground)', fontWeight: 500 }}>
              {statusLabels[status]}
            </span>
          </div>
        </div>
        <button
          onClick={onOpenSettings}
          style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 8, borderRadius: 6 }}
        >
          <Settings size={20} style={{ color: 'var(--muted-foreground)' }} />
        </button>
      </div>

      {/* Messages */}
      <MessageList messages={messages} isTyping={isTyping} streamingContent={streamingContent} />

      {/* Input */}
      <div style={{ borderTop: '1px solid var(--border)', padding: 16, flexShrink: 0 }}>
        <div style={{ maxWidth: 800, margin: '0 auto' }}>
          <div
            style={{
              background: 'var(--input-background)',
              border: '1px solid var(--input)',
              borderRadius: 8,
              padding: 12,
            }}
          >
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Type your message..."
              rows={1}
              style={{
                width: '100%',
                resize: 'none',
                background: 'transparent',
                border: 'none',
                outline: 'none',
                color: 'var(--foreground)',
                fontSize: 14,
                lineHeight: 1.5,
                maxHeight: 128,
                fontFamily: 'inherit',
              }}
            />
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 8 }}>
              <button style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 8, borderRadius: 6 }}>
                <Paperclip size={16} style={{ color: 'var(--muted-foreground)' }} />
              </button>
              <button
                onClick={handleSend}
                disabled={!input.trim() || isTyping}
                style={{
                  background: input.trim() && !isTyping ? 'var(--primary)' : 'var(--surface)',
                  color: input.trim() && !isTyping ? 'var(--primary-foreground)' : 'var(--muted-foreground)',
                  border: 'none',
                  borderRadius: 6,
                  padding: '8px 16px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  fontWeight: 600,
                  cursor: input.trim() && !isTyping ? 'pointer' : 'not-allowed',
                  fontSize: 14,
                  transition: 'background 0.2s',
                }}
              >
                Send
                <Send size={14} />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
