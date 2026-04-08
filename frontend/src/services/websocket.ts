/**
 * WebSocket Service
 * =================
 * Manages the real-time WebSocket connection to the APEX backend.
 * Automatically reconnects on disconnect with exponential backoff.
 */

import { AgentEvent } from "../types";

type EventCallback = (event: AgentEvent) => void;
type StatusCallback = (connected: boolean) => void;

const MAX_RETRIES = 5;
const BASE_DELAY_MS = 1000;

export class ApexWebSocket {
  private ws: WebSocket | null = null;
  private userId: string;
  private baseUrl: string;
  private retryCount = 0;
  private onEvent: EventCallback;
  private onStatusChange: StatusCallback;

  constructor(
    userId: string,
    baseUrl: string,
    onEvent: EventCallback,
    onStatusChange: StatusCallback
  ) {
    this.userId = userId;
    this.baseUrl = baseUrl;
    this.onEvent = onEvent;
    this.onStatusChange = onStatusChange;
  }

  /** Open the WebSocket connection. */
  connect(): void {
    const wsUrl = `${this.baseUrl}/chat/ws/${this.userId}`;
    this.ws = new WebSocket(wsUrl);

    this.ws.onopen = () => {
      this.retryCount = 0;
      this.onStatusChange(true);
    };

    this.ws.onmessage = (event) => {
      try {
        const agentEvent: AgentEvent = JSON.parse(event.data);
        this.onEvent(agentEvent);
      } catch {
        console.warn("Could not parse WebSocket message:", event.data);
      }
    };

    this.ws.onclose = () => {
      this.onStatusChange(false);
      this._scheduleReconnect();
    };

    this.ws.onerror = (error) => {
      console.error("WebSocket error:", error);
    };
  }

  /** Send a chat message to the backend. */
  send(message: string): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ message }));
    } else {
      console.warn("WebSocket not connected. Message dropped.");
    }
  }

  /** Close the connection cleanly. */
  disconnect(): void {
    this.retryCount = MAX_RETRIES; // Prevent reconnect
    this.ws?.close();
    this.ws = null;
  }

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  private _scheduleReconnect(): void {
    if (this.retryCount >= MAX_RETRIES) return;

    const delay = BASE_DELAY_MS * Math.pow(2, this.retryCount);
    this.retryCount++;
    setTimeout(() => this.connect(), delay);
  }
}
