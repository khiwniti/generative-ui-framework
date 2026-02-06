/**
 * State management types
 */

export interface StateEntry {
  key: string;
  value: any;
  metadata: {
    lastModified: number;
    modifiedBy: string;
    version: number;
  };
}

export interface StateSnapshot {
  entries: Record<string, StateEntry>;
  timestamp: number;
  version: number;
}

export interface StateChange {
  key: string;
  value: any;
  timestamp: number;
  sessionId: string;
  previousValue?: any;
}
