import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
    GenerativeUIProvider,
    useChat,
    ControlIndicator,
    WebSocketClient,
} from '@generative-ui/client';

// ============================================================
// Configuration
// ============================================================
const API_URL = 'http://localhost:8000';
const WS_URL = 'ws://localhost:8000/ws';

// ============================================================
// Inline Styles (zero external deps)
// ============================================================
const S: Record<string, React.CSSProperties> = {
    layout: {
        display: 'flex',
        height: '100vh',
        background: '#0a0a0f',
        color: '#e2e2e8',
        fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    },
    chatPanel: {
        width: '55%',
        display: 'flex',
        flexDirection: 'column',
        borderRight: '1px solid #1a1a28',
    },
    previewPanel: {
        width: '45%',
        display: 'flex',
        flexDirection: 'column',
        background: '#08080c',
    },
    header: {
        padding: '14px 22px',
        borderBottom: '1px solid #1a1a28',
        display: 'flex',
        alignItems: 'center',
        gap: 12,
    },
    avatar: {
        width: 34,
        height: 34,
        borderRadius: '50%',
        background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: 16,
        flexShrink: 0,
    },
    messagesArea: {
        flex: 1,
        overflowY: 'auto',
        padding: '18px 22px',
    },
    inputArea: {
        padding: '14px 22px',
        borderTop: '1px solid #1a1a28',
    },
    inputRow: {
        display: 'flex',
        gap: 8,
        background: '#111118',
        borderRadius: 12,
        border: '1px solid #1e1e2e',
        padding: 5,
    },
    textarea: {
        flex: 1,
        background: 'transparent',
        border: 'none',
        outline: 'none',
        color: '#e2e2e8',
        fontSize: 14,
        padding: '8px 12px',
        resize: 'none',
        fontFamily: 'inherit',
        minHeight: 40,
    },
    sendBtn: {
        padding: '8px 18px',
        borderRadius: 10,
        border: 'none',
        background: '#6366f1',
        color: '#fff',
        fontWeight: 600,
        fontSize: 14,
        cursor: 'pointer',
        transition: 'all 0.15s',
    } as React.CSSProperties,
    sendBtnDisabled: {
        padding: '8px 18px',
        borderRadius: 10,
        border: 'none',
        background: '#1a1a28',
        color: '#444',
        fontWeight: 600,
        fontSize: 14,
        cursor: 'default',
        transition: 'all 0.15s',
    } as React.CSSProperties,
    bubbleUser: { display: 'flex', justifyContent: 'flex-end', marginBottom: 10 } as React.CSSProperties,
    bubbleAgent: { display: 'flex', justifyContent: 'flex-start', marginBottom: 10 } as React.CSSProperties,
    bubbleInnerUser: {
        maxWidth: '82%',
        padding: '9px 15px',
        borderRadius: '16px 16px 4px 16px',
        background: '#6366f1',
        fontSize: 14,
        lineHeight: 1.55,
        whiteSpace: 'pre-wrap',
        wordBreak: 'break-word',
    } as React.CSSProperties,
    bubbleInnerAgent: {
        maxWidth: '82%',
        padding: '9px 15px',
        borderRadius: '16px 16px 16px 4px',
        background: '#14141e',
        fontSize: 14,
        lineHeight: 1.55,
        whiteSpace: 'pre-wrap',
        wordBreak: 'break-word',
    } as React.CSSProperties,
    toolBadge: {
        marginTop: 8,
        padding: '5px 9px',
        borderRadius: 6,
        background: 'rgba(52, 211, 153, 0.08)',
        border: '1px solid rgba(52, 211, 153, 0.2)',
        fontSize: 12,
        color: '#34d399',
    },
    empty: {
        textAlign: 'center',
        padding: '50px 20px',
        color: '#444',
    },
    chip: {
        display: 'block',
        width: '100%',
        padding: '9px 16px',
        borderRadius: 10,
        border: '1px solid #1e1e2e',
        background: '#111118',
        color: '#888',
        fontSize: 13,
        cursor: 'pointer',
        textAlign: 'left',
        fontFamily: 'inherit',
    },
    previewArea: {
        flex: 1,
        overflowY: 'auto',
        padding: 18,
    },
    compCard: {
        padding: 18,
        borderRadius: 12,
        background: '#0f0f16',
        border: '1px solid #1e1e2e',
        marginBottom: 14,
    },
    compLabel: {
        fontSize: 11,
        color: '#555',
        marginBottom: 10,
        textTransform: 'uppercase',
        letterSpacing: 0.5,
    },
    errorBox: {
        padding: '7px 14px',
        borderRadius: 8,
        background: 'rgba(239, 68, 68, 0.08)',
        border: '1px solid rgba(239, 68, 68, 0.2)',
        color: '#ef4444',
        fontSize: 13,
        marginBottom: 10,
    },
    dot: { width: 7, height: 7, borderRadius: '50%', background: '#34d399' } as React.CSSProperties,
    dotAmber: { width: 7, height: 7, borderRadius: '50%', background: '#f59e0b' } as React.CSSProperties,
    // Generated component inline styles (what NIM would produce)
    genButton: {
        padding: '10px 24px',
        borderRadius: 8,
        border: 'none',
        background: '#6366f1',
        color: '#fff',
        fontWeight: 600,
        fontSize: 14,
        cursor: 'pointer',
    },
    genInput: {
        padding: '10px 14px',
        borderRadius: 8,
        border: '1px solid #1e1e2e',
        background: '#14141e',
        color: '#e2e2e8',
        fontSize: 14,
        width: '100%',
        outline: 'none',
        fontFamily: 'inherit',
    },
    genText: {
        fontSize: 16,
        lineHeight: 1.6,
        color: '#e2e2e8',
    },
    genCard: {
        padding: 20,
        borderRadius: 12,
        background: '#14141e',
        border: '1px solid #1e1e2e',
    },
    genForm: {
        display: 'flex',
        flexDirection: 'column',
        gap: 12,
    },
    genCheckbox: {
        display: 'flex',
        alignItems: 'center',
        gap: 8,
        fontSize: 14,
    },
    genSelect: {
        padding: '10px 14px',
        borderRadius: 8,
        border: '1px solid #1e1e2e',
        background: '#14141e',
        color: '#e2e2e8',
        fontSize: 14,
        outline: 'none',
    },
};

// ============================================================
// Render a generated component from the NIM tool call args
// ============================================================
const RenderGenerated: React.FC<{ name: string; args: any }> = ({ name, args }) => {
    const type = args?.type || args?.component_type || '';
    const props = args?.props || {};
    const label = props?.label || props?.text || props?.placeholder || '';

    switch (type.toLowerCase()) {
        case 'button':
            return <button style={S.genButton}>{label || 'Click me'}</button>;
        case 'input':
            return (
                <input
                    type={props?.inputType || 'text'}
                    placeholder={label || 'Enter text...'}
                    style={S.genInput}
                    readOnly
                />
            );
        case 'text':
            return <div style={S.genText}>{label || 'Generated text'}</div>;
        case 'card':
            return (
                <div style={S.genCard}>
                    <div style={{ fontWeight: 600, marginBottom: 6 }}>
                        {props?.title || 'Card Title'}
                    </div>
                    <div style={{ fontSize: 13, color: '#888' }}>
                        {props?.description || 'Card content goes here.'}
                    </div>
                </div>
            );
        case 'form':
            return (
                <div style={S.genForm}>
                    {props?.fields?.map((f: any, i: number) => (
                        <div key={i}>
                            <label style={{ fontSize: 12, color: '#666', marginBottom: 4, display: 'block' }}>
                                {f.label}
                            </label>
                            <input
                                type={f.type || 'text'}
                                placeholder={f.placeholder}
                                style={S.genInput}
                                readOnly
                            />
                        </div>
                    )) || (
                        <>
                            <input placeholder="Email" style={S.genInput} readOnly />
                            <input placeholder="Password" type="password" style={S.genInput} readOnly />
                            <button style={S.genButton}>Submit</button>
                        </>
                    )}
                </div>
            );
        case 'checkbox':
            return (
                <label style={S.genCheckbox}>
                    <input type="checkbox" readOnly />
                    {label || 'Checkbox label'}
                </label>
            );
        case 'select':
            return (
                <select style={S.genSelect}>
                    <option value="">Select...</option>
                    {props?.options?.map((opt: string, i: number) => (
                        <option key={i} value={opt}>{opt}</option>
                    )) || (
                        <>
                            <option>Option 1</option>
                            <option>Option 2</option>
                            <option>Option 3</option>
                        </>
                    )}
                </select>
            );
        case 'container':
            return (
                <div style={{ padding: 16, background: '#0f0f16', borderRadius: 10, border: '1px dashed #333' }}>
                    {label || 'Container'}
                </div>
            );
        default:
            return (
                <div style={{ padding: 16, borderRadius: 10, border: '1px solid #1e1e2e', background: '#111' }}>
                    <div style={{ fontSize: 12, color: '#666', marginBottom: 6 }}>{type || 'component'}</div>
                    <pre style={{ fontSize: 11, color: '#555', margin: 0, overflow: 'auto' }}>
                        {JSON.stringify(args, null, 2)}
                    </pre>
                </div>
            );
    }
};

// ============================================================
// ChatBubble
// ============================================================
const ChatBubble: React.FC<{ role: 'user' | 'assistant'; content: string; toolCalls?: any[] }> = ({
    role, content, toolCalls,
}) => {
    const isUser = role === 'user';
    return (
        <div style={isUser ? S.bubbleUser : S.bubbleAgent}>
            <div style={isUser ? S.bubbleInnerUser : S.bubbleInnerAgent}>
                {content}
                {toolCalls && toolCalls.length > 0 && (
                    <div style={S.toolBadge}>
                        {toolCalls.map((tc: any, i: number) => (
                            <div key={i}>
                                {tc.name} {tc.result ? '✓' : '⏳'}
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
};

// ============================================================
// Chat Interface (inner component)
// ============================================================
const ChatInterface: React.FC = () => {
    const sessionId = useRef(`demo-${Date.now().toString(36)}`).current;
    const { messages, isGenerating, error, sendMessage } = useChat({ sessionId, baseUrl: API_URL }) as any;
    const [inputValue, setInputValue] = useState('');
    const endRef = useRef<HTMLDivElement>(null);

    useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

    const handleSend = useCallback(async () => {
        if (!inputValue.trim() || isGenerating) return;
        await sendMessage(inputValue.trim());
        setInputValue('');
    }, [inputValue, isGenerating, sendMessage]);

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
    };

    const suggestions = [
        'Create a login form with email and password fields',
        'Make a button that says Submit',
        'Build a user profile card with avatar and bio',
        'Create a text heading that says Welcome to our App',
    ];

    // Collect all tool calls for preview
    const toolCalls = messages.filter((m: any) => m.toolCalls).flatMap((m: any) => m.toolCalls!);

    return (
        <div style={S.layout}>
            {/* ---- Chat ---- */}
            <div style={S.chatPanel}>
                <div style={S.header}>
                    <div style={S.avatar}>✦</div>
                    <div>
                        <div style={{ fontWeight: 600, fontSize: 14 }}>AI UI Agent</div>
                        <div style={{ fontSize: 11, color: '#444' }}>
                            {isGenerating ? 'Thinking...' : 'Ready'}
                        </div>
                    </div>
                    <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 6 }}>
                        <div style={isGenerating ? S.dotAmber : S.dot} />
                        <span style={{ fontSize: 11, color: '#444' }}>{isGenerating ? 'Working' : 'Online'}</span>
                    </div>
                </div>

                <div style={S.messagesArea}>
                    {messages.length === 0 && (
                        <div style={S.empty}>
                            <div style={{ fontSize: 44, marginBottom: 14 }}>✦</div>
                            <div style={{ fontSize: 17, fontWeight: 500, marginBottom: 6, color: '#ccc' }}>
                                Generative UI Agent
                            </div>
                            <div style={{ fontSize: 13, marginBottom: 24 }}>
                                Describe any UI component and I'll generate it.
                            </div>
                            <div style={{ maxWidth: 340, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 7 }}>
                                {suggestions.map((p: string) => (
                                    <button key={p} onClick={() => { sendMessage(p); setInputValue(''); }} style={S.chip}>
                                        {p}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}
                    {messages.map((m: any, i: number) => (
                        <ChatBubble key={i} role={m.role} content={m.content} toolCalls={m.toolCalls} />
                    ))}
                    {isGenerating && (
                        <div style={S.bubbleAgent}>
                            <div style={S.bubbleInnerAgent}>
                                <span style={{ opacity: 0.4 }}>● ● ●</span>
                            </div>
                        </div>
                    )}
                    {error && <div style={S.errorBox}>{error}</div>}
                    <div ref={endRef} />
                </div>

                <div style={S.inputArea}>
                    <div style={S.inputRow}>
                        <textarea
                            value={inputValue}
                            onChange={e => setInputValue(e.target.value)}
                            onKeyDown={handleKeyDown}
                            placeholder="Describe the UI you want..."
                            rows={1}
                            style={S.textarea}
                        />
                        <button onClick={handleSend} disabled={isGenerating || !inputValue.trim()}
                            style={isGenerating || !inputValue.trim() ? S.sendBtnDisabled : S.sendBtn}>
                            Send →
                        </button>
                    </div>
                </div>
            </div>

            {/* ---- Preview ---- */}
            <div style={S.previewPanel}>
                <div style={S.header}>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>Live Preview</div>
                    <div style={{ marginLeft: 'auto', fontSize: 11, color: '#444' }}>
                        {toolCalls.length} action{toolCalls.length !== 1 ? 's' : ''}
                    </div>
                </div>
                <div style={S.previewArea}>
                    {toolCalls.length === 0 ? (
                        <div style={{ ...S.empty, paddingTop: 80 }}>
                            <div style={{ fontSize: 44, marginBottom: 14, opacity: 0.2 }}>◇</div>
                            <div style={{ fontSize: 13 }}>Generated components appear here</div>
                        </div>
                    ) : (
                        toolCalls.map((tc: any, i: number) => (
                            <div key={i} style={S.compCard}>
                                <div style={S.compLabel}>
                                    {tc.name} · {tc.arguments?.type || tc.arguments?.component_type || tc.name}
                                </div>
                                <RenderGenerated name={tc.name} args={tc.arguments} />
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* ---- Human Interlude ---- */}
            <ControlIndicator />
        </div>
    );
};

// ============================================================
// App with Providers
// ============================================================
export const App: React.FC = () => {
    const [ws, setWs] = useState<any>(null);

    useEffect(() => {
        const client = new WebSocketClient({
            url: WS_URL,
            reconnect: true,
            reconnectInterval: 1000,
            reconnectMaxInterval: 30000,
        });
        client.connect();
        setWs(client);
        return () => client.disconnect();
    }, []);

    if (!ws) {
        return <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#0a0a0f', color: '#444' }}>
            Connecting to server...
        </div>;
    }

    return (
        <GenerativeUIProvider wsClient={ws}>
            <ChatInterface />
        </GenerativeUIProvider>
    );
};
