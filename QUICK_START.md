# Quick Start Guide - Agent Chat Example

## Installation

```bash
cd packages/example-agent-chat
npm install
```

## Run the Demo

```bash
# Start development server
npm run dev

# Open browser to http://localhost:3001
```

## Use in Your Project

### 1. Basic Chat

```tsx
import { AgentChat } from '@generative-ui/example-agent-chat';

function App() {
  return (
    <AgentChat
      sessionId="my-session"
      onFormSubmit={(formId, values) => {
        console.log('Form submitted:', formId, values);
      }}
    />
  );
}
```

### 2. Show a Form

```tsx
import { useAgentChat } from '@generative-ui/example-agent-chat';

function MyChat() {
  const { showForm } = useAgentChat('session-1');

  const handleShowContactForm = () => {
    showForm({
      id: 'contact',
      title: 'Contact Us',
      fields: [
        {
          id: 'name',
          type: 'text',
          label: 'Your Name',
          required: true,
        },
        {
          id: 'email',
          type: 'email',
          label: 'Email',
          required: true,
        },
        {
          id: 'message',
          type: 'textarea',
          label: 'Message',
          required: true,
        },
      ],
    });
  };

  return <button onClick={handleShowContactForm}>Contact Us</button>;
}
```

### 3. Handle Messages

```tsx
const { session, sendMessage, addMessage } = useAgentChat('session-1');

// Send user message
sendMessage('Hello!');

// Add agent response
addMessage({
  role: 'agent',
  content: 'Hi! How can I help you today?',
});

// Add system notification
addMessage({
  role: 'system',
  content: 'Agent joined the chat',
});

// Display all messages
{session.messages.map((msg) => (
  <Message key={msg.id} message={msg} />
))}
```

## Test Your Changes

```bash
# Run tests
npm test

# Run tests with coverage
npm run test:coverage

# Run tests in UI mode
npm run test:ui
```

## Build for Production

```bash
# Build package
npm run build

# Output: dist/index.js (ES) and dist/index.cjs (CommonJS)
```

## Common Form Scenarios

### Registration Form

```typescript
const registrationForm = {
  id: 'register',
  title: 'Create Account',
  fields: [
    {
      id: 'username',
      type: 'text',
      label: 'Username',
      required: true,
      validation: { minLength: 3, maxLength: 20 },
    },
    {
      id: 'email',
      type: 'email',
      label: 'Email',
      required: true,
    },
    {
      id: 'age',
      type: 'number',
      label: 'Age',
      validation: { min: 18 },
    },
    {
      id: 'terms',
      type: 'checkbox',
      label: 'I agree to terms and conditions',
      required: true,
    },
  ],
};
```

### Survey Form

```typescript
const surveyForm = {
  id: 'survey',
  title: 'Quick Survey',
  fields: [
    {
      id: 'rating',
      type: 'select',
      label: 'How satisfied are you?',
      options: [
        { label: 'Very Satisfied', value: '5' },
        { label: 'Satisfied', value: '4' },
        { label: 'Neutral', value: '3' },
        { label: 'Dissatisfied', value: '2' },
        { label: 'Very Dissatisfied', value: '1' },
      ],
    },
    {
      id: 'feedback',
      type: 'textarea',
      label: 'Additional Feedback',
    },
  ],
};
```

## File Structure

```
packages/example-agent-chat/
├── src/
│   ├── components/     # React components
│   ├── hooks/          # React hooks
│   ├── types/          # TypeScript types
│   └── demo/           # Demo application
├── tests/              # Test files
├── dist/               # Build output
└── README.md           # Full documentation
```

## Next Steps

1. **Explore the Demo** - Run `npm run dev` and try the 3 scenarios
2. **Read Full Docs** - Check `README.md` for complete API reference
3. **Run Tests** - Execute `npm test` to see all tests passing
4. **Build Package** - Run `npm run build` to create production bundle
5. **Integrate** - Import components into your application

## Need Help?

- 📚 Full documentation: `packages/example-agent-chat/README.md`
- 🧪 Test examples: `packages/example-agent-chat/tests/`
- 🎨 Demo code: `packages/example-agent-chat/src/demo/App.tsx`
- 📦 Package summary: `/PACKAGE_CREATION_SUMMARY.md`
