/**
 * Chat Interface
 * ==============
 * Main chat UI. Streams agent events in real time via WebSocket.
 * Accessible: keyboard navigation, ARIA labels, focus management.
 */

import React, { useCallback, useEffect, useRef, useState } from "react";
import { AgentEvent, AgentEventType, ChatMessage } from "../../types";
import { AgentStatusPanel } from "../AgentStatus/AgentStatusPanel";
import { ApexWebSocket } from "../../services/websocket";

interface ChatInterfaceProps {
  userId: string;
  apiBaseUrl: string;
}

export const ChatInterface: React.FC<ChatInterfaceProps> = ({ userId, apiBaseUrl }) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isConnected, setIsConnected] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [activeEvents, setActiveEvents] = useState<AgentEvent[]>([]);

  const wsRef = useRef<ApexWebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const currentEventsRef = useRef<AgentEvent[]>([]);

  // ── WebSocket Setup ──────────────────────────────────────────

  const handleEvent = useCallback((event: AgentEvent) => {
    currentEventsRef.current = [...currentEventsRef.current, event];
    setActiveEvents([...currentEventsRef.current]);

    if (event.event_type === "response") {
      // Final response — add as assistant message
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          role: "assistant",
          content: event.message,
          timestamp: new Date(),
          events: [...currentEventsRef.current],
        },
      ]);
      currentEventsRef.current = [];
      setActiveEvents([]);
      setIsStreaming(false);
      // Return focus to input after response
      setTimeout(() => inputRef.current?.focus(), 100);
    }

    if (event.event_type === "error") {
      // Show error as an assistant message so the user sees it
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          role: "assistant",
          content: event.message || "Something went wrong. Please try again.",
          timestamp: new Date(),
          events: [...currentEventsRef.current],
        },
      ]);
      setIsStreaming(false);
      currentEventsRef.current = [];
      setActiveEvents([]);
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, []);

  useEffect(() => {
    const wsBaseUrl = apiBaseUrl.replace("http", "ws");
    wsRef.current = new ApexWebSocket(userId, wsBaseUrl, handleEvent, setIsConnected);
    wsRef.current.connect();

    return () => wsRef.current?.disconnect();
  }, [userId, apiBaseUrl, handleEvent]);

  // ── Auto-scroll ──────────────────────────────────────────────

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activeEvents]);

  // ── Send Message ─────────────────────────────────────────────

  const sendMessage = useCallback(() => {
    const trimmed = input.trim();
    if (!trimmed || !isConnected || isStreaming) return;

    setMessages((prev) => [
      ...prev,
      {
        id: Date.now().toString(),
        role: "user",
        content: trimmed,
        timestamp: new Date(),
      },
    ]);

    setInput("");
    setIsStreaming(true);
    wsRef.current?.send(trimmed);
  }, [input, isConnected, isStreaming]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    // Send on Enter, new line on Shift+Enter
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // ── Render ───────────────────────────────────────────────────

  return (
    <div className="flex flex-col h-full bg-white rounded-xl shadow-sm border border-gray-200">

      {/* Header */}
      <header className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
        <div className="flex items-center gap-2">
          <img src="/apex-logo.png" alt="APEX" className="w-8 h-8 rounded-full object-cover" />
          <div>
            <h1 className="font-semibold text-gray-900 text-sm">APEX</h1>
            <p className="text-xs text-gray-500">Autonomous Predictive Executive</p>
          </div>
        </div>

        {/* Connection indicator */}
        <div
          role="status"
          aria-label={isConnected ? "Connected to APEX" : "Disconnected"}
          className="flex items-center gap-1.5 text-xs"
        >
          <span
            aria-hidden="true"
            className={`w-2 h-2 rounded-full ${isConnected ? "bg-green-500" : "bg-red-400"}`}
          />
          <span className={isConnected ? "text-green-700" : "text-red-600"}>
            {isConnected ? "Connected" : "Reconnecting..."}
          </span>
        </div>
      </header>

      {/* Messages */}
      <main
        role="log"
        aria-label="Conversation"
        aria-live="polite"
        className="flex-1 overflow-y-auto p-4 space-y-4"
      >
        {messages.length === 0 && (
          <div className="text-center text-gray-400 mt-12">
            <p className="text-2xl mb-2" aria-hidden="true">🧠</p>
            <p className="font-medium text-gray-600">Hello! I'm APEX.</p>
            <p className="text-sm mt-1">Try: "Simulate my week" or "What's on my calendar?"</p>
          </div>
        )}

        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {/* Live agent activity */}
        {isStreaming && activeEvents.length > 0 && (
          <div role="status" aria-label="Agents working">
            <AgentStatusPanel events={activeEvents} />
          </div>
        )}

        {/* Typing indicator */}
        {isStreaming && activeEvents.length === 0 && (
          <div role="status" aria-label="APEX is thinking" className="flex items-center gap-2 text-gray-400 text-sm">
            <span aria-hidden="true" className="flex gap-1">
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
            </span>
            <span>APEX is thinking...</span>
          </div>
        )}

        <div ref={messagesEndRef} aria-hidden="true" />
      </main>

      {/* Input area */}
      <footer className="px-4 py-3 border-t border-gray-100">
        <div className="flex items-end gap-2">
          <label htmlFor="chat-input" className="sr-only">
            Message APEX
          </label>
          <textarea
            id="chat-input"
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask APEX anything... (Enter to send, Shift+Enter for new line)"
            disabled={!isConnected || isStreaming}
            rows={1}
            aria-disabled={!isConnected || isStreaming}
            className="flex-1 resize-none rounded-lg border border-gray-200 px-3 py-2 text-sm
                       focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent
                       disabled:opacity-50 disabled:cursor-not-allowed
                       placeholder:text-gray-400"
          />
          <button
            onClick={sendMessage}
            disabled={!input.trim() || !isConnected || isStreaming}
            aria-label="Send message"
            className="p-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700
                       disabled:opacity-40 disabled:cursor-not-allowed
                       focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
                       transition-colors"
          >
            <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          </button>
        </div>
      </footer>
    </div>
  );
};

// ── Message Bubble ────────────────────────────────────────────────

interface MessageBubbleProps {
  message: ChatMessage;
}

const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const isUser = message.role === "user";

  return (
    <article
      aria-label={`${isUser ? "You" : "APEX"}: ${message.content}`}
      className={`flex ${isUser ? "justify-end" : "justify-start"}`}
    >
      <div
        className={`
          max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed
          ${isUser
            ? "bg-blue-600 text-white rounded-br-sm"
            : "bg-gray-100 text-gray-800 rounded-bl-sm"
          }
        `}
      >
        <p className="whitespace-pre-wrap">{message.content}</p>
        <time
          dateTime={message.timestamp.toISOString()}
          className={`text-xs mt-1 block ${isUser ? "text-blue-200" : "text-gray-400"}`}
        >
          {message.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </time>
      </div>
    </article>
  );
};
