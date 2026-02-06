/**
 * Basic tests for the client SDK
 */

import { describe, it, expect } from 'vitest';
import { VERSION } from './index';

describe('Client SDK', () => {
  it('should export VERSION constant', () => {
    expect(VERSION).toBe('0.1.0');
  });

  it('should have correct version format', () => {
    expect(VERSION).toMatch(/^\d+\.\d+\.\d+$/);
  });
});
