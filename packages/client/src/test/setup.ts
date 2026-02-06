/**
 * Test setup file for Vitest
 */

import '@testing-library/jest-dom';

// Mock WebSocket if needed
(globalThis as any).WebSocket = class WebSocket {
  constructor(public url: string) { }
  send() { }
  close() { }
  addEventListener() { }
  removeEventListener() { }
} as any;
