import { Edit2, MoreVertical, Plus, Search, Trash2, X } from 'lucide-react';
import { useState } from 'react';
import type { Session } from '../types';

interface SidebarProps {
  sessions: Session[];
  activeSessionId: string | null;
  onNewSession: () => void;
  onSelectSession: (id: string) => void;
  onDeleteSession: (id: string) => void;
  onClose: () => void;
}

export default function Sidebar({
  sessions,
  activeSessionId,
  onNewSession,
  onSelectSession,
  onDeleteSession,
  onClose,
}: SidebarProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [activeMenu, setActiveMenu] = useState<string | null>(null);

  const filtered = sessions.filter((s) =>
    s.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div
      style={{ width: 280, background: 'var(--sidebar)', borderRight: '1px solid var(--border)' }}
      className="h-full flex flex-col flex-shrink-0"
    >
      <div style={{ padding: '16px', borderBottom: '1px solid var(--border)' }}>
        <div className="flex items-center gap-3 mb-4" style={{ marginTop: 12, justifyContent: 'space-between' }}>
          <div className="flex items-center gap-3">
            <div
              style={{ background: 'var(--primary)', borderRadius: 6 }}
              className="w-9 h-9 flex items-center justify-center flex-shrink-0"
            >
              <span style={{ color: 'var(--primary-foreground)', fontWeight: 700 }}>AA</span>
            </div>
            <h1 style={{ color: 'var(--foreground)', fontWeight: 600, fontSize: 15 }}>
              Albion AI Assistant
            </h1>
          </div>
          <button
            onClick={onClose}
            className="sidebar-close-btn"
            style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 6, borderRadius: 6, display: 'none' }}
          >
            <X size={18} style={{ color: 'var(--muted-foreground)' }} />
          </button>
        </div>
        <button
          onClick={onNewSession}
          className="w-full flex items-center justify-center gap-2 transition-colors"
          style={{ marginTop: 20,
            background: 'var(--primary)',
            color: 'var(--primary-foreground)',
            border: 'none',
            borderRadius: 6,
            padding: '10px 16px',
            fontWeight: 600,
            cursor: 'pointer',
            fontSize: 14,
          }}
          onMouseOver={(e) =>
            ((e.currentTarget as HTMLButtonElement).style.background = 'var(--primary-hover)')
          }
          onMouseOut={(e) =>
            ((e.currentTarget as HTMLButtonElement).style.background = 'var(--primary)')
          }
        >
          <Plus size={16} />
          New conversation
        </button>
      </div>

      <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--border)' }}>
        <div className="relative">
          <Search
            size={16}
            style={{
              position: 'absolute',
              left: 10,
              top: '50%',
              transform: 'translateY(-50%)',
              color: 'var(--muted-foreground)',
            }}
          />
          <input
            type="text"
            placeholder="Search conversations..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{
              width: '100%',
              background: 'var(--input-background)',
              border: '1px solid var(--input)',
              borderRadius: 6,
              padding: '8px 12px 8px 34px',
              fontSize: 13,
              color: 'var(--foreground)',
              outline: 'none',
            }}
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto" style={{ padding: '8px' }}>
        {filtered.length === 0 ? (
          <p style={{ color: 'var(--muted-foreground)', fontSize: 13, textAlign: 'center', padding: 16 }}>
            {searchQuery ? 'No conversations found' : 'No conversations yet'}
          </p>
        ) : (
          filtered.map((session) => (
            <div
              key={session.id}
              className="relative group"
              style={{
                borderRadius: 6,
                padding: '10px 12px',
                marginBottom: 4,
                cursor: 'pointer',
                background: activeSessionId === session.id ? 'var(--accent)' : 'transparent',
              }}
              onClick={() => onSelectSession(session.id)}
              onMouseOver={(e) => {
                if (activeSessionId !== session.id)
                  (e.currentTarget as HTMLDivElement).style.background = 'rgba(30,58,110,0.5)';
              }}
              onMouseOut={(e) => {
                if (activeSessionId !== session.id)
                  (e.currentTarget as HTMLDivElement).style.background = 'transparent';
              }}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <p
                    style={{
                      fontSize: 14,
                      fontWeight: 500,
                      color: 'var(--foreground)',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      marginBottom: 2,
                    }}
                  >
                    {session.title}
                  </p>
                  <p style={{ fontSize: 12, color: 'var(--muted-foreground)' }}>{session.timestamp}</p>
                </div>
                <div className="relative">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setActiveMenu(activeMenu === session.id ? null : session.id);
                    }}
                    style={{
                      opacity: 0,
                      background: 'none',
                      border: 'none',
                      cursor: 'pointer',
                      padding: 4,
                      borderRadius: 4,
                      color: 'var(--muted-foreground)',
                    }}
                    className="group-hover:opacity-100 transition-opacity"
                  >
                    <MoreVertical size={16} />
                  </button>
                  {activeMenu === session.id && (
                    <>
                      <div className="fixed inset-0 z-10" onClick={() => setActiveMenu(null)} />
                      <div
                        style={{
                          position: 'absolute',
                          right: 0,
                          top: 28,
                          zIndex: 20,
                          width: 160,
                          background: 'var(--popover)',
                          border: '1px solid var(--border)',
                          borderRadius: 6,
                          boxShadow: '0 4px 12px rgba(0,0,0,0.3)',
                          padding: '4px 0',
                        }}
                      >
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onDeleteSession(session.id);
                            setActiveMenu(null);
                          }}
                          style={{
                            width: '100%',
                            background: 'none',
                            border: 'none',
                            padding: '8px 12px',
                            fontSize: 13,
                            textAlign: 'left',
                            cursor: 'pointer',
                            color: 'var(--error)',
                            display: 'flex',
                            alignItems: 'center',
                            gap: 8,
                          }}
                        >
                          <Trash2 size={14} />
                          Delete
                        </button>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setActiveMenu(null);
                          }}
                          style={{
                            width: '100%',
                            background: 'none',
                            border: 'none',
                            padding: '8px 12px',
                            fontSize: 13,
                            textAlign: 'left',
                            cursor: 'pointer',
                            color: 'var(--foreground)',
                            display: 'flex',
                            alignItems: 'center',
                            gap: 8,
                          }}
                        >
                          <Edit2 size={14} />
                          Rename
                        </button>
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
