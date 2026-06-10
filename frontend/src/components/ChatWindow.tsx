import { Image as ImageIcon, Menu, Paperclip, Send, Settings, X } from 'lucide-react';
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
  onSendImage: (file: File, isBuild: boolean, question?: string) => void;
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
  onSendImage,
  onOpenSettings,
  onOpenSidebar,
}: ChatWindowProps) {
  const [input, setInput] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isBuildAnalysis, setIsBuildAnalysis] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleSend = () => {
    if (selectedFile) {
      onSendImage(selectedFile, isBuildAnalysis, input.trim() || undefined);
      setSelectedFile(null);
      setInput('');
      setIsBuildAnalysis(false);
      if (textareaRef.current) textareaRef.current.style.height = 'auto';
    } else if (input.trim()) {
      onSendMessage(input.trim());
      setInput('');
      if (textareaRef.current) textareaRef.current.style.height = 'auto';
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      if (!file.type.startsWith('image/')) {
        alert('Please select an image file (JPEG, PNG, WEBP, GIF)');
        return;
      }
      if (file.size > 5 * 1024 * 1024) {
        alert('Image must be smaller than 5 MB');
        return;
      }
      setSelectedFile(file);
    }
  };

  const handlePaperclipClick = () => {
    fileInputRef.current?.click();
  };

  const clearSelectedFile = () => {
    setSelectedFile(null);
    setIsBuildAnalysis(false);
    if (fileInputRef.current) fileInputRef.current.value = '';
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
            {/* Selected file preview */}
            {selectedFile && (
              <div style={{ marginBottom: 12, display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 10px', background: 'var(--surface)', borderRadius: 6, border: '1px solid var(--border)' }}>
                  <ImageIcon size={16} style={{ color: 'var(--primary)' }} />
                  <span style={{ fontSize: 12, color: 'var(--foreground)', maxWidth: 150, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {selectedFile.name}
                  </span>
                  <button onClick={clearSelectedFile} style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 2, display: 'flex' }}>
                    <X size={14} style={{ color: 'var(--muted-foreground)' }} />
                  </button>
                </div>
                {/* Build analysis toggle */}
                <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer', fontSize: 12, color: 'var(--foreground)' }}>
                  <input
                    type="checkbox"
                    checked={isBuildAnalysis}
                    onChange={(e) => setIsBuildAnalysis(e.target.checked)}
                    style={{ cursor: 'pointer' }}
                  />
                  Build analysis (identifies items + market prices)
                </label>
              </div>
            )}
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={selectedFile ? "Add an optional question about the image..." : "Type your message..."}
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
              <input
                type="file"
                ref={fileInputRef}
                onChange={handleFileSelect}
                accept="image/jpeg,image/png,image/webp,image/gif"
                style={{ display: 'none' }}
              />
              <button
                onClick={handlePaperclipClick}
                disabled={isTyping}
                style={{ background: 'none', border: 'none', cursor: isTyping ? 'not-allowed' : 'pointer', padding: 8, borderRadius: 6 }}
              >
                <Paperclip size={16} style={{ color: selectedFile ? 'var(--primary)' : 'var(--muted-foreground)' }} />
              </button>
              <button
                onClick={handleSend}
                disabled={(!input.trim() && !selectedFile) || isTyping}
                style={{
                  background: (input.trim() || selectedFile) && !isTyping ? 'var(--primary)' : 'var(--surface)',
                  color: (input.trim() || selectedFile) && !isTyping ? 'var(--primary-foreground)' : 'var(--muted-foreground)',
                  border: 'none',
                  borderRadius: 6,
                  padding: '8px 16px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  fontWeight: 600,
                  cursor: (input.trim() || selectedFile) && !isTyping ? 'pointer' : 'not-allowed',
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
