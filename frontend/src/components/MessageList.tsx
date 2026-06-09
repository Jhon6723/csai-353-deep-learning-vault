import { useEffect, useRef } from 'react';
import { Bot, User } from 'lucide-react';
import type { Message } from '../types';

interface MessageListProps {
  messages: Message[];
  isTyping: boolean;
  streamingContent: string;
}

const suggestedPrompts = [
  { icon: '🗺️', title: 'Best farming routes', description: 'Find the most efficient zones' },
  { icon: '⚔️', title: 'PvP strategies', description: 'Master player vs player combat' },
  { icon: '🔨', title: 'Crafting guide', description: 'Learn to create valuable items' },
  { icon: '💰', title: 'Market economy', description: 'Maximize your profits' },
];

export default function MessageList({ messages, isTyping, streamingContent }: MessageListProps) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping, streamingContent]);

  if (messages.length === 0 && !isTyping) {
    return (
      <div className="flex-1 overflow-y-auto flex items-center justify-center" style={{ padding: 24 }}>
        <div style={{ maxWidth: 560, width: '100%', textAlign: 'center' }}>
          <div
            style={{
              width: 64,
              height: 64,
              background: 'rgba(59,111,212,0.2)',
              borderRadius: 8,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 auto 16px',
            }}
          >
            <Bot size={32} style={{ color: 'var(--primary)' }} />
          </div>
          <h2 style={{ fontSize: 22, fontWeight: 600, color: 'var(--foreground)', marginBottom: 8 }}>
            Welcome to Albion AI Assistant!
          </h2>
          <p style={{ color: 'var(--muted-foreground)', marginBottom: 32 }}>
            I'm your specialized Albion Online assistant. Ask me anything about the game.
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            {suggestedPrompts.map((p, i) => (
              <div
                key={i}
                style={{
                  background: 'var(--card)',
                  border: '1px solid var(--border)',
                  borderRadius: 8,
                  padding: 16,
                  textAlign: 'left',
                  cursor: 'default',
                }}
              >
                <div className="flex items-start gap-3">
                  <span style={{ fontSize: 24 }}>{p.icon}</span>
                  <div>
                    <p style={{ fontWeight: 500, color: 'var(--foreground)', marginBottom: 4 }}>{p.title}</p>
                    <p style={{ fontSize: 13, color: 'var(--muted-foreground)' }}>{p.description}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto" style={{ padding: '24px' }}>
      <div style={{ maxWidth: 800, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 24 }}>
        {messages.map((msg) => (
          <div
            key={msg.id}
            style={{ display: 'flex', gap: 12, flexDirection: msg.role === 'user' ? 'row-reverse' : 'row' }}
          >
            <div
              style={{
                width: 32,
                height: 32,
                borderRadius: 6,
                flexShrink: 0,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: msg.role === 'user' ? 'var(--primary)' : 'var(--card)',
                border: msg.role === 'assistant' ? '1px solid var(--border)' : 'none',
              }}
            >
              {msg.role === 'user' ? (
                <User size={16} style={{ color: 'var(--primary-foreground)' }} />
              ) : (
                <Bot size={16} style={{ color: 'var(--foreground)' }} />
              )}
            </div>
            <div
              style={{
                flex: 1,
                maxWidth: '80%',
                display: 'flex',
                flexDirection: 'column',
                alignItems: msg.role === 'user' ? 'flex-end' : 'flex-start',
                gap: 4,
              }}
            >
              <div
                style={{
                  borderRadius: 8,
                  padding: '12px 16px',
                  background:
                    msg.role === 'user' ? 'var(--message-user-bg)' : 'var(--message-assistant-bg)',
                  color: 'var(--foreground)',
                  fontSize: 14,
                  lineHeight: 1.6,
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                }}
              >
                {msg.content}
              </div>
              <span style={{ fontSize: 11, color: 'var(--muted-foreground)', padding: '0 4px' }}>
                {msg.timestamp}
              </span>
            </div>
          </div>
        ))}

        {isTyping && (
          <div style={{ display: 'flex', gap: 12 }}>
            <div
              style={{
                width: 32,
                height: 32,
                borderRadius: 6,
                flexShrink: 0,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: 'var(--card)',
                border: '1px solid var(--border)',
              }}
            >
              <Bot size={16} style={{ color: 'var(--foreground)' }} />
            </div>
            <div
              style={{
                borderRadius: 8,
                padding: '12px 16px',
                background: 'var(--message-assistant-bg)',
                minWidth: 60,
                fontSize: 14,
                lineHeight: 1.6,
                color: 'var(--foreground)',
              }}
            >
              {streamingContent || (
                <span style={{ display: 'flex', gap: 4, alignItems: 'center' }}>
                  {[0, 150, 300].map((delay) => (
                    <span
                      key={delay}
                      style={{
                        width: 8,
                        height: 8,
                        borderRadius: '50%',
                        background: 'var(--primary)',
                        display: 'inline-block',
                        animation: `bounce 1s ${delay}ms infinite`,
                      }}
                    />
                  ))}
                </span>
              )}
            </div>
          </div>
        )}

        <div ref={endRef} />
      </div>

      <style>{`
        @keyframes bounce {
          0%, 100% { transform: translateY(0); opacity: 0.5; }
          50% { transform: translateY(-6px); opacity: 1; }
        }
      `}</style>
    </div>
  );
}
