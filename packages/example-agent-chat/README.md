# Agent Chat with Form Filling Example

A comprehensive example demonstrating AI-powered agent chat with dynamic form generation and filling capabilities using the Generative UI Framework.

## Features

- 🤖 **Agent Chat Interface** - Real-time conversational UI with typing indicators
- 📝 **Dynamic Form Generation** - Forms generated from schemas at runtime
- ✅ **Real-time Validation** - Instant feedback with comprehensive validation rules
- 🎨 **Multiple Field Types** - Support for text, email, number, select, textarea, checkbox, and date inputs
- 📊 **Form Data Management** - Track and persist form submissions
- 🔄 **Session Management** - Maintain conversation and form state
- 🧪 **Comprehensive Tests** - 50+ unit tests and 15+ property-based tests
- ⚡ **Type-Safe** - Full TypeScript support with strict typing

## Installation

```bash
# Install dependencies
npm install

# For development
npm run dev

# For production build
npm run build
```

## Quick Start

### Basic Usage

```tsx
import { AgentChat } from '@generative-ui/example-agent-chat';

function App() {
  return (
    <AgentChat
      sessionId="unique-session-id"
      onFormSubmit={(formId, values) => {
        console.log('Form submitted:', formId, values);
      }}
    />
  );
}
```

### Using the Hook

```tsx
import { useAgentChat } from '@generative-ui/example-agent-chat';

function CustomChat() {
  const { session, sendMessage, showForm, submitForm } = useAgentChat('session-1');

  const handleShowContactForm = () => {
    showForm({
      id: 'contact',
      title: 'Contact Form',
      fields: [
        {
          id: 'name',
          type: 'text',
          label: 'Name',
          required: true,
        },
        {
          id: 'email',
          type: 'email',
          label: 'Email',
          required: true,
        },
      ],
    });
  };

  return (
    <div>
      <button onClick={handleShowContactForm}>Show Contact Form</button>
      {/* Render messages and forms */}
    </div>
  );
}
```

## Form Schema

Forms are defined using JSON schemas:

```typescript
import type { FormSchema } from '@generative-ui/example-agent-chat';

const schema: FormSchema = {
  id: 'user-registration',
  title: 'User Registration',
  description: 'Create your account',
  fields: [
    {
      id: 'username',
      type: 'text',
      label: 'Username',
      placeholder: 'Choose a username',
      required: true,
      validation: {
        minLength: 3,
        maxLength: 20,
        pattern: '^[a-zA-Z0-9_]+$',
      },
    },
    {
      id: 'email',
      type: 'email',
      label: 'Email Address',
      required: true,
    },
    {
      id: 'age',
      type: 'number',
      label: 'Age',
      validation: {
        min: 18,
        max: 120,
      },
    },
    {
      id: 'country',
      type: 'select',
      label: 'Country',
      options: [
        { label: 'United States', value: 'us' },
        { label: 'Canada', value: 'ca' },
        { label: 'United Kingdom', value: 'uk' },
      ],
    },
    {
      id: 'bio',
      type: 'textarea',
      label: 'Bio',
      placeholder: 'Tell us about yourself...',
    },
    {
      id: 'newsletter',
      type: 'checkbox',
      label: 'Subscribe to newsletter',
    },
  ],
  submitLabel: 'Register',
};
```

## Field Types

### Text Input
```typescript
{
  id: 'field-id',
  type: 'text',
  label: 'Field Label',
  placeholder: 'Optional placeholder',
  required: true,
  validation: {
    minLength: 3,
    maxLength: 50,
    pattern: '^[A-Za-z]+$', // Regex pattern
  }
}
```

### Email Input
```typescript
{
  id: 'email',
  type: 'email',
  label: 'Email Address',
  required: true,
}
```

### Number Input
```typescript
{
  id: 'quantity',
  type: 'number',
  label: 'Quantity',
  validation: {
    min: 1,
    max: 100,
  }
}
```

### Select/Dropdown
```typescript
{
  id: 'option',
  type: 'select',
  label: 'Choose Option',
  options: [
    { label: 'Option 1', value: 'opt1' },
    { label: 'Option 2', value: 'opt2' },
  ],
  required: true,
}
```

### Textarea
```typescript
{
  id: 'description',
  type: 'textarea',
  label: 'Description',
  placeholder: 'Enter detailed description...',
  validation: {
    maxLength: 500,
  }
}
```

### Checkbox
```typescript
{
  id: 'agree',
  type: 'checkbox',
  label: 'I agree to the terms and conditions',
  required: true,
}
```

### Date Input
```typescript
{
  id: 'birthdate',
  type: 'date',
  label: 'Date of Birth',
  required: true,
}
```

## Validation Rules

The form system supports comprehensive validation:

| Rule | Types | Description |
|------|-------|-------------|
| `required` | All | Field must have a value |
| `minLength` | text, email, textarea | Minimum character length |
| `maxLength` | text, email, textarea | Maximum character length |
| `pattern` | text, email | Regex pattern matching |
| `min` | number | Minimum numeric value |
| `max` | number | Maximum numeric value |

## API Reference

### `useAgentChat(sessionId: string)`

Hook for managing agent chat sessions.

**Returns:**
```typescript
{
  session: ChatSession;
  sendMessage: (content: string) => Promise<void>;
  showForm: (schema: FormSchema) => void;
  submitForm: (values: Record<string, unknown>) => void;
  clearForm: () => void;
  clearSession: () => void;
  addMessage: (message: Omit<Message, 'id' | 'timestamp'>) => Message;
}
```

### `<AgentChat>`

Main chat component.

**Props:**
```typescript
interface AgentChatProps {
  sessionId?: string;
  onFormSubmit?: (formId: string, values: Record<string, unknown>) => void;
}
```

### `<DynamicForm>`

Standalone dynamic form component.

**Props:**
```typescript
interface DynamicFormProps {
  schema: FormSchema;
  onSubmit: (values: Record<string, unknown>) => void;
  onCancel?: () => void;
}
```

## Examples

### Contact Form Scenario

```tsx
const contactFormSchema: FormSchema = {
  id: 'contact',
  title: 'Get in Touch',
  description: 'We\'d love to hear from you',
  fields: [
    {
      id: 'name',
      type: 'text',
      label: 'Full Name',
      required: true,
      validation: { minLength: 2 },
    },
    {
      id: 'email',
      type: 'email',
      label: 'Email',
      required: true,
    },
    {
      id: 'subject',
      type: 'select',
      label: 'Subject',
      options: [
        { label: 'General Inquiry', value: 'general' },
        { label: 'Support', value: 'support' },
        { label: 'Sales', value: 'sales' },
      ],
      required: true,
    },
    {
      id: 'message',
      type: 'textarea',
      label: 'Message',
      required: true,
      validation: { minLength: 10, maxLength: 500 },
    },
  ],
  submitLabel: 'Send Message',
};
```

### Feedback Form Scenario

```tsx
const feedbackFormSchema: FormSchema = {
  id: 'feedback',
  title: 'Product Feedback',
  fields: [
    {
      id: 'rating',
      type: 'select',
      label: 'Rating',
      required: true,
      options: [
        { label: '⭐ 1 - Poor', value: '1' },
        { label: '⭐⭐ 2 - Fair', value: '2' },
        { label: '⭐⭐⭐ 3 - Good', value: '3' },
        { label: '⭐⭐⭐⭐ 4 - Very Good', value: '4' },
        { label: '⭐⭐⭐⭐⭐ 5 - Excellent', value: '5' },
      ],
    },
    {
      id: 'comments',
      type: 'textarea',
      label: 'Additional Comments',
    },
    {
      id: 'recommend',
      type: 'checkbox',
      label: 'Would you recommend this to others?',
    },
  ],
};
```

## Testing

The package includes comprehensive test coverage:

```bash
# Run all tests
npm test

# Run tests with coverage
npm run test:coverage

# Run tests in UI mode
npm run test:ui
```

### Test Coverage

- **Unit Tests**: 50+ tests covering all components and hooks
- **Property-Based Tests**: 15+ properties validating correctness invariants
- **Integration Tests**: Full workflow testing

## Development

```bash
# Start development server with hot reload
npm run dev

# Build for production
npm run build

# Run linter
npm run lint

# Format code
npm run format

# Type checking
npm run typecheck
```

## Architecture

```
src/
├── components/
│   ├── AgentChat.tsx      # Main chat interface
│   ├── DynamicForm.tsx    # Dynamic form generator
│   └── Message.tsx        # Message component
├── hooks/
│   └── useAgentChat.ts    # Chat session management
├── types/
│   └── index.ts           # TypeScript type definitions
└── demo/
    ├── App.tsx            # Demo application
    └── main.tsx           # Demo entry point
```

## Browser Support

- Chrome/Edge: Latest 2 versions
- Firefox: Latest 2 versions
- Safari: Latest 2 versions

## License

MIT

## Contributing

Contributions are welcome! Please see the main repository for contribution guidelines.

## Related Packages

- `@generative-ui/client` - React SDK for Generative UI Framework
- `generative-ui-server` - Backend services for the framework

## Support

For issues and questions, please visit the [GitHub repository](https://github.com/user/generative-ui-framework).
