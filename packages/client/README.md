# @generative-ui/client

> React SDK for the Generative UI Framework - Enable AI agents to dynamically generate and control UI components in real-time.

[![npm version](https://img.shields.io/npm/v/@generative-ui/client.svg)](https://www.npmjs.com/package/@generative-ui/client)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.3-blue)](https://www.typescriptlang.org/)
[![React](https://img.shields.io/badge/React-18.2-blue)](https://reactjs.org/)

## Features

✨ **AI-Powered UI Generation** - Let AI agents create and modify UI components dynamically  
🔄 **Real-Time Updates** - WebSocket-based synchronization with <100ms latency  
📦 **Component System** - Extensible component registry with custom components  
🎨 **Theme System** - Three-level token hierarchy (component → page → global)  
🔒 **Type-Safe** - Full TypeScript support with strict type checking  
🧪 **Well-Tested** - 100+ test cases with property-based testing  
♿ **Accessible** - WCAG 2.1 AA compliant by default

## Installation

```bash
npm install @generative-ui/client
```

Or with yarn:

```bash
yarn add @generative-ui/client
```

Or with pnpm:

```bash
pnpm add @generative-ui/client
```

## Quick Start

### 1. Wrap your app with GenerativeUIProvider

```tsx
import { GenerativeUIProvider } from '@generative-ui/client';

function App() {
  return (
    <GenerativeUIProvider
      backendUrl="http://localhost:8000"
      autoConnect={true}
    >
      <YourApp />
    </GenerativeUIProvider>
  );
}
```

### 2. Use hooks to interact with the framework

```tsx
import { useGenerativeUI, useDynamicComponent } from '@generative-ui/client';

function MyComponent() {
  const { createComponent, updateState } = useGenerativeUI();
  const component = useDynamicComponent('my-component-id');

  const handleCreate = async () => {
    await createComponent({
      id: 'button-1',
      type: 'button',
      props: {
        label: 'Click me',
        onClick: 'handleClick'
      }
    });
  };

  return (
    <div>
      <button onClick={handleCreate}>Create Dynamic Button</button>
      {component && <DynamicComponent component={component} />}
    </div>
  );
}
```

### 3. Render dynamic components

```tsx
import { DynamicComponent } from '@generative-ui/client';

function ComponentList({ components }) {
  return (
    <div>
      {components.map(component => (
        <DynamicComponent 
          key={component.id} 
          component={component}
          onAction={(action) => console.log('Action:', action)}
        />
      ))}
    </div>
  );
}
```

## API Reference

### Components

#### `<GenerativeUIProvider>`

Root provider component that manages WebSocket connections and global state.

**Props:**
- `backendUrl` (string, required) - URL of the backend server
- `autoConnect` (boolean, default: true) - Auto-connect to WebSocket on mount
- `reconnectAttempts` (number, default: 5) - Max reconnection attempts
- `theme` (Theme, optional) - Custom theme configuration
- `children` (ReactNode) - Child components

```tsx
<GenerativeUIProvider 
  backendUrl="http://localhost:8000"
  autoConnect={true}
  reconnectAttempts={10}
  theme={customTheme}
>
  <App />
</GenerativeUIProvider>
```

#### `<DynamicComponent>`

Renders a component from a JSON schema.

**Props:**
- `component` (ComponentSchema, required) - Component definition
- `onAction` (function, optional) - Action handler callback
- `errorFallback` (ReactNode, optional) - Custom error UI

```tsx
<DynamicComponent 
  component={schema}
  onAction={(action) => handleAction(action)}
  errorFallback={<div>Error loading component</div>}
/>
```

#### `<ThemeProvider>`

Customize the design system with tokens.

**Props:**
- `theme` (Theme, required) - Theme configuration
- `children` (ReactNode) - Child components

```tsx
<ThemeProvider theme={{
  global: { primaryColor: '#007bff', spacing: 8 },
  page: { maxWidth: 1200 },
  component: { button: { borderRadius: 4 } }
}}>
  <App />
</ThemeProvider>
```

### Hooks

#### `useGenerativeUI()`

Access core framework functionality.

**Returns:**
- `createComponent(schema)` - Create a new component
- `updateComponent(id, updates)` - Update existing component
- `deleteComponent(id)` - Remove a component
- `setState(key, value)` - Update application state
- `getState(key)` - Retrieve state value
- `connectionStatus` - WebSocket connection status
- `components` - All registered components
- `state` - Current application state

```tsx
const { 
  createComponent, 
  updateComponent, 
  setState, 
  connectionStatus 
} = useGenerativeUI();

// Create component
await createComponent({
  id: 'form-1',
  type: 'form',
  props: { fields: [...] }
});

// Update state
await setState('user.name', 'John Doe');
```

#### `useDynamicComponent(id: string)`

Get a specific component by ID with real-time updates.

**Returns:** ComponentSchema or undefined

```tsx
const component = useDynamicComponent('button-1');

useEffect(() => {
  console.log('Component updated:', component);
}, [component]);
```

#### `useWebSocket()`

Access WebSocket connection directly.

**Returns:**
- `socket` - WebSocket instance
- `isConnected` - Connection status
- `send(message)` - Send message
- `subscribe(handler)` - Subscribe to messages
- `reconnect()` - Manually reconnect

```tsx
const { socket, isConnected, send } = useWebSocket();

useEffect(() => {
  if (isConnected) {
    send({ type: 'ping' });
  }
}, [isConnected]);
```

#### `useTheme()`

Access and update theme configuration.

**Returns:**
- `theme` - Current theme
- `updateTheme(updates)` - Update theme tokens

```tsx
const { theme, updateTheme } = useTheme();

updateTheme({
  global: { primaryColor: '#ff0000' }
});
```

## Advanced Usage

### Custom Components

Register your own component types:

```tsx
import { ComponentMap } from '@generative-ui/client';

// Register custom component
ComponentMap.register('my-custom-component', MyCustomComponent);

// Use in component schemas
const schema = {
  id: 'custom-1',
  type: 'my-custom-component',
  props: { customProp: 'value' }
};
```

### WebSocket Configuration

```tsx
<GenerativeUIProvider
  backendUrl="wss://api.example.com"
  autoConnect={true}
  reconnectAttempts={10}
  reconnectDelay={1000}
  maxReconnectDelay={30000}
  onConnectionChange={(status) => console.log('Connection:', status)}
>
  <App />
</GenerativeUIProvider>
```

### Error Handling

```tsx
import { ErrorBoundary } from '@generative-ui/client';

<ErrorBoundary 
  fallback={<ErrorFallback />}
  onError={(error, errorInfo) => logError(error, errorInfo)}
>
  <DynamicComponent component={schema} />
</ErrorBoundary>
```

### State Management

```tsx
import { useGenerativeUI } from '@generative-ui/client';

function UserProfile() {
  const { setState, getState } = useGenerativeUI();
  
  // Subscribe to state changes
  useEffect(() => {
    const unsubscribe = subscribeToState('user', (newUser) => {
      console.log('User updated:', newUser);
    });
    
    return unsubscribe;
  }, []);
  
  // Update state
  const updateUser = async () => {
    await setState('user.email', 'new@example.com');
  };
  
  return <div>{/* UI */}</div>;
}
```

## TypeScript Support

Full TypeScript support with strict type checking:

```tsx
import type { 
  ComponentSchema, 
  Theme, 
  StateValue,
  ActionHandler 
} from '@generative-ui/client';

const schema: ComponentSchema = {
  id: 'button-1',
  type: 'button',
  props: {
    label: 'Click me',
    variant: 'primary'
  }
};

const theme: Theme = {
  global: { primaryColor: '#007bff' }
};

const handleAction: ActionHandler = (action) => {
  console.log('Action:', action);
};
```

## Performance

- **State Sync:** <100ms latency
- **Rendering:** 60fps (16ms frame budget)
- **Concurrent Updates:** 1000+ components supported
- **Auto-Virtualization:** For component trees >1000 nodes
- **WebSocket Compression:** Enabled for payloads >1KB

## Browser Support

- Chrome/Edge: Latest 2 versions
- Firefox: Latest 2 versions
- Safari: Latest 2 versions
- iOS Safari: iOS 14+
- Chrome Android: Latest

## Requirements

- **Node.js:** >=18.0.0
- **React:** ^18.0.0
- **TypeScript:** ^5.0.0 (optional but recommended)

## Examples

See the [demo application](../../packages/example-agent-chat) for complete examples including:
- AI-powered chat interface
- Real-time component generation
- State synchronization
- Custom components
- Theme customization

## Related Packages

- **[@generative-ui/server](../server)** - Backend services (Python/FastAPI)
- **Example applications** - Complete demos

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](../../CONTRIBUTING.md) for guidelines.

## License

MIT License - see [LICENSE](./LICENSE) file for details.

## Support

- 📖 [Documentation](https://generative-ui.dev/docs)
- 🐛 [Issue Tracker](https://github.com/user/generative-ui-framework/issues)
- 💬 [Discussions](https://github.com/user/generative-ui-framework/discussions)

## Changelog

See [CHANGELOG.md](./CHANGELOG.md) for version history.

---

**Built with ❤️ by the Generative UI Team**
