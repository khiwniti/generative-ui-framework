/**
 * AG-UI Protocol Definitions
 * 
 * Protocol schemas and type definitions for the Agent UI framework
 */

/**
 * Protocol namespace containing all AG-UI protocol definitions
 */
export const proto = {
  version: '0.1.0',
};

/**
 * Message types supported by AG-UI protocol
 */
export enum MessageType {
  COMPONENT_CREATE = 'component:create',
  COMPONENT_UPDATE = 'component:update',
  COMPONENT_DELETE = 'component:delete',
  STATE_UPDATE = 'state:update',
  ACTION_INVOKE = 'action:invoke',
  HEARTBEAT = 'heartbeat',
}

/**
 * Base message interface for all AG-UI protocol messages
 */
export interface BaseMessage {
  type: MessageType;
  timestamp: number;
  id: string;
}

/**
 * Version of the AG-UI protocol
 */
export const PROTOCOL_VERSION = '0.1.0';
