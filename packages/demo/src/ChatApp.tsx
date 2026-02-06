import React, { useState, useEffect, useRef } from 'react';
import {
    GenerativeUIProvider,
    DynamicComponent,
    WebSocketClient,
    StateManager,
    DefaultComponents
} from '@generative-ui/client';

const API_URL = 'http://localhost:8000';
const WS_URL = 'ws://localhost:8000/ws/demo-session';

export const ChatApp: React.FC = () => {
    const [messages, setMessages] = useState<{ role: 'user' | 'agent', content: string | React.ReactNode }[]>([]);
    const [inputValue, setInputValue] = useState('');
    const [initialized, setInitialized] = useState(false);
    const wsClientRef = useRef<WebSocketClient | null>(null);
    const stateManagerRef = useRef<StateManager | null>(null);

    useEffect(() => {
        // Initialize clients correctly with config objects
        const wsClient = new WebSocketClient({ url: WS_URL });
        const stateManager = new StateManager({ wsClient });

        wsClientRef.current = wsClient;
        stateManagerRef.current = stateManager;

        // Handle initialization state
        wsClient.connect();

        setInitialized(true);

        // Use .on() instead of .subscribe() as per WebSocketClient implementation
        const unsubChat = wsClient.on('CHAT_MESSAGE', (message) => {
            setMessages(prev => [...prev, { role: 'agent', content: message.data.text }]);
        });

        const unsubUI = wsClient.on('UI_INJECTION', (message) => {
            setMessages(prev => [...prev, {
                role: 'agent',
                content: <DynamicComponent instance={message.data.instance} />
            }]);
        });

        return () => {
            unsubChat();
            unsubUI();
            wsClient.disconnect();
        };
    }, []);

    const handleSend = () => {
        if (!inputValue.trim() || !wsClientRef.current) return;

        const text = inputValue;
        setMessages(prev => [...prev, { role: 'user', content: text }]);

        // Send to agent
        wsClientRef.current.send({
            type: 'CHAT_MESSAGE',
            data: { text }
        });

        setInputValue('');
    };

    if (!initialized) {
        return <div className="flex h-screen items-center justify-center">Initializing GenUI...</div>;
    }

    return (
        <GenerativeUIProvider config={{
            apiUrl: API_URL,
            wsClient: wsClientRef.current!,
            stateManager: stateManagerRef.current!
        }}>
            <div className="flex flex-col h-screen bg-gray-50 p-4 max-w-2xl mx-auto">
                <header className="mb-4">
                    <h1 className="text-2xl font-bold text-gray-800">Generative UI Demo</h1>
                    <p className="text-sm text-gray-600">Agent-assisted form filling example</p>
                </header>

                <div className="flex-1 overflow-y-auto mb-4 bg-white rounded-lg shadow-sm p-4 space-y-4">
                    {messages.length === 0 && (
                        <div className="text-center text-gray-400 mt-10 italic">
                            Wait for assistant to connect...
                        </div>
                    )}
                    {messages.map((msg, i) => (
                        <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                            <div className={`max-w-[80%] p-3 rounded-lg ${msg.role === 'user'
                                    ? 'bg-blue-600 text-white rounded-br-none'
                                    : 'bg-gray-100 text-gray-800 rounded-bl-none'
                                }`}>
                                {msg.content}
                            </div>
                        </div>
                    ))}
                </div>

                <div className="flex gap-2">
                    <DefaultComponents.Input
                        value={inputValue}
                        onChange={setInputValue}
                        placeholder="Type a message..."
                        className="flex-1"
                    />
                    <DefaultComponents.Button onClick={handleSend} variant="primary">
                        Send
                    </DefaultComponents.Button>
                </div>
            </div>
        </GenerativeUIProvider>
    );
};
