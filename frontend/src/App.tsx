import { useCallback, useEffect, useRef, useState } from 'react';
import ChatWindow from './components/ChatWindow';
import ConfigPanel from './components/ConfigPanel';
import Sidebar from './components/Sidebar';
import { checkHealth, createSession, deleteSession, getSessionMessages, getSessions, streamAnalyzeBuild, streamAnalyzeImage, streamQuery } from './services/api';
import type { Message, Session } from './types';

export default function App() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [isTyping, setIsTyping] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [configOpen, setConfigOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [temperature, setTemperature] = useState(0.2);
  const [systemPrompt, setSystemPrompt] = useState('');
  const [serverStatus, setServerStatus] = useState<'online' | 'offline'>('offline');
  const abortRef = useRef<(() => void) | null>(null);

  // Health check polling
  useEffect(() => {
    const check = async () => {
      const healthy = await checkHealth();
      setServerStatus(healthy ? 'online' : 'offline');
    };
    check(); // initial check
    const interval = setInterval(check, 5000); // poll every 5s
    return () => clearInterval(interval);
  }, []);

  const loadSessions = useCallback(async () => {
    try {
      const data = await getSessions();
      const mapped: Session[] = data.map((s) => ({
        id: s.session_id,
        title: s.title || 'Untitled',
        timestamp: new Date(s.updated_at || s.created_at).toLocaleDateString(),
        messages: [],
      }));
      setSessions(mapped);
    } catch {
      // backend may not be running; start with empty state
    }
  }, []);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  const handleSelectSession = useCallback(async (id: string) => {
    setActiveSessionId(id);
    setStreamingContent('');
    setSidebarOpen(false);
    try {
      const data = await getSessionMessages(id);
      const mapped: Message[] = data.flatMap((m, i) => {
        const ts = m.created_at
          ? new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
          : '';
        return [
          { id: `${id}-u-${i}`, role: 'user' as const, content: m.query, timestamp: ts },
          { id: `${id}-a-${i}`, role: 'assistant' as const, content: m.answer, timestamp: ts },
        ];
      });
      setMessages(mapped);
    } catch {
      setMessages([]);
    }
  }, []);

  const handleNewSession = useCallback(async () => {
    setSidebarOpen(false);
    try {
      const data = await createSession();
      const newSession: Session = {
        id: data.session_id,
        title: 'New conversation',
        timestamp: 'Now',
        messages: [],
      };
      setSessions((prev) => [newSession, ...prev]);
      setActiveSessionId(data.session_id);
      setMessages([]);
      setStreamingContent('');
    } catch {
      const id = `local-${Date.now()}`;
      const newSession: Session = { id, title: 'New conversation', timestamp: 'Now', messages: [] };
      setSessions((prev) => [newSession, ...prev]);
      setActiveSessionId(id);
      setMessages([]);
      setStreamingContent('');
    }
  }, []);

  const handleDeleteSession = useCallback(async (id: string) => {
    try {
      await deleteSession(id);
    } catch { /* ignore */ }
    setSessions((prev) => prev.filter((s) => s.id !== id));
    if (activeSessionId === id) {
      setActiveSessionId(null);
      setMessages([]);
    }
  }, [activeSessionId]);

  const handleSendMessage = useCallback(async (content: string) => {
    let sessionId = activeSessionId;

    if (!sessionId) {
      try {
        const data = await createSession();
        sessionId = data.session_id;
        const newSession: Session = { id: sessionId, title: 'New conversation', timestamp: 'Now', messages: [] };
        setSessions((prev) => [newSession, ...prev]);
        setActiveSessionId(sessionId);
      } catch {
        const id = `local-${Date.now()}`;
        sessionId = id;
        const newSession: Session = { id, title: 'New conversation', timestamp: 'Now', messages: [] };
        setSessions((prev) => [newSession, ...prev]);
        setActiveSessionId(id);
      }
    }

    if (abortRef.current) { abortRef.current(); abortRef.current = null; }

    const userMsg: Message = {
      id: `u-${Date.now()}`,
      role: 'user',
      content,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    setMessages((prev) => [...prev, userMsg]);
    setIsTyping(true);
    setStreamingContent('');

    let accumulated = '';

    const abort = streamQuery(
      content,
      sessionId,
      temperature,
      systemPrompt,
      (token) => {
        accumulated += token;
        setStreamingContent(accumulated);
      },
      () => {
        const assistantMsg: Message = {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: accumulated,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        };
        setMessages((prev) => [...prev, assistantMsg]);
        setIsTyping(false);
        setStreamingContent('');
        setSessions((prev) =>
          prev.map((s) =>
            s.id === sessionId && s.title === 'New conversation'
              ? { ...s, title: content.slice(0, 40) }
              : s
          )
        );
      },
      (err) => {
        const errMsg: Message = {
          id: `e-${Date.now()}`,
          role: 'assistant',
          content: `Error: ${err}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        };
        setMessages((prev) => [...prev, errMsg]);
        setIsTyping(false);
        setStreamingContent('');
      }
    );
    abortRef.current = abort;
  }, [activeSessionId, temperature, systemPrompt]);

  const handleSendImage = useCallback(async (file: File, isBuild: boolean, question?: string) => {
    let sessionId = activeSessionId;

    if (!sessionId) {
      try {
        const data = await createSession();
        sessionId = data.session_id;
        const newSession: Session = { id: sessionId, title: 'New conversation', timestamp: 'Now', messages: [] };
        setSessions((prev) => [newSession, ...prev]);
        setActiveSessionId(sessionId);
      } catch {
        const id = `local-${Date.now()}`;
        sessionId = id;
        const newSession: Session = { id, title: 'New conversation', timestamp: 'Now', messages: [] };
        setSessions((prev) => [newSession, ...prev]);
        setActiveSessionId(id);
      }
    }

    if (abortRef.current) { abortRef.current(); abortRef.current = null; }

    const displayContent = question
      ? `[Image: ${file.name}] ${question}`
      : `[Image: ${file.name}]`;

    const userMsg: Message = {
      id: `u-${Date.now()}`,
      role: 'user',
      content: displayContent,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    setMessages((prev) => [...prev, userMsg]);
    setIsTyping(true);
    setStreamingContent('');

    let accumulated = '';
    const streamFn = isBuild ? streamAnalyzeBuild : streamAnalyzeImage;

    const abort = streamFn(
      file,
      sessionId,
      temperature,
      systemPrompt,
      question,
      (token) => {
        accumulated += token;
        setStreamingContent(accumulated);
      },
      () => {
        const assistantMsg: Message = {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: accumulated,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        };
        setMessages((prev) => [...prev, assistantMsg]);
        setIsTyping(false);
        setStreamingContent('');
        setSessions((prev) =>
          prev.map((s) =>
            s.id === sessionId && s.title === 'New conversation'
              ? { ...s, title: (question || file.name).slice(0, 40) }
              : s
          )
        );
      },
      (err) => {
        const errMsg: Message = {
          id: `e-${Date.now()}`,
          role: 'assistant',
          content: `Error: ${err}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        };
        setMessages((prev) => [...prev, errMsg]);
        setIsTyping(false);
        setStreamingContent('');
      }
    );
    abortRef.current = abort;
  }, [activeSessionId, temperature, systemPrompt]);

  const activeSession = sessions.find((s) => s.id === activeSessionId);

  return (
    <div style={{ width: '100%', height: '100vh', display: 'flex', background: 'var(--background)', position: 'relative', overflow: 'hidden' }}>
      {/* Mobile sidebar overlay backdrop */}
      {sidebarOpen && (
        <div
          onClick={() => setSidebarOpen(false)}
          style={{
            position: 'fixed', inset: 0, zIndex: 30,
            background: 'rgba(0,0,0,0.5)',
          }}
        />
      )}

      {/* Sidebar — fixed overlay on mobile/tablet, static on desktop */}
      <div
        style={{
          position: 'fixed',
          top: 0,
          left: sidebarOpen ? 0 : -280,
          height: '100%',
          zIndex: 40,
          transition: 'left 0.25s ease',
        }}
        className="sidebar-mobile"
      >
        <Sidebar
          sessions={sessions}
          activeSessionId={activeSessionId}
          onNewSession={handleNewSession}
          onSelectSession={handleSelectSession}
          onDeleteSession={handleDeleteSession}
          onClose={() => setSidebarOpen(false)}
        />
      </div>

      {/* Static sidebar on desktop (lg+) */}
      <div className="sidebar-desktop">
        <Sidebar
          sessions={sessions}
          activeSessionId={activeSessionId}
          onNewSession={handleNewSession}
          onSelectSession={handleSelectSession}
          onDeleteSession={handleDeleteSession}
          onClose={() => {}}
        />
      </div>

      <ChatWindow
        title={activeSession?.title || 'Select or create a conversation'}
        status={serverStatus === 'offline' ? 'offline' : isTyping ? 'typing' : 'online'}
        messages={messages}
        isTyping={isTyping}
        streamingContent={streamingContent}
        onSendMessage={handleSendMessage}
        onSendImage={handleSendImage}
        onOpenSettings={() => setConfigOpen((v) => !v)}
        onOpenSidebar={() => setSidebarOpen(true)}
      />

      <ConfigPanel
        isOpen={configOpen}
        temperature={temperature}
        systemPrompt={systemPrompt}
        onClose={() => setConfigOpen(false)}
        onSave={(t, sp) => { setTemperature(t); setSystemPrompt(sp); }}
      />

      <style>{`
        .sidebar-desktop { display: flex; }
        .sidebar-mobile  { display: none; }
        @media (max-width: 1023px) {
          .sidebar-desktop { display: none; }
          .sidebar-mobile  { display: flex; }
        }
      `}</style>
    </div>
  );
}
