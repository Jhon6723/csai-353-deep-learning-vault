import { AlertCircle, Check, X } from 'lucide-react';
import { useState } from 'react';

interface ConfigPanelProps {
  isOpen: boolean;
  temperature: number;
  systemPrompt: string;
  onClose: () => void;
  onSave: (temperature: number, systemPrompt: string) => void;
}

const MAX_PROMPT = 4000;

export default function ConfigPanel({ isOpen, temperature: initTemp, systemPrompt: initPrompt, onClose, onSave }: ConfigPanelProps) {
  const [temperature, setTemperature] = useState(initTemp);
  const [systemPrompt, setSystemPrompt] = useState(initPrompt);
  const [toast, setToast] = useState<'success' | 'error' | null>(null);

  if (!isOpen) return null;

  const handleSave = () => {
    try {
      onSave(temperature, systemPrompt);
      setToast('success');
      setTimeout(() => setToast(null), 3000);
    } catch {
      setToast('error');
      setTimeout(() => setToast(null), 3000);
    }
  };

  const handleRestore = () => {
    setTemperature(0.2);
    setSystemPrompt('');
  };

  const tempLabel =
    temperature <= 0.3 ? 'More precise answers' : temperature <= 0.7 ? 'Balanced' : 'More creative';

  return (
    <>
      <div
        className="config-panel-overlay"
        style={{
          width: 360,
          height: '100%',
          background: 'var(--sidebar)',
          borderLeft: '1px solid var(--border)',
          display: 'flex',
          flexDirection: 'column',
          flexShrink: 0,
        }}
      >
        {/* Header */}
        <div
          style={{
            padding: '0 24px',
            height: 64,
            borderBottom: '1px solid var(--border)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexShrink: 0,
          }}
        >
          <h2 style={{ fontWeight: 600, color: 'var(--foreground)', fontSize: 15 }}>
            Assistant Configuration
          </h2>
          <button
            onClick={onClose}
            style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 4, borderRadius: 4 }}
          >
            <X size={18} style={{ color: 'var(--muted-foreground)' }} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto" style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 24 }}>
          {/* Temperature */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <label style={{ fontSize: 14, fontWeight: 500, color: 'var(--foreground)' }}>
              Temperature
            </label>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <input
                type="range"
                min={0}
                max={1}
                step={0.1}
                value={temperature}
                onChange={(e) => setTemperature(parseFloat(e.target.value))}
                style={{ flex: 1, accentColor: 'var(--primary)' }}
              />
              <input
                type="number"
                min={0}
                max={1}
                step={0.1}
                value={temperature}
                onChange={(e) => {
                  const v = parseFloat(e.target.value);
                  if (!isNaN(v) && v >= 0 && v <= 1) setTemperature(Math.round(v * 10) / 10);
                }}
                style={{
                  width: 60,
                  background: 'var(--input-background)',
                  border: '1px solid var(--input)',
                  borderRadius: 6,
                  padding: '6px 8px',
                  textAlign: 'center',
                  fontSize: 13,
                  color: 'var(--foreground)',
                  outline: 'none',
                }}
              />
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              {['0.0', '0.5', '1.0'].map((v) => (
                <span key={v} style={{ fontSize: 11, color: 'var(--muted-foreground)' }}>{v}</span>
              ))}
            </div>
            <div
              style={{
                background: 'rgba(30,37,53,0.5)',
                border: '1px solid var(--border)',
                borderRadius: 6,
                padding: 12,
              }}
            >
              <p style={{ fontSize: 12, fontWeight: 500, color: 'var(--foreground)', marginBottom: 8 }}>
                Temperature guide:
              </p>
              {[
                { range: '0.0 – 0.3', label: 'More precise answers', active: temperature <= 0.3 },
                { range: '0.4 – 0.7', label: 'Balanced', active: temperature > 0.3 && temperature <= 0.7 },
                { range: '0.8 – 1.0', label: 'More creative', active: temperature > 0.7 },
              ].map((row) => (
                <p
                  key={row.range}
                  style={{
                    fontSize: 12,
                    color: row.active ? 'var(--foreground)' : 'var(--muted-foreground)',
                    fontWeight: row.active ? 600 : 400,
                  }}
                >
                  • {row.range}: {row.label}
                </p>
              ))}
            </div>
            <p style={{ fontSize: 12, color: 'var(--primary)', fontWeight: 500 }}>Current: {tempLabel}</p>
          </div>

          {/* System Prompt */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <label style={{ fontSize: 14, fontWeight: 500, color: 'var(--foreground)' }}>
              System Prompt
            </label>
            <textarea
              value={systemPrompt}
              onChange={(e) => {
                if (e.target.value.length <= MAX_PROMPT) setSystemPrompt(e.target.value);
              }}
              placeholder="Add custom instructions... (e.g., Focus on budget-friendly options under 500k silver)"
              rows={6}
              style={{
                width: '100%',
                background: 'var(--input-background)',
                border: '1px solid var(--input)',
                borderRadius: 6,
                padding: '8px 12px',
                fontSize: 13,
                color: 'var(--foreground)',
                outline: 'none',
                resize: 'none',
                fontFamily: 'inherit',
                lineHeight: 1.5,
              }}
            />
            <div style={{ textAlign: 'right' }}>
              <span style={{ fontSize: 11, color: 'var(--muted-foreground)' }}>
                {systemPrompt.length} / {MAX_PROMPT}
              </span>
            </div>
            <div
              style={{
                background: 'rgba(30,37,53,0.5)',
                border: '1px solid var(--border)',
                borderRadius: 6,
                padding: 12,
              }}
            >
              <p style={{ fontSize: 12, color: 'var(--muted-foreground)', lineHeight: 1.5 }}>
                Your instructions are added to the default prompt, not replacing it. The assistant
                retains its Albion Online expertise.
              </p>
            </div>
          </div>
        </div>

        {/* Actions */}
        <div
          style={{
            padding: 24,
            borderTop: '1px solid var(--border)',
            display: 'flex',
            flexDirection: 'column',
            gap: 12,
            flexShrink: 0,
          }}
        >
          <button
            onClick={handleRestore}
            style={{
              width: '100%',
              background: 'var(--input-background)',
              border: '1px solid var(--input)',
              borderRadius: 6,
              padding: '10px 16px',
              color: 'var(--foreground)',
              cursor: 'pointer',
              fontSize: 14,
            }}
          >
            Restore defaults
          </button>
          <button
            onClick={handleSave}
            style={{
              width: '100%',
              background: 'var(--primary)',
              border: 'none',
              borderRadius: 6,
              padding: '10px 16px',
              color: 'var(--primary-foreground)',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: 14,
            }}
          >
            Save configuration
          </button>
        </div>
      </div>

      {/* Toast */}
      {toast === 'success' && (
        <div
          style={{
            position: 'fixed',
            bottom: 24,
            right: 24,
            zIndex: 50,
            background: 'var(--success)',
            color: '#fff',
            borderRadius: 8,
            padding: '12px 16px',
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            boxShadow: '0 4px 12px rgba(0,0,0,0.3)',
          }}
        >
          <Check size={16} />
          <div>
            <p style={{ fontWeight: 600, marginBottom: 2 }}>Configuration saved</p>
            <p style={{ fontSize: 12, opacity: 0.9 }}>Changes applied successfully</p>
          </div>
        </div>
      )}
      {toast === 'error' && (
        <div
          style={{
            position: 'fixed',
            bottom: 24,
            right: 24,
            zIndex: 50,
            background: 'var(--error)',
            color: '#fff',
            borderRadius: 8,
            padding: '12px 16px',
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            boxShadow: '0 4px 12px rgba(0,0,0,0.3)',
          }}
        >
          <AlertCircle size={16} />
          <div>
            <p style={{ fontWeight: 600, marginBottom: 2 }}>Error saving</p>
            <p style={{ fontSize: 12, opacity: 0.9 }}>Could not save configuration</p>
          </div>
        </div>
      )}
    </>
  );
}
