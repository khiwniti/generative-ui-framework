import React, { useState } from 'react';
import { AgentChat } from '../components/AgentChat';
import { useAgentChat } from '../hooks/useAgentChat';
import { FormSchema } from '../types';

export const App: React.FC = () => {
  const sessionId = crypto.randomUUID();
  const { showForm, addMessage } = useAgentChat(sessionId);
  const [scenario, setScenario] = useState<string>('');

  // Example form schemas for different scenarios
  const contactFormSchema: FormSchema = {
    id: 'contact-form',
    title: 'Contact Information',
    description: 'Please provide your contact details',
    fields: [
      {
        id: 'name',
        type: 'text',
        label: 'Full Name',
        placeholder: 'John Doe',
        required: true,
        validation: {
          minLength: 2,
          maxLength: 100,
        },
      },
      {
        id: 'email',
        type: 'email',
        label: 'Email Address',
        placeholder: 'john@example.com',
        required: true,
      },
      {
        id: 'phone',
        type: 'text',
        label: 'Phone Number',
        placeholder: '+1 (555) 123-4567',
        validation: {
          pattern: '^[+]?[(]?[0-9]{1,4}[)]?[-\\s\\.]?[(]?[0-9]{1,4}[)]?[-\\s\\.]?[0-9]{1,9}$',
        },
      },
      {
        id: 'message',
        type: 'textarea',
        label: 'Message',
        placeholder: 'Tell us how we can help...',
        required: true,
        validation: {
          minLength: 10,
          maxLength: 500,
        },
      },
    ],
    submitLabel: 'Send Message',
  };

  const feedbackFormSchema: FormSchema = {
    id: 'feedback-form',
    title: 'Product Feedback',
    description: 'Help us improve by sharing your experience',
    fields: [
      {
        id: 'rating',
        type: 'select',
        label: 'Overall Rating',
        required: true,
        options: [
          { label: '⭐ Poor', value: '1' },
          { label: '⭐⭐ Fair', value: '2' },
          { label: '⭐⭐⭐ Good', value: '3' },
          { label: '⭐⭐⭐⭐ Very Good', value: '4' },
          { label: '⭐⭐⭐⭐⭐ Excellent', value: '5' },
        ],
      },
      {
        id: 'features',
        type: 'select',
        label: 'Favorite Feature',
        required: true,
        options: [
          { label: 'Agent Chat', value: 'agent-chat' },
          { label: 'Form Generation', value: 'form-generation' },
          { label: 'Real-time Sync', value: 'realtime-sync' },
          { label: 'Component Registry', value: 'component-registry' },
        ],
      },
      {
        id: 'improvements',
        type: 'textarea',
        label: 'Suggestions for Improvement',
        placeholder: 'What would make this better?',
      },
      {
        id: 'recommend',
        type: 'checkbox',
        label: 'I would recommend this to others',
      },
    ],
    submitLabel: 'Submit Feedback',
  };

  const bookingFormSchema: FormSchema = {
    id: 'booking-form',
    title: 'Appointment Booking',
    description: 'Schedule your consultation',
    fields: [
      {
        id: 'service',
        type: 'select',
        label: 'Service Type',
        required: true,
        options: [
          { label: 'Initial Consultation', value: 'initial' },
          { label: 'Follow-up Meeting', value: 'followup' },
          { label: 'Technical Support', value: 'support' },
        ],
      },
      {
        id: 'date',
        type: 'date',
        label: 'Preferred Date',
        required: true,
      },
      {
        id: 'duration',
        type: 'number',
        label: 'Duration (minutes)',
        required: true,
        validation: {
          min: 15,
          max: 120,
        },
      },
      {
        id: 'notes',
        type: 'textarea',
        label: 'Additional Notes',
        placeholder: 'Any specific topics or concerns?',
      },
    ],
    submitLabel: 'Book Appointment',
  };

  const handleScenario = (scenarioType: string) => {
    setScenario(scenarioType);

    switch (scenarioType) {
      case 'contact':
        addMessage({
          role: 'agent',
          content: "I'd be happy to help you get in touch! Please fill out this contact form.",
        });
        setTimeout(() => showForm(contactFormSchema), 500);
        break;

      case 'feedback':
        addMessage({
          role: 'agent',
          content:
            'Thank you for taking the time to provide feedback! Your input helps us improve.',
        });
        setTimeout(() => showForm(feedbackFormSchema), 500);
        break;

      case 'booking':
        addMessage({
          role: 'agent',
          content: "Let's schedule your appointment. Please fill out the booking details below.",
        });
        setTimeout(() => showForm(bookingFormSchema), 500);
        break;
    }
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        backgroundColor: '#f0f2f5',
        padding: '20px',
        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
      }}
    >
      <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
        <header style={{ textAlign: 'center', marginBottom: '32px' }}>
          <h1 style={{ fontSize: '32px', fontWeight: 700, marginBottom: '8px', color: '#1a1a1a' }}>
            Agent Chat with Form Filling
          </h1>
          <p style={{ fontSize: '16px', color: '#6c757d' }}>
            Example demonstration of AI-powered generative UI framework
          </p>
        </header>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
            gap: '16px',
            marginBottom: '24px',
          }}
        >
          {/* Scenario Cards */}
          <div
            onClick={() => handleScenario('contact')}
            style={{
              padding: '20px',
              backgroundColor: '#ffffff',
              borderRadius: '8px',
              border: '2px solid ' + (scenario === 'contact' ? '#007bff' : '#dee2e6'),
              cursor: 'pointer',
              transition: 'all 0.2s',
            }}
          >
            <h3 style={{ margin: '0 0 8px 0', fontSize: '18px' }}>📧 Contact Form</h3>
            <p style={{ margin: 0, fontSize: '14px', color: '#6c757d' }}>
              Demonstrate contact information collection with validation
            </p>
          </div>

          <div
            onClick={() => handleScenario('feedback')}
            style={{
              padding: '20px',
              backgroundColor: '#ffffff',
              borderRadius: '8px',
              border: '2px solid ' + (scenario === 'feedback' ? '#007bff' : '#dee2e6'),
              cursor: 'pointer',
              transition: 'all 0.2s',
            }}
          >
            <h3 style={{ margin: '0 0 8px 0', fontSize: '18px' }}>⭐ Feedback Form</h3>
            <p style={{ margin: 0, fontSize: '14px', color: '#6c757d' }}>
              Show rating, selections, and checkbox interactions
            </p>
          </div>

          <div
            onClick={() => handleScenario('booking')}
            style={{
              padding: '20px',
              backgroundColor: '#ffffff',
              borderRadius: '8px',
              border: '2px solid ' + (scenario === 'booking' ? '#007bff' : '#dee2e6'),
              cursor: 'pointer',
              transition: 'all 0.2s',
            }}
          >
            <h3 style={{ margin: '0 0 8px 0', fontSize: '18px' }}>📅 Booking Form</h3>
            <p style={{ margin: 0, fontSize: '14px', color: '#6c757d' }}>
              Illustrate date, time, and number input handling
            </p>
          </div>
        </div>

        {/* Agent Chat Component */}
        <AgentChat
          sessionId={sessionId}
          onFormSubmit={(formId, values) => {
            console.log('Form submitted:', formId, values);
          }}
        />

        {/* Feature Highlights */}
        <div style={{ marginTop: '40px' }}>
          <h2 style={{ fontSize: '24px', fontWeight: 600, marginBottom: '16px' }}>
            ✨ Features Demonstrated
          </h2>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
              gap: '16px',
            }}
          >
            <FeatureCard
              title="Dynamic Form Generation"
              description="Forms are generated from schemas at runtime"
            />
            <FeatureCard
              title="Real-time Validation"
              description="Input validation with instant feedback"
            />
            <FeatureCard
              title="Agent Integration"
              description="Seamless conversation flow with form interactions"
            />
            <FeatureCard
              title="Type Safety"
              description="Full TypeScript support for form schemas and data"
            />
          </div>
        </div>
      </div>
    </div>
  );
};

interface FeatureCardProps {
  title: string;
  description: string;
}

const FeatureCard: React.FC<FeatureCardProps> = ({ title, description }) => (
  <div
    style={{
      padding: '16px',
      backgroundColor: '#ffffff',
      borderRadius: '8px',
      border: '1px solid #dee2e6',
    }}
  >
    <h4 style={{ margin: '0 0 8px 0', fontSize: '16px', fontWeight: 600 }}>{title}</h4>
    <p style={{ margin: 0, fontSize: '14px', color: '#6c757d' }}>{description}</p>
  </div>
);
